"""Smoke-test copies only; leave Player, existing profiles and desktop input untouched."""
import ctypes as ct, shutil, time
from ctypes import wintypes as win
from build import *

def private_copy():
    idle()
    check(digest(HERE/'Player.sha256')=='29ee3d571ca32e307a6cde56203e18e66a98806d92bc16733247fb6e17b56d5f','Manifest')
    check(digest(WORK/'inspect.log')=='6a5b69ed4788c53ea2dd618244b33eceb8e72e1690bc0f9ff4f44dfdaa0cfb3a','Prior DLL inspection')
    check(digest(WORK/'audio.json')=='4b3da5f2705a771014d7cda71916b05c40aa33a6d888550b09a40dfaa08c9a20','PCM audit')
    files={line[66:]:line[:64] for line in (HERE/'Player.sha256').read_text('utf8').splitlines()}
    check(not os.path.lexists(PLAYER/'CampaignProfile') and index(PLAYER)==files,'Unexpected delivery data')
    path=clean(WORK/('startup-'+str(time.time_ns())))
    path.mkdir()
    for k in files: copy_entry(path,k)
    check(index(path)==files and not os.path.lexists(path/'CampaignProfile'),'Copy mismatch')
    print('Using',path,flush=True)
    return path,files

def copy_entry(path,k):
    clean(path/k).parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(clean(PLAYER/k),clean(path/k))

def command(args):
    r=subprocess.run(['pwsh','-NoProfile','-NonInteractive',*args],cwd=folder,env=env(folder),timeout=15,
                     creationflags=subprocess.CREATE_NO_WINDOW,check=True,stdout=subprocess.PIPE)
    return r.stdout

def network(pid,name):
    script='''$idToSample=PID_NUMBER
    $tcp=@(Get-NetTCPConnection -OwningProcess $idToSample -ErrorAction SilentlyContinue)
    $udp=@(Get-NetUDPEndpoint -OwningProcess $idToSample -ErrorAction SilentlyContinue)
    Get-Process -Id $idToSample -ErrorAction Stop | Out-Null
    [pscustomobject]@{tcp=$tcp.Count;udp=$udp.Count}|ConvertTo-Json -Compress'''
    raw=command(['-Command',script.replace('PID_NUMBER',str(pid))])
    save(folder/(name+'-bindings.json'),raw)
    check(json.loads(raw)=={'tcp':0,'udp':0},'Unexpected socket')

u=ct.WinDLL('user32',use_last_error=True)
u.CreateWindowExW.restype=win.HWND
u.CreateWindowExW.argtypes=[win.DWORD,win.LPCWSTR,win.LPCWSTR,win.DWORD,ct.c_int,ct.c_int,ct.c_int,ct.c_int,
                            win.HWND,win.HMENU,win.HINSTANCE,win.LPVOID]
u.GetWindow.argtypes=[win.HWND,win.UINT]; u.GetWindow.restype=win.HWND
u.GetWindowThreadProcessId.argtypes=[win.HWND,ct.POINTER(win.DWORD)]
u.PostMessageW.argtypes=[win.HWND,win.UINT,win.WPARAM,win.LPARAM]
u.DestroyWindow.argtypes=[win.HWND]

def run(name):
    idle()
    check(clean(profile).parent==folder and all(digest(folder/p)==h for p,h in inventory.items()),'Player drift')
    if profile.exists(): check(set(index(profile))<={'save.json','input.json','preferences.json'},'Unexpected profile contents')
    log=clean(folder/(name+'.log'))
    check(not os.path.lexists(log),'Existing log')
    host=u.CreateWindowExW(0x08000080,'STATIC','Audio Smoke',0x80000000,-22000,-22000,1280,720,None,None,None,None)
    if not host: raise ct.WinError(ct.get_last_error())
    si=subprocess.STARTUPINFO(); si.dwFlags|=subprocess.STARTF_USESHOWWINDOW; si.wShowWindow=subprocess.SW_HIDE
    try:
        args=[folder/'Campaign.exe','-parentHWND',str(host),'-screen-fullscreen','0','-force-d3d11','-runInBackground',
              '-logFile',log,'-crash-report-folder',folder/'Crash']
        if name!='muted': args.append('-noaudio')
        with subprocess.Popen(args,cwd=folder,env=env(folder),startupinfo=si) as proc:
            msg=win.MSG(); end=time.monotonic()+40; ready=None; sampled=False
            try:
                while proc.poll() is None:
                    while u.PeekMessageW(ct.byref(msg),None,0,0,1):
                        u.TranslateMessage(ct.byref(msg)); u.DispatchMessageW(ct.byref(msg))
                    if time.monotonic()>end: raise TimeoutError(log)
                    text=log.read_text('utf8',errors='replace') if log.exists() else ''
                    if ready is None and 'M4 campaign ready: C1-01' in text: ready=time.monotonic()
                    if ready and time.monotonic()-ready>1.5:
                        if not sampled:
                            network(proc.pid,name)
                            sampled=True
                        child=u.GetWindow(host,5); pid=win.DWORD()
                        if child and u.GetWindowThreadProcessId(child,ct.byref(pid)) and pid.value==proc.pid:
                            u.PostMessageW(child,0x0010,0,0)
                    time.sleep(.05)
            except BaseException:
                if proc.poll() is None: proc.kill()
                raise
            check(sampled and proc.returncode==0,(proc.returncode,log))
    finally: u.DestroyWindow(host)
    text=log.read_text('utf8',errors='replace')
    check(all(t in text for t in ('Direct3D 11','Town v02 ready: 8 layers, 2 masks, H11, gate','M4 campaign ready: C1-01','· Lv.1')),log)
    check(not any(t in text for t in ('Exception','声音资源未加载','PlayerConnection initialized','Multi-casting','Started UDP')),log)
    print('PASS',name,'D3D11 C1-01, exit 0, TCP/UDP snapshot 0',flush=True)

def prefs(case):
    text=command(['-File',HERE/'preferences.ps1','-Case',case])
    save(folder/('preferences-'+case+'.log'),text)
    print(text.decode('utf8',errors='replace').strip(),flush=True)

folder,inventory=private_copy()
profile=folder/'CampaignProfile'
run('first')
fresh=index(profile)
check(set(fresh)=={'save.json','input.json'},'Fresh defaults')
hero=json.loads((profile/'save.json').read_text('utf-8-sig'))
check(hero['version']==3 and json.loads(hero['payload'])['level']==1,'Fresh hero')
prefs('mute')
snap=index(profile)
run('muted')
check(snap==index(profile),'Preferences changed during restart')
prefs('reload')
pref=clean(profile/'preferences.json')
pref.rename(clean(folder/'valid-fixture.json'))
save(pref,'{"version":1,"audio":')
bad=index(profile)
run('malformed')
check(bad==index(profile) and fresh.items()<=bad.items(),'Invalid file or progress changed')
prefs('invalid')
check(index(PLAYER)==inventory and not (PLAYER/'CampaignProfile').exists(),'Delivery drift')
save(folder/'results.json',json.dumps(dict(fresh=fresh,muted=snap,invalid=bad,player=digest(HERE/'Player.sha256')),indent=2))
print('PASS private restarts; malformed file and hero/input bytes preserved; delivery clean')
