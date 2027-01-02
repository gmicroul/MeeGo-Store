"""Unprivileged, read-only catalog reader. No repository credentials or package manager writes."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.parse

APP = Path(__file__).resolve().parent
CACHE = Path.home()/'.cache/meego-store/verified'
API = 'https://api.github.com/repos/gmicroul/MeeGo-Store/git/'
TARGET = {'device':'OnePlus 5T','system':'MeeGo v5','architecture':'arm64'}
LIMIT = 512 * 1024
DESKTOP = {'ibaotv-meego','sail-recorder-meego','utdeck-meego','screenshot-meego'}
EXTENSIONS = {'linuxdo-meego':'LINUX DO', 'notes-clipboard-meego':'Notes', 'silisili-meego':'silisili'}
MANAGED = DESKTOP | EXTENSIONS.keys() | {'meego-guide','meego-store','utdeck-wine-5t'}
EXTENSIONS_ENABLED = True
SILISILI_ENABLED = True
RELEASES = 'https://github.com/gmicroul/MeeGo-Store/releases/download/'
PROXY = ''


def check(ok):
    if not ok:
        raise ValueError('invalid catalog')


def proxy_address(value):
    if not value:
        return ''
    m = re.fullmatch(r'(?:http://)?([A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?):([0-9]{1,5})',value)
    check(m and 0 < int(m[2]) <= 65535)
    return 'http://'+m[1]+':'+m[2]


class GithubOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url=urllib.parse.urlsplit(newurl)
        check(url.scheme=='https' and url.netloc in ('github.com','api.github.com',
              'release-assets.githubusercontent.com','objects.githubusercontent.com'))
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def connect(request,timeout):
    proxy=proxy_address(PROXY)
    handler=urllib.request.ProxyHandler({'https':proxy} if proxy else {})
    return urllib.request.build_opener(handler,GithubOnly()).open(request,timeout=timeout)


def asset_url(p):
    check(p['package'] in MANAGED and p['status']=='available')
    check(re.fullmatch(r'[a-z0-9][a-zA-Z0-9.-]{0,63}',p['release']))
    return RELEASES+p['release']+'/'+p['package']+'_arm64.deb'


def verify(raw, signature):
    check(0 < len(raw) <= LIMIT and len(signature) == 64)
    with tempfile.TemporaryDirectory() as tmp:
        index, sig = Path(tmp)/'index', Path(tmp)/'signature'
        index.write_bytes(raw)
        sig.write_bytes(signature)
        rc = subprocess.run(['/usr/bin/openssl','pkeyutl','-verify','-pubin','-inkey',APP/'store.pub',
                             '-rawin','-in',index,'-sigfile',sig],timeout=3,capture_output=True)
        check(rc.returncode == 0)
    data = json.loads(raw)
    check(data['schema'] == 1 and data['target'] == TARGET)
    check(type(data['revision']) is int and 0 < data['revision'] < 2**31)
    check(0 < len(data['packages']) <= 512)
    seen = set()
    for p in data['packages']:
        name = p['package']
        check(re.fullmatch('[a-z0-9][a-z0-9.+-]{1,99}', name) and name not in seen)
        seen.add(name)
        check(all(isinstance(p[k],str) and len(p[k]) <= n for k,n in
                  [('name',80),('category',48),('description',1024),('depends',8192),('version',100)]))
        check(re.fullmatch('[0-9][A-Za-z0-9.:+~-]*',p['version']))
        check(all(type(p[k]) is int and 0 < p[k] < 2**48 for k in ('bytes','installedBytes')))
        check(re.fullmatch('[a-f0-9]{64}',p['sha256']))
        check(p['status'] in ('pending','available'))
        if p['status']=='available' and name in MANAGED:
            asset_url(p)
    return data


def fetch(path):
    request = urllib.request.Request(API+path, headers={'User-Agent':'MeeGo-Store-5T/0.3.2',
                                                       'Cache-Control':'no-cache',
                                                       'Accept':'application/vnd.github+json'})
    with connect(request,6) as r:
        check(r.url.startswith(API))
        raw = r.read(2*LIMIT+1)
        check(len(raw) <= 2*LIMIT)
        return json.loads(raw)


def online():
    # Resolve both files from the same immutable Git tree. The Contents API
    # may omit the binary signature, so use the blob endpoints for both.
    tree = fetch('trees/main')
    check(not tree.get('truncated'))
    files = {p['path']:p for p in tree['tree'] if p['type']=='blob'}
    def blob(name):
        meta = files[name]
        check(re.fullmatch('[0-9a-f]{40}',meta['sha']) and 0 < meta['size'] <= LIMIT)
        obj = fetch('blobs/'+meta['sha'])
        check(obj['sha']==meta['sha'] and obj['encoding']=='base64')
        value = base64.b64decode(''.join(obj['content'].split()),validate=True)
        check(len(value)==meta['size'])
        return value
    return blob('index.json'), blob('index.json.sig')


def installed():
    output = subprocess.check_output(['/usr/bin/dpkg-query','-W','-f=${Package}\t${Architecture}\t${db:Status-Status}\t${Version}\\n'],text=True,timeout=5)
    return {n:v for n,a,s,v in (line.split('\t') for line in output.splitlines())
            if a=='arm64' and s=='installed'}


def dependencies(p,versions):
    result = [(n,v) for n,v in re.findall(r'([a-z0-9.+-]+) \(= ([^)]*)\)',p['depends']) if n in MANAGED]
    # The Settings launcher composes the reader's views. Native v6 does not need it.
    if p.get('package')=='silisili-meego' and 'n9-store-v6' not in versions:
        result.append(('linuxdo-meego','0.1.0-1+meego5.6'))
    return result


def compatibility(name,versions):
    if name!='silisili-meego':return ''
    if 'n9-store-v6' in versions:
        if versions['n9-store-v6']!='1.0.0-1+meego6.4':return '需要 V6 商店适配包 6.4。'
    elif versions.get('n9-settings')!='1.0.0-1+meego6.1':
        return '此桌面缺少兼容的 Settings 或 V6 商店适配包。'
    if not SILISILI_ENABLED:return '请保存工作并重新加载桌面，启用 Store 0.3.2。'
    return ''


def requirements(apps,versions,name):
    # List each missing dependency once, with prerequisites first. Never
    # schedule other packages implicitly when the user confirms one package.
    result=[]
    def visit(pkg,stack):
        check(pkg not in stack)
        for dep,version in dependencies(apps[pkg],versions):
            check(apps[dep]['version']==version)
            if versions.get(dep)==version or dep in result:continue
            visit(dep,stack|{pkg})
            result.append(dep)
    visit(name,set())
    return result


def dependents(apps,versions,name):
    return [pkg for pkg,p in apps.items() if pkg in versions and name in dict(dependencies(p,versions))]


def emit(data, versions, source, warning='', checked=0):
    apps = {p['package']:p for p in data['packages']}
    rows=[]
    for name, p in apps.items():
        row = {k:p[k] for k in ('package','name','category','description','version','bytes','installedBytes')}
        current = versions.get(name,'')
        row['installed'] = current
        row['available'] = name in MANAGED and p['status']=='available'
        if name in EXTENSIONS:
            row['available'] = row['available'] and EXTENSIONS_ENABLED
            row['extensionTask'] = EXTENSIONS[name]
        row['digest'] = p['sha256']
        row['runtime'] = p.get('runtime') is True
        row['newer'] = bool(current and current!=p['version'] and subprocess.run(
            ['/usr/bin/dpkg','--compare-versions',current,'lt',p['version']],timeout=2).returncode==0)
        row['reason'] = compatibility(name,versions)
        if row['reason']:row['available']=False
        direct = [n for n,v in dependencies(p,versions)] if not row['reason'] else []
        row['requirements'] = [apps[n]['name'] for n in direct]
        missing=requirements(apps,versions,name) if not row['reason'] else []
        row['missing']=[{'name':apps[n]['name'],'package':n,'bytes':apps[n]['bytes']} for n in missing]
        row['blockedBy']=[apps[n]['name'] for n in dependents(apps,versions,name)]
        row['desktop']=name in DESKTOP
        row['requiresWine'] = 'utdeck-meego' in direct and 'utdeck-wine-5t (' in apps['utdeck-meego']['depends']
        rows.append(row)
    print(json.dumps(dict(rows=rows,source=source,warning=warning,checked=checked,revision=data['revision']),
                     ensure_ascii=False,separators=(',',':')),flush=True)


def run(force):
    versions = installed()
    raw = (APP/'index.json').read_bytes()
    data = verify(raw,(APP/'index.json.sig').read_bytes())
    checked = 0
    try:
        with CACHE.open('rb') as f:
            signature = f.read(64)
            cached = f.read(LIMIT+1)
            saved = verify(cached,signature)
            check(saved['revision'] > data['revision'] or raw==cached)
            data, raw, checked = saved, cached, int(os.fstat(f.fileno()).st_mtime)
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
        pass
    source = 'cache' if checked else 'bundled'
    emit(data,versions,source,checked=checked)
    if not force and 0 <= time.time()-checked < 1800:
        return
    try:
        candidate, signature = online()
        new = verify(candidate,signature)
        check(new['revision'] > data['revision'] or candidate==raw)
    except (ValueError,TypeError,KeyError,subprocess.SubprocessError):
        emit(data,versions,source,'目录校验失败，仍显示上次验证的内容。',checked)
        return
    except Exception:
        emit(data,versions,source,'代理连接失败，请检查地址和端口。' if PROXY else '无法连接 GitHub，正在显示离线目录。',checked)
        return
    warning=''
    try:
        CACHE.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=CACHE.parent, delete=False) as f:
            f.write(signature+candidate)
            f.flush()
            os.fsync(f.fileno())
            os.replace(f.name,CACHE)
    except OSError:
        warning='目录已验证，但无法保存离线副本。'
    emit(new,versions,'github',warning,int(time.time()))


if __name__=='__main__':
    if os.getuid()!=32011 or os.geteuid()!=32011:
        raise SystemExit('phablet only')
    os.umask(0o077)
    # A running 0.3.0 desktop still uses its original C++ allowlist after
    # updating the files on disk. Hide unsupported actions until reload.
    SILISILI_ENABLED = sys.argv[3:] == ['extensions','silisili']
    EXTENSIONS_ENABLED = SILISILI_ENABLED or sys.argv[3:] == ['extensions']
    PROXY=proxy_address(sys.argv[2]) if len(sys.argv)>2 else ''
    run(sys.argv[1]=='refresh')
