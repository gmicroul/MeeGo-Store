"""Compose the Store with supported v5 desktop configurations in private mounts."""
import hashlib, os, runpy, subprocess, sys, tempfile
from pathlib import Path

base = Path('/home/phablet/n9-shell')
app = Path('/opt/meego-store')
desktop = app/'desktop'
rec,deck,shot = (desktop/n for n in ('recorder.py','deck.py','shot.py'))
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
    if name=='N9Compositor.qml':
        # Keep the capture endpoints attached to the output. The shell blocks
        # them on lock, disconnect, removal and during package replacement.
        replace('/opt/screenshot-meego/ui/Overlay.qml','/opt/meego-store/desktop/Overlay.qml')
        return text
    if name=='StatusMenu.qml':
        replace('width:parent.width;height:168','visible:!!Catalog.desktop["截图"]\n            width:parent.width;height:168')
        replace('readonly property string phase:', 'visible:!!Catalog.desktop["录屏"]\n            readonly property string phase:')
        for label,icon in [('截图','screenshot-meego/ui/shot.png'),('录屏','sail-recorder-meego/ui/sail-recorder.png')]:
            path='"file:///opt/'+icon+'"'
            replace('iconSource:'+(' ' if label=='录屏' else '')+path,
                    'iconSource:Catalog.desktop["'+label+'"] ? '+path+' : ""')
        return text
    if name=='N9Shell.qml':
        # Only the game launcher watches installation directories on v5.
        replace('CinemaLauncher.installed ? [cinemaApp] : []','[cinemaApp]')
        replace('value:shell.locked || !HardwareInput.displayOn',
                'value:!Catalog.desktop["截图"] || Catalog.changing==="screenshot-meego" || shell.locked || !HardwareInput.displayOn')
        replace('property: "blocked"; value: shell.locked',
                'property: "blocked"; value: !Catalog.desktop["录屏"] || Catalog.changing==="sail-recorder-meego" || shell.locked')
        replace('        if (!findApp(name))','''        const changing = ({"screenshot-meego":"截图","sail-recorder-meego":"录屏",
                           "utdeck-meego":"UTDeck","ibaotv-meego":"小宝影院","meego-guide":"使用指南"})[Catalog.changing]
        if (name === changing || !findApp(name))''')
        end=text.index('\n\n    readonly property var ',text.index('    property var apps:'))
        if not text[:end].endswith('])'):raise RuntimeError('unexpected apps model')
        text=text[:end]+'''.filter(a=>Catalog.desktop[a.name] !== false).concat([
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
                function onDesktopChanged(){
                    for (const name of shell.openApps.slice()) {
                        if (Catalog.desktop[name] !== false) continue
                        if (shell.screen==="app" && shell.currentAppName===name) shell.returnToHome(true)
                        else shell.removeOpenApp(name)
                    }
                }
                function onGuideChanged(){
                    if(shell.currentAppName==="使用指南" && shell.screen==="app")shell.returnToHome(true)
                    else shell.removeOpenApp("使用指南")
                }
            }
''')
    else:
        replace('source: "file:///opt/ibaotv-native/ibaotv-native-256.png"',
                'source: Catalog.desktop["小宝影院"] ? "file:///opt/ibaotv-native/ibaotv-native-256.png" : ""')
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


def compose(unit):
    if unit=='shell':
        if (digest(base/'AppView.qml'),digest(platform))!=layouts.get(digest(base/'N9Shell.qml')):
            raise RuntimeError('unsupported v5 layout')
        names=('N9Shell.qml','AppView.qml','StatusMenu.qml')
    else:
        if digest(base/'N9Compositor.qml') not in ('117df373dacb253f528c4278f5f0e90419eeb80ef2a678f6db4a7be60b8dc9dc',
                                                    '5ab26eea8ce51ea04540e9653ee0287428f24ae4440d51bb6a64dc279069793c'):
            raise RuntimeError('unsupported compositor')
        names=('N9Compositor.qml',)
    for path,sha in expected.items():
        if digest(path)!=sha:raise RuntimeError('unsupported '+path.name)
    layers={path:runpy.run_path(str(path)) for path in (rec,deck,shot)}
    files={}
    for name in names:
        data=((base if name=='StatusMenu.qml' else desktop)/name).read_bytes()
        text=layers[rec]['adapt'](name,data)
        if name in ('N9Shell.qml','AppView.qml'):text=layers[deck]['change'](name,text)
        files[name]=change(name,layers[shot]['change'](name,text))
    return files


def activate(unit,check):
    if os.path.samefile('/proc/1/ns/mnt','/proc/self/ns/mnt'):
        raise RuntimeError('private mounts required')
    files={base/n:text.encode() for n,text in compose(unit).items()}
    # Give inline QML components a fresh mtime per session (Qt 6.4 cache).
    page=app/'Store.qml' if unit=='shell' else desktop/'Overlay.qml'
    files[page]=page.read_bytes()
    mounted=[]
    def bind(src,dst):
        subprocess.run(['/usr/bin/mount','-o','bind,ro',src,dst],check=True)
        mounted.append(dst)
    try:
        if unit=='shell':bind(desktop/'libn9platform.so',platform)
        for dst,data in files.items():
            with tempfile.NamedTemporaryFile(dir='/run/n9-wayland') as fresh:
                fresh.write(data);fresh.flush();bind(fresh.name,dst)
        os.environ['QML_IMPORT_PATH']=os.environ['QML2_IMPORT_PATH']=str(app/'qml')
        if check:subprocess.run(['/home/.v5-graphics/store-check',*files],check=True)
    except Exception:
        for dst in reversed(mounted):subprocess.run(['/usr/bin/umount',dst])
        raise


if __name__=='__main__':
    unit=sys.argv[1]
    if unit not in ('shell','compositor'):sys.exit(2)
    check='--check' in sys.argv
    try:activate(unit,check)
    except Exception as exc:
        if check:raise
        print('MeeGo Store disabled:',exc,file=sys.stderr)
        for adapter,pkg in [(shot,'screenshot-meego'),(deck,'utdeck-meego'),(rec,'sail-recorder-meego')]:
            if adapter==deck and unit!='shell':continue
            path=Path('/opt')/pkg/'launch.py'
            if path.is_file() and digest(path)==expected[adapter]:
                os.execv('/usr/bin/python3',['python3','-I','-B',str(path),unit])
    if not check:
        cmd=str(base/f'n9-{unit}-launch.sh');os.execv(cmd,[cmd])
