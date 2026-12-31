"""Extend the installed screenshot overlay inside n9-shell's private namespace."""
import hashlib, os, runpy, subprocess, sys, tempfile
from pathlib import Path

base = Path('/home/phablet/n9-shell')
shot = Path('/opt/screenshot-meego/launch.py')
app = Path('/opt/meego-store')


def change(name,text):
    def replace(anchor,new):
        nonlocal text
        if text.count(anchor)!=1:
            raise RuntimeError(name+': desktop mismatch')
        text=text.replace(anchor,new)
    if name=='N9Shell.qml':
        replace('colorB: "#084468" }])','''colorB: "#084468" },
        { name: "Store", icon: "icons/meego/icon-l-ovi-store.png", glyph: "S", colorA: "#4197da", colorB: "#18329e" }])''')
        replace('            onShotHome:', '''            onStoreLaunch:function(name){
                if(["截图","小宝影院","录屏","UTDeck"].includes(name))shell.openApp(name,shell.appOriginView)
            }
            onStoreHome:shell.returnToHome(false)
            onShotHome:''')
    else:
        replace('    id: appView\n','    id: appView\n    signal storeLaunch(string name)\n    signal storeHome()\n')
        replace('    readonly property var livePages: ({','    readonly property var livePages: ({\n        Store: storeLoader,')
        replace('        Loader {\n            id: shotLoader','''        Loader {
            id: storeLoader
            y: Theme.statusHeight; width:parent.width; height:parent.height-y
            active:appView.openApps.includes("Store")
            visible:appView.opened && appView.appName==="Store"
            source:"file:///opt/meego-store/Store.qml"
            Connections {
                target:storeLoader.item
                function onLaunch(name){appView.storeLaunch(name)}
                function onHome(){appView.storeHome()}
            }
        }
        Loader {
            id: shotLoader''')
    return text


def activate(check):
    if os.path.samefile('/proc/1/ns/mnt','/proc/self/ns/mnt'):
        raise RuntimeError('private mounts required')
    if hashlib.sha256(shot.read_bytes()).hexdigest()!='9517d045565769a1bfc3ba761dcbdc77334128f41a8ab1d3cab550c76c7a63cf':
        raise RuntimeError('unsupported screenshot launcher')
    # Compose both transformations before the screenshot launcher mounts and
    # unlinks its temporary files. Its rollback then covers the complete shell.
    start=runpy.run_path(str(shot))['activate']
    original=start.__globals__['change']
    def combined(name,text):
        result=original(name,text)
        return change(name,result) if name in ('N9Shell.qml','AppView.qml') else result
    start.__globals__['change']=combined
    # Qt 6.4 can reuse stale compiled inline components across packaged
    # builds sharing a fixed mtime. Give just this page a fresh timestamp
    # in the shell namespace. Keep the normal cache for existing apps.
    page=app/'Store.qml'
    with tempfile.NamedTemporaryFile(dir='/run/n9-wayland') as fresh:
        fresh.write(page.read_bytes())
        fresh.flush()
        subprocess.run(['/usr/bin/mount','-o','bind,ro',fresh.name,page],check=True)
    start('shell',False)
    paths=[base/n for n in ('N9Shell.qml','AppView.qml')]
    for key in ('QML_IMPORT_PATH','QML2_IMPORT_PATH'):
        os.environ[key]=str(app/'qml')+':'+os.environ[key]
    if check:
        subprocess.run(['/home/.v5-graphics/store-check',*paths,app/'Store.qml'],check=True)


if __name__=='__main__':
    check='--check' in sys.argv
    try:activate(check)
    except Exception as exc:
        if check:raise
        print('MeeGo Store disabled:',exc,file=sys.stderr)
        os.execv('/usr/bin/python3',['python3','-I','-B',str(shot),'shell'])
    if not check:
        cmd=str(base/'n9-shell-launch.sh');os.execv(cmd,[cmd])
