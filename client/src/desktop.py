"""Collect only the desktop adapters from the four signed 5t-v5-005 packages."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

FILES = {
    'ibaotv-meego': {'overlay/'+name:'desktop/'+name for name in
                     ('N9Shell.qml','AppView.qml','N9Compositor.qml')},
    'sail-recorder-meego': {'launch.py':'desktop/recorder.py'},
    'utdeck-meego': {'launch.py':'desktop/deck.py','UTDeck.LICENSE':'desktop/UTDeck.LICENSE'},
    'screenshot-meego': {'launch.py':'desktop/shot.py','libn9platform.so':'desktop/libn9platform.so',
                         'ui/Overlay.qml':'desktop/Overlay.qml','ui/camera.png':'desktop/camera.png'},
}
for pkg,module,lib in [('sail-recorder-meego','Recorder','sailrecorder'),
                       ('screenshot-meego','Shot','screenshot'),('utdeck-meego','Deck','utdeck')]:
    for name in ('qmldir','lib'+lib+'.so'):
        path=f'qml/N9/{module}/{name}'
        FILES[pkg][path]=path


def collect(source,dest):
    index=Path(__file__).resolve().parents[1]/'app/index.json'
    packages={p['package']:p for p in json.loads(index.read_bytes())['packages']}
    for pkg,files in FILES.items():
        deb=source/(pkg+'_arm64.deb')
        with deb.open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest()!=packages[pkg]['sha256']:
                raise ValueError('unexpected package: '+pkg)
        prefix='./opt/'+('ibaotv-native' if pkg=='ibaotv-meego' else pkg)+'/'
        wanted={prefix+k:dest/v for k,v in files.items()}
        with subprocess.Popen(['dpkg-deb','--fsys-tarfile',deb],stdout=subprocess.PIPE) as dpkg:
            with tarfile.open(fileobj=dpkg.stdout,mode='r|') as tar:
                for member in tar:
                    if member.name not in wanted or not member.isfile():continue
                    target=wanted.pop(member.name)
                    target.parent.mkdir(parents=True,exist_ok=True)
                    target.write_bytes(tar.extractfile(member).read())
                    target.chmod(0o644)
            dpkg.stdout.read()
            if dpkg.wait() or wanted:raise ValueError('missing adapters: '+pkg)


if __name__=='__main__':
    collect(Path(os.environ.get('STORE_PACKAGES',Path.home()/'Downloads/MeeGo-Store/5t-v5-005')),Path(sys.argv[1]))
