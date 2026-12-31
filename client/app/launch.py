"""Compose the Store with supported v5 desktop configurations in private mounts."""
import hashlib, os, runpy, subprocess, sys, tempfile
from pathlib import Path

base = Path('/home/phablet/n9-shell')
shot = Path('/opt/screenshot-meego/launch.py')
app = Path('/opt/meego-store')
rec = Path('/opt/sail-recorder-meego/launch.py')
deck = Path('/opt/utdeck-meego/launch.py')
platform = Path('/usr/lib/aarch64-linux-gnu/qt6/qml/N9/Platform/libn9platform.so')
expected = {
    rec:'5810f2c8928af9417185bfb943a2c0ec4f7bcc0c65b98ade890d1df9cf9aa0c4',
    deck:'737e711ec1b6a20a3a8b7537dce658aa29447873e553bc37f81ff79416901b69',
    shot:'9517d045565769a1bfc3ba761dcbdc77334128f41a8ab1d3cab550c76c7a63cf',
    shot.parent/'libn9platform.so':'d35d941bcf3f88fbd4936ec2aa631e0268bc7db2c5c2f2baec8f1ce32e2bd552',
    base/'StatusMenu.qml':'f701ef05919ff21f8aefe124cb546e62eecfddfa94cd6825bce577f9fc6c9215',
}
layouts = {
    '5b908e09eec2921346e1be0b83bb15923923beaa095d541ee7a2a99ebd6f4a84':(
        '01eb09973c88f51327013410af9c1a914c4b127b033d3d953a2fb2c568536290',
        '16f4f48d5482127c8e10f10cb7f85f9c8ef6d02580a67a1bf9439abfb34af0c8'),
    '1ae46484b3ce782bbfc3eb2787a631398ca574bfd254981bca2e14cb904337c4':(
        '3515241becc15318720fe28d43a1236d940ceaa3dc3a53d75e06e5b2cfbd084f',
        'dbe1050b449d63899d9e95e278d976fe3c0e8fb16e395188673b42d3e10ef694')}


def change(name,text):
    def replace(anchor,new):
        nonlocal text
        if text.count(anchor)!=1:
            raise RuntimeError(name+': desktop mismatch')
        text=text.replace(anchor,new)
    text='import N9.Store 1.0\n'+text
    if name=='N9Shell.qml':
        end=text.index('\n\n    readonly property var ',text.index('    property var apps:'))
        if not text[:end].endswith('])'):raise RuntimeError('unexpected apps model')
        text=text[:end]+'''.concat([
        { name: "Store", icon: "icons/meego/icon-l-ovi-store.png", glyph: "S", colorA: "#4197da", colorB: "#18329e" }],
        Catalog.guide ? [{name:"使用指南",icon:"icons/meego/icon-l-user-guide.png",glyph:"?",colorA:"#239dd5",colorB:"#146aa0"}] : [])'''+text[end:]
        replace('            id: appView\n', '''            id: appView
            storeEntries:shell.apps.map(a=>a.name)
            onStoreLaunch:function(name){
                if(["截图","小宝影院","录屏","UTDeck","使用指南"].includes(name))shell.openApp(name,shell.appOriginView)
            }
            onStoreHome:shell.returnToHome(false)
            Connections {
                target: Catalog
                function onGuideChanged(){
                    if(shell.currentAppName==="使用指南" && shell.screen==="app")shell.returnToHome(true)
                    else shell.removeOpenApp("使用指南")
                }
            }
''')
    else:
        replace('    id: appView\n','    id: appView\n    property var storeEntries: []\n    signal storeLaunch(string name)\n    signal storeHome()\n')
        replace('    readonly property var livePages: ({','    readonly property var livePages: ({\n        Store: storeLoader, "使用指南": guideLoader,')
        replace('        Loader {\n            id: phoneLoader','''        Loader {
            id: guideLoader
            y: Theme.statusHeight; width:parent.width; height:parent.height-y
            active:!!Catalog.guide && appView.openApps.includes("使用指南")
            visible:appView.opened && appView.appName==="使用指南"
            source:Catalog.guide
            Connections {target:guideLoader.item; function onHome(){appView.storeHome()}}
        }
        Loader {
            id: storeLoader
            y: Theme.statusHeight; width:parent.width; height:parent.height-y
            active:appView.openApps.includes("Store")
            visible:appView.opened && appView.appName==="Store"
            source:"file:///opt/meego-store/Store.qml"
            Binding { target:storeLoader.item; property:"openTasks"; value:appView.openApps; when:!!storeLoader.item }
            Binding { target:storeLoader.item; property:"entries"; value:appView.storeEntries; when:!!storeLoader.item }
            Connections {
                target:storeLoader.item
                function onLaunch(name){appView.storeLaunch(name)}
                function onHome(){appView.storeHome()}
            }
        }
        Loader {
            id: phoneLoader''')
    return text


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compose(enabled):
    files={n:(base/n).read_bytes() for n in ('N9Shell.qml','AppView.qml','StatusMenu.qml')}
    layout=layouts[hashlib.sha256(files['N9Shell.qml']).hexdigest()]
    if (hashlib.sha256(files['AppView.qml']).hexdigest(),digest(platform))!=layout:
        raise RuntimeError('unsupported v5 layout')
    if not enabled <= {rec,deck,shot} or (deck in enabled and rec not in enabled) or (shot in enabled and (deck not in enabled or layout[1].startswith('16f4'))):
        raise RuntimeError('incomplete legacy integration')
    for path in enabled | {base/'StatusMenu.qml'} | ({shot.parent/'libn9platform.so'} if shot in enabled else set()):
        if digest(path)!=expected[path]:raise RuntimeError('unsupported '+path.name)
    layers={path:runpy.run_path(str(path)) for path in enabled}
    for name,data in files.items():
        text=layers[rec]['adapt'](name,data) if rec in enabled else data.decode()
        if deck in enabled and name!='StatusMenu.qml':text=layers[deck]['change'](name,text)
        if shot in enabled:text=layers[shot]['change'](name,text)
        files[name]=change(name,text) if name!='StatusMenu.qml' else text
    return files


def activate(check):
    if os.path.samefile('/proc/1/ns/mnt','/proc/self/ns/mnt'):
        raise RuntimeError('private mounts required')
    enabled={path for path in (rec,deck,shot) if path.is_file()}
    files={base/n:text.encode() for n,text in compose(enabled).items()}
    # Give inline QML components a fresh mtime per session (Qt 6.4 cache).
    files[app/'Store.qml']=(app/'Store.qml').read_bytes()
    mounted=[]
    def bind(src,dst):
        subprocess.run(['/usr/bin/mount','-o','bind,ro',src,dst],check=True)
        mounted.append(dst)
    try:
        if shot in enabled:bind(shot.parent/'libn9platform.so',platform)
        for dst,data in files.items():
            with tempfile.NamedTemporaryFile(dir='/run/n9-wayland') as fresh:
                fresh.write(data);fresh.flush();bind(fresh.name,dst)
        imports=[app]+[path.parent for path in (shot,deck,rec) if path in enabled]
        os.environ['QML_IMPORT_PATH']=os.environ['QML2_IMPORT_PATH']=':'.join(str(p/'qml') for p in imports)
        if check:subprocess.run(['/home/.v5-graphics/store-check',*files],check=True)
    except Exception:
        for dst in reversed(mounted):subprocess.run(['/usr/bin/umount',dst])
        raise


if __name__=='__main__':
    check='--check' in sys.argv
    try:activate(check)
    except Exception as exc:
        if check:raise
        print('MeeGo Store disabled:',exc,file=sys.stderr)
        for path in (shot,deck,rec):
            if path.is_file() and digest(path)==expected[path]:
                os.execv('/usr/bin/python3',['python3','-I','-B',str(path),'shell'])
    if not check:
        cmd=str(base/'n9-shell-launch.sh');os.execv(cmd,[cmd])
