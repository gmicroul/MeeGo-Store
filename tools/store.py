#!/usr/bin/env python3
"""Build a signed catalog. Only pending packages go to the review draft."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = 'gmicroul/MeeGo-Store'
API = 'repos/' + REPO
TARGET = {'device': 'OnePlus 5T', 'system': 'MeeGo v5', 'architecture': 'arm64'}
SUPPORTED = {'meego-store','meego-guide','ibaotv-meego','sail-recorder-meego',
             'screenshot-meego','utdeck-meego','utdeck-wine-5t','linuxdo-meego','notes-clipboard-meego',
             'silisili-meego'}
INDEX = ROOT / 'index.json'
SIG = ROOT / 'index.json.sig'
PUB = ROOT / 'store.pub'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def output(*args):
    return subprocess.check_output(args, text=True, cwd=ROOT).strip()


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def manifest():
    data = json.loads((ROOT / 'catalog.json').read_bytes())
    require(re.fullmatch(r'5t-v5-[0-9]{3,}', data['batch']), 'invalid batch')
    require(type(data['revision']) is int and data['revision'] > 0, 'invalid revision')
    names = set()
    for app in data['packages']:
        name = app['package']
        require(re.fullmatch(r'[a-z0-9][a-z0-9.-]+', name) and name not in names, name)
        require(re.fullmatch(r'[0-9][a-zA-Z0-9.+~-]+', app['version']), name)
        require(set(app) <= {'package','name','description','version','runtime','category','release','previous'}, name)
        if 'release' in app:
            require(name in SUPPORTED,name)
            require(re.fullmatch(r'[a-z0-9][a-zA-Z0-9.-]{0,63}',app['release']),name)
        if 'previous' in app:
            prev=app['previous']
            require('release' in app and set(prev)=={'version','release'},name)
            require(re.fullmatch(r'[a-z0-9][a-zA-Z0-9.-]{0,63}',prev['release']),name)
            require(re.fullmatch(r'[0-9][a-zA-Z0-9.+~-]+',prev['version']),name)
            require(subprocess.run(['dpkg','--compare-versions',prev['version'],'lt',app['version']]).returncode==0,name)
        names.add(name)
    require(names, 'empty catalog')
    return data


def filename(app):
    return f"{app['package']}_{app['version']}_arm64.deb"


def package(src, app):
    name = app['package']
    if name in ('meego-guide','meego-store'):
        folder=ROOT/('guide' if name=='meego-guide' else 'client')/'dist'
        path=folder/filename(app)
        require(not path.is_symlink() and path.resolve().is_relative_to(ROOT),str(path))
        return path
    folder = 'utdeck-meego' if name == 'utdeck-wine-5t' else name
    path = src / folder / filename(app)
    require(not path.is_symlink() and path.resolve().is_relative_to(src.resolve()), str(path))
    return path


def build(src):
    data = manifest()
    rows = []
    def metadata(app):
        path = package(src, app)
        digest = sha(path)
        require(digest == Path(str(path)+'.sha256').read_text().split()[0], f'checksum: {path.name}')
        def field(key):
            return output('dpkg-deb', '-f', path, key)
        for key, value in [('Package', app['package']), ('Version', app['version']), ('Architecture','arm64')]:
            require(field(key) == value, f'{path.name}: wrong {key}')
        row={**app, 'status': 'available' if 'release' in app else 'pending', 'bytes': path.stat().st_size,
                     'installedBytes': int(field('Installed-Size')) * 1024,
                     'depends': field('Depends'), 'sha256': digest}
        if 'previous' in app:
            row['previous']=metadata({'package':app['package'],**app['previous']})
        return row
    for app in data['packages']:
        rows.append(metadata(app))
    return {'schema': 1, 'target': TARGET, **data, 'packages': rows}


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2)+'\n').encode()


def verify_signature(index, sig):
    subprocess.run(['openssl','pkeyutl','-verify','-rawin','-pubin','-inkey',PUB,
                    '-in',index,'-sigfile',sig], check=True)
    return json.loads(index.read_bytes())


def verify(index=INDEX, sig=SIG):
    data = verify_signature(index,sig)
    source = manifest()
    require(data['schema'] == 1 and data['target'] == TARGET, 'unsupported target')
    require(all(data[k] == source[k] for k in ('revision','batch')), 'revision mismatch')
    versions = {p['package']:p['version'] for p in data['packages']}
    for app, row in zip(source['packages'], data['packages'], strict=True):
        require(all(row[k] == v for k,v in app.items() if k!='previous'), 'catalog mismatch')
        require(row['status'] == ('available' if 'release' in app else 'pending') and 'url' not in row, 'unexpected download')
        require(('previous' in app)==('previous' in row),'unexpected recovery package')
        if 'previous' in app:
            old=row['previous']
            require(old['package']==row['package'] and old['status']=='available' and
                    all(old[k]==v for k,v in app['previous'].items()) and re.fullmatch(r'[0-9a-f]{64}',old['sha256']), 'invalid recovery package')
        require(re.fullmatch(r'[0-9a-f]{64}', row['sha256']), 'invalid digest')
        require(row['bytes'] > 0 and row['installedBytes'] > 0, 'invalid sizes')
        for name, v in re.findall(r'([a-z0-9.-]+) \(= ([^)]*)\)', row['depends']):
            if name in versions or name.endswith('-meego') or name == 'utdeck-wine-5t':
                require(versions.get(name) == v, f'unresolved dependency: {name} {v}')
    return data


def sign(src, key):
    require(not key.resolve().is_relative_to(ROOT), 'keep signing key outside checkout')
    require(not key.stat().st_mode & 0o077, 'private key must be owner-only')
    raw = encode(build(src))
    if INDEX.exists():
        old = verify_signature(INDEX,SIG)
        require(raw == INDEX.read_bytes() or manifest()['revision'] > old['revision'], 'increase revision')
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        idx, sig = Path(tmp)/INDEX.name, Path(tmp)/SIG.name
        idx.write_bytes(raw)
        subprocess.run(['openssl','pkeyutl','-sign','-rawin','-inkey',key,'-in',idx,'-out',sig],check=True)
        verify(idx,sig)
        sig.replace(SIG)
        idx.replace(INDEX)


def stage(src, target):
    data = verify()
    require(any(p['status']=='pending' for p in data['packages']), 'no pending packages')
    require(encode(build(src)) == INDEX.read_bytes(), 'metadata or package changed')
    target.mkdir(parents=True, exist_ok=False)
    for row in data['packages']:
        if row['status']!='pending':continue
        path = package(src, row)
        # Avoid GitHub normalizing special characters in uploaded filenames.
        dest = target / (row['package'] + '_arm64.deb')
        shutil.copyfile(path, dest)
        require(sha(dest) == row['sha256'], f'copy error: {dest}')
    for path in (INDEX, SIG):
        shutil.copyfile(path, target/path.name)
    verify(target/INDEX.name, target/SIG.name)
    (target/'SHA256SUMS').write_text(''.join(f'{sha(p)}  {p.name}\n' for p in sorted(target.iterdir())))
    return data


def api(suffix):
    return json.loads(output('gh','api',API+suffix))


def draft(src):
    require(not output('git','status','--porcelain'), 'commit changes before staging')
    head = output('git','rev-parse','HEAD')
    require(api('/commits/main')['sha'] == head, 'push and verify main first')
    require(api('')['permissions']['push'], 'missing push permission')
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / 'assets'
        tag = stage(src, folder)['batch']
        releases = api('/releases?per_page=100')
        require(len(releases)<100,'review previous releases before continuing')
        matches = [r for r in releases if r['tag_name'] == tag]
        if not matches:
            result = output('gh','api','-X','POST',API+'/releases','-f','tag_name='+tag,
                            '-f','target_commitish='+head,'-F','draft=true','-f','name=MeeGo Store · '+tag,
                            '-f','body=OnePlus 5T / MeeGo v5 · ARM64。待审，尚未开放下载。')
            matches = [json.loads(result)]
        require(len(matches) == 1, 'ambiguous release')
        rid = matches[0]['id']
        def assets():
            release = api(f'/releases/{rid}')
            require(release['draft'] and release['tag_name'] == tag and release['target_commitish'] == head,
                    'expected a draft at this commit')
            return {a['name']:a for a in release['assets']}
        local = {p.name:p for p in folder.iterdir()}
        for name, path in sorted(local.items(), key=lambda pair: pair[1].stat().st_size):
            remote = assets()
            require(remote.keys() <= local.keys(), 'unexpected draft assets')
            if name not in remote:
                subprocess.run(['gh','release','upload',tag,path,'-R',REPO],check=True)
            asset = assets()[name]
            require(asset['state']=='uploaded' and asset['size']==path.stat().st_size, name)
            if asset.get('digest'):
                require(asset['digest']=='sha256:'+sha(path), 'remote checksum: '+name)
            else:
                copy = Path(tmp)/'download'
                with copy.open('wb') as f:
                    subprocess.run(['gh','api',API+f"/releases/assets/{asset['id']}",
                                    '-H','Accept: application/octet-stream'],stdout=f,check=True)
                require(sha(copy)==sha(path), 'remote checksum: '+name)
            print('verified:', name, flush=True)
        require(assets().keys() == local.keys(), 'incomplete draft')
        print('Verified draft', rid)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('command',choices=['sign','verify','stage','draft'])
    cli.add_argument('--source',type=Path,default=Path.home()/'Downloads')
    cli.add_argument('--key',type=Path,default=Path.home()/'.config/meego-store/signing.pem')
    cli.add_argument('--out',type=Path,default=ROOT/'dist')
    args = cli.parse_args()
    if args.command == 'sign': sign(args.source.resolve(),args.key)
    if args.command == 'verify': print('Verified packages:',len(verify()['packages']))
    if args.command == 'stage': stage(args.source.resolve(),args.out)
    if args.command == 'draft': draft(args.source.resolve())
