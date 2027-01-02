"""One transaction per transient system unit. No local paths, shell commands or URLs from QML."""
import fcntl
import errno
import hashlib
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import sys
import tempfile
import time

APP=Path(__file__).resolve().parent
sys.path.insert(0,str(APP))
import catalog

STATE=Path('/var/lib/meego-store')
CANCEL=Path('/run/meego-store.cancel')
LIMIT=160*1024*1024


class Refused(Exception): pass


def need(ok,message):
    if not ok: raise Refused(message)


def writable():
    for path in ('/var/lib','/var/lib/dpkg','/opt','/usr'):
        need(not os.statvfs(path).f_flag & os.ST_RDONLY,
             '系统分区只读。请先将系统切换为可写，再重试。')


def check_space(size):
    free=min(shutil.disk_usage(STATE).free,shutil.disk_usage('/userdata').free)
    need(free>size+128*1024*1024,'系统分区或共享存储空间不足，请清理后重试。')


def report(message,progress=-1,cancel=False,done=False):
    try:
        print(json.dumps(dict(message=message,progress=progress,cancellable=cancel,done=done)),flush=True)
    except BrokenPipeError:
        # Losing the display must not interrupt dpkg or its recovery.
        sys.stdout=open(os.devnull,'w')


def output(*args):
    return subprocess.check_output(args,stderr=subprocess.DEVNULL,text=True,timeout=15).strip()


def guard():
    need(output('dpkg','--print-architecture')=='arm64','设备架构不匹配。')
    for modem in ('/ril_0','/ril_1'):
        calls=output('busctl','call','org.ofono',modem,'org.ofono.VoiceCallManager','GetCalls')
        need(calls=='a(oa{sv}) 0','请在通话结束后重试。')
    for f in Path('/proc').glob('[0-9]*/comm'):
        try:
            proc=f.read_text().strip().lower()
            if proc.startswith('python') and b'encoder.py' in f.with_name('cmdline').read_bytes():
                raise Refused('请先停止录屏。')
            if proc.endswith('.exe') or proc.startswith(('wine','wowbox')):
                raise Refused('请先结束游戏。')
        except OSError:continue
        need(proc not in ('mpv','ibaotv-native','supertuxkart','game.exe','wineserver','wine','wine64',
                          'box64','utdeck','diablo ii.exe','dpkg','apt','apt-get','unattended-upgr'),'请先结束游戏、播放或其他安装任务。')
    need(not output('dpkg','--audit'),'请先处理未完成的系统软件包操作。')


def fetch(proxy,args,limit,target=None):
    command=['/usr/bin/setpriv','--reuid=phablet','--regid=phablet','--groups=3003','--no-new-privs',
             '/usr/bin/python3','-I','-B',str(APP/'transport.py'),proxy,*args]
    buf=bytearray()
    count=0
    percent=-1
    deadline=time.monotonic()+(1800 if target else 60)
    with subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                          cwd='/',env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','HOME':'/home/phablet'}) as proc:
        try:
            with selectors.DefaultSelector() as events:
                events.register(proc.stdout,selectors.EVENT_READ)
                while True:
                    need(not CANCEL.exists(),'下载已取消。')
                    need(time.monotonic()<deadline,'下载超时，请重试。')
                    if not events.select(0.2):continue
                    part=os.read(proc.stdout.fileno(),65536)
                    if not part:break
                    count+=len(part)
                    need(count<=limit,'文件大小不匹配。')
                    if target is None:buf.extend(part)
                    else:
                        target.write(part)
                        value=100*count//limit
                        if value!=percent:
                            percent=value
                            report('正在下载…',percent,True)
            need(proc.wait(timeout=3)==0,'下载失败，请检查网络或代理后重试。')
        finally:
            if proc.poll() is None:proc.kill()
    return bytes(buf)


def atomic(path,data):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(f.name,path)
    fd=os.open(path.parent,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)


def resolve(raw,signature,name,revision,digest):
    data=catalog.verify(raw,signature)
    base=catalog.verify((APP/'index.json').read_bytes(),(APP/'index.json.sig').read_bytes())
    known=STATE/'catalog'
    old=known.read_bytes() if known.exists() else None
    for prev,original in [(base,(APP/'index.json').read_bytes())]+([(catalog.verify(old[64:],old[:64]),old[64:])] if old else []):
        need(data['revision']>prev['revision'] or raw==original,'目录版本已变更，请刷新。')
    need(data['revision']==revision,'请刷新目录后重新确认。')
    row=next((p for p in data['packages'] if p['package']==name),None)
    need(row and row['status']=='available' and name in catalog.MANAGED and row['sha256']==digest,'该版本尚未开放或目录已变更。')
    catalog.asset_url(row)
    atomic(known,signature+raw)
    return row


def plan(action,name,old,new):
    need(name in catalog.MANAGED,'该软件包不在管理范围内。')
    if action=='remove':
        need(name!='meego-store' and old,'不允许卸载商店或未安装的应用。')
    elif action=='install':need(not old and name!='meego-store','应用已安装或不能独立安装，请刷新。')
    elif action=='upgrade':
        need(old and subprocess.run(['dpkg','--compare-versions',old,'lt',new]).returncode==0,'没有适用的更新。')
    else:raise Refused('未知操作。')


def validate(file,p):
    need(file.stat().st_size==p['bytes'],'安装包大小不匹配。')
    with file.open('rb') as f:
        need(hashlib.file_digest(f,'sha256').hexdigest()==p['sha256'],'安装包 SHA-256 校验失败。')
    for field,value in [('Package',p['package']),('Version',p['version']),('Architecture','arm64'),('Depends',p['depends'])]:
        need(output('dpkg-deb','-f',file,field)==value,'安装包元数据不匹配。')


def download(proxy,p,path):
    need(0<p['bytes']<=LIMIT,'安装包超出当前版本限制。')
    catalog.asset_url(p)
    with path.open('wb') as f:
        fetch(proxy,[p['package'],p['release'],str(p['bytes'])],p['bytes'],f)
        f.flush();os.fsync(f.fileno())
    validate(path,p)


def simulate(action,name,path):
    mode='remove' if action=='remove' else 'install'
    arg=name if action=='remove' else str(path)
    try:
        preview=output('apt-get','-s','--no-download','--no-install-recommends',mode,arg)
        changes=[line.split()[:2] for line in preview.splitlines() if line.startswith(('Inst ','Remv ','Purg '))]
        need(changes==[['Remv' if action=='remove' else 'Inst',name]],'操作会更改其他软件包，已阻止。')
        output('dpkg','--no-act','-r' if action=='remove' else '-i',arg)
    except subprocess.CalledProcessError:
        raise Refused('依赖未满足、应用被依赖或系统正在安装。')


def check_dependencies(action,name,apps,versions):
    if action=='remove':
        blocked=catalog.dependents(apps,versions,name)
        need(not blocked,'仍被以下应用使用：'+'、'.join(apps[n]['name'] for n in blocked))
    else:
        reason=catalog.compatibility(name,versions)
        need(not reason,reason)
        missing=catalog.requirements(apps,versions,name)
        need(not missing,'请先安装：'+'、'.join(apps[n]['name'] for n in missing))


def apply(action,p,old,newdeb,backup):
    name=p['package']
    journal=STATE/'unfinished'
    atomic(journal,json.dumps({'action':action,'package':name,'from':old,'to':p['version']}).encode())
    args=['-r',name] if action=='remove' else ['-i',str(newdeb)]
    def dpkg(*args):
        subprocess.run(['/usr/bin/dpkg',*args],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL,check=True)
    try:
        dpkg(*args)
        expected='' if action=='remove' else p['version']
        need(catalog.installed().get(name,'')==expected,'安装状态异常。')
        if expected:need(not output('dpkg','--verify',name),'已安装文件校验失败。')
    except Exception:
        report('操作未完成，正在恢复…')
        try:
            if old:dpkg('-i',str(backup))
            else:dpkg('-r',name)
            need(catalog.installed().get(name,'')==old and not output('dpkg','--audit'),'恢复失败。')
            if old:need(not output('dpkg','--verify',name),'恢复文件校验失败。')
        except Exception:raise Refused('自动恢复未完成，已保留恢复文件，请联系维护者。')
        journal.unlink()
        raise Refused('操作失败，已恢复原来的安装状态。')
    if action!='remove':os.replace(newdeb,backup)
    else:backup.unlink(missing_ok=True)
    journal.unlink()


def run(action,name,revision,digest,installed,proxy):
    if installed=='-':installed=''
    if proxy=='-':proxy=''
    need(name in catalog.MANAGED and action in ('install','upgrade','remove'),'不支持此操作。')
    proxy=catalog.proxy_address(proxy)
    need(not (STATE/'unfinished').exists(),'有未完成的安装，请先检查软件包状态。')
    guard()
    report('正在验证最新目录…',-1,True)
    blob=fetch(proxy,['index'],catalog.LIMIT+64)
    p=resolve(blob[64:],blob[:64],name,int(revision),digest)
    apps={item['package']:item for item in json.loads(blob[64:])['packages']}
    versions=catalog.installed()
    old=versions.get(name,'')
    need(old==installed,'已安装版本发生变化，请刷新。')
    plan(action,name,old,p['version'])
    check_dependencies(action,name,apps,versions)
    if action=='remove':simulate(action,name,None)
    payload=p['installedBytes'] if action!='remove' else 0
    check_space(payload+(p['bytes'] if action!='remove' else 0))
    backup=STATE/(name+'.deb')
    with tempfile.TemporaryDirectory(dir=STATE) as tmp:
        path=Path(tmp)/(name+'.deb')
        if old:
            previous=p if old==p['version'] else p.get('previous',{})
            need(previous.get('version')==old and previous.get('package')==name,'没有可验证的旧版本恢复包。')
            try:validate(backup,previous)
            except (OSError,Refused):
                check_space(payload+previous['bytes']+(p['bytes'] if action!='remove' else 0))
                report('正在准备恢复包…',-1,True)
                download(proxy,previous,path)
                os.replace(path,backup)
        if action!='remove':download(proxy,p,path)
        report('正在检查依赖和安装状态…')
        writable()
        check_space(payload)
        guard()
        versions=catalog.installed()
        need(versions.get(name,'')==old,'安装状态已改变。')
        check_dependencies(action,name,apps,versions)
        simulate(action,name,path)
        need(not CANCEL.exists(),'下载已取消。')
        report('正在卸载…' if action=='remove' else '正在安装…')
        apply(action,p,old,path,backup)
    text={'install':'安装完成。','upgrade':'升级完成。','remove':'已卸载，用户数据保留。'}[action]
    if name=='meego-store':text+='请保存工作并重启手机以启用新版商店。'
    if name in catalog.EXTENSIONS:text+='请保存工作并重新加载桌面，或重启手机使更改生效。'
    report(text,done=True)


if __name__=='__main__':
    if os.getuid()!=0 or len(sys.argv)!=7:sys.exit(2)
    os.environ.clear()
    os.environ.update(PATH='/usr/sbin:/usr/bin:/sbin:/bin',HOME='/root',LANG='C.UTF-8',LC_ALL='C.UTF-8',
                      DEBIAN_FRONTEND='noninteractive')
    os.umask(0o077)
    try:
        writable()
        STATE.mkdir(mode=0o700,exist_ok=True)
        with (STATE/'lock').open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            run(*sys.argv[1:])
    except Refused as exc:
        report(str(exc));sys.exit(1)
    except OSError as exc:
        report({errno.EROFS:'系统分区只读，请开启系统可写模式后重试。',
                errno.ENOSPC:'存储空间不足。',errno.EAGAIN:'已有安装任务正在运行。'}.get(
                    exc.errno,'无法访问安装文件，请检查系统状态。'));sys.exit(1)
    except Exception as exc:
        print(type(exc).__name__,file=sys.stderr)
        report('验证失败或系统繁忙，请刷新后重试。');sys.exit(1)
