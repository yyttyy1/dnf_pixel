"""Hidden-window smoke test of an independently verified GM Player, using disposable copies only."""
import ctypes as ct
from ctypes import wintypes as win
import json
import shutil
import subprocess
import time
from build import WORK, PLAYER, PROJECT, RUNTIME_ID, checked, digest, index, local_env, require, save

check = WORK.parent/'m4-gm-release-check/run-utmhowno'
report = (check/'results.log').read_text('utf8')
dll = PLAYER/'Campaign_Data/Managed/Assembly-CSharp.dll'
require('Inspected prebuilt development DLL '+digest(checked(dll)) in report and
        'PASS offline matrix and guarded rule replay' in report and 'disk attempts = 0' in report and
        'PASS six HUD commands present; no direct profile or keybinding path' in report, 'No verified Player')
require(digest(check/'sources.json') == RUNTIME_ID and
        all(digest(PROJECT/p) == h for p,h in json.loads((check/'sources.json').read_bytes()).items()), 'Runtime drift')
boot = (PLAYER/'Campaign_Data/boot.config').read_text('utf8')
require([s for s in boot.splitlines() if s.startswith('player-connection-')]==[
        'player-connection-multicast=false','player-connection-listen-address=127.0.0.1','player-connection-debug=0']
        and 'wait-for-native-debugger=0' in boot, 'Unsafe PlayerConnection defaults')
require(not (PLAYER/'CampaignProfile').exists(), 'Existing profile')
source = index(PLAYER)
require(not any(p.lower().endswith(('.log','.bak','.tmp','save.json','input.json')) for p in source), 'Unexpected state')
folder = checked(WORK/('startup-'+str(time.time_ns())))
shutil.copytree(PLAYER,folder)
require(index(folder)==source, 'Incomplete copy')
u = ct.WinDLL('user32',use_last_error=True)
u.CreateWindowExW.restype = win.HWND
u.CreateWindowExW.argtypes = [win.DWORD,win.LPCWSTR,win.LPCWSTR,win.DWORD,ct.c_int,ct.c_int,ct.c_int,ct.c_int,
                              win.HWND,win.HMENU,win.HINSTANCE,win.LPVOID]
u.GetWindow.argtypes = [win.HWND,win.UINT]
u.GetWindow.restype = win.HWND
u.GetWindowThreadProcessId.argtypes = [win.HWND,ct.POINTER(win.DWORD)]
u.PostMessageW.argtypes = [win.HWND,win.UINT,win.WPARAM,win.LPARAM]
u.DestroyWindow.argtypes = [win.HWND]


def verify_bindings(pid, name):
    # Read only this smoke process's own bindings; never open a socket or contact a peer.
    command = r'''
    $smokePid=[int]$env:GM_SMOKE_PID
    $tcp=@(Get-NetTCPConnection -OwningProcess $smokePid -ErrorAction SilentlyContinue)
    $udp=@(Get-NetUDPEndpoint -OwningProcess $smokePid -ErrorAction SilentlyContinue)
    Get-Process -Id $smokePid -ErrorAction Stop | Out-Null
    [pscustomobject]@{
        tcp=$tcp.Count; udp=$udp.Count;
        external=@(($tcp+$udp) | Where-Object { $_.LocalAddress -notin '127.0.0.1','::1' }).Count
        connected=@($tcp | Where-Object { $_.State -ne 'Listen' }).Count
    } | ConvertTo-Json -Compress
    '''
    result = subprocess.run(['pwsh','-NoProfile','-NonInteractive','-Command',command],
                            env=dict(local_env(),GM_SMOKE_PID=str(pid)),cwd=folder,timeout=12,
                            creationflags=subprocess.CREATE_NO_WINDOW,capture_output=True,check=True)
    status = json.loads(result.stdout)
    save(folder/(name+'-bindings.json'),result.stdout)
    print('Player bindings during town:',status,flush=True)
    return status['external']==0 and status['connected']==0 and status['udp']==0


def start(name):
    log = folder/(name+'.log')
    host = u.CreateWindowExW(0x08000080,'STATIC','GM Player Smoke',0x80000000,-22000,-22000,1280,720,None,None,None,None)
    if not host:
        raise ct.WinError(ct.get_last_error())
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    try:
        args = [folder/'Campaign.exe','-parentHWND',str(host),'-screen-fullscreen','0','-force-d3d11',
                '-runInBackground','-noaudio','-logFile',log]
        with subprocess.Popen(args,cwd=folder,startupinfo=startup,env=local_env()) as proc:
            msg = win.MSG()
            end = time.monotonic()+35
            ready = None
            bindings = None
            while proc.poll() is None:
                while u.PeekMessageW(ct.byref(msg),None,0,0,1):
                    u.TranslateMessage(ct.byref(msg))
                    u.DispatchMessageW(ct.byref(msg))
                if time.monotonic() > end:
                    proc.kill()
                    raise TimeoutError(str(log))
                text = log.read_text('utf8',errors='replace') if log.exists() else ''
                if ready is None and 'M4 campaign ready: C1-01' in text:
                    ready = time.monotonic()
                if ready is not None and time.monotonic()-ready > 1.5:
                    if bindings is None:
                        try:
                            bindings = verify_bindings(proc.pid,name)
                        except Exception:
                            proc.kill()
                            raise
                    child = u.GetWindow(host,5)
                    pid = win.DWORD()
                    if child and u.GetWindowThreadProcessId(child,ct.byref(pid)) and pid.value == proc.pid:
                        u.PostMessageW(child,0x0010,0,0)
                time.sleep(.05)
            require(proc.returncode==0, (proc.returncode,log))
    finally:
        u.DestroyWindow(host)
    text=log.read_text('utf8',errors='replace')
    require(all(s in text for s in ('Direct3D 11','Town v02 ready: 8 layers, 2 masks, H11, gate',
                                    'M4 campaign ready: C1-01','· Lv.1')),log)
    require(bindings and not any(s in text for s in
            ('Exception','PlayerConnection initialized','Multi-casting','Started UDP target info broadcast')),log)
    require(not (PLAYER/'CampaignProfile').exists(), 'Build modified')
    print('PASS',name,log,flush=True)


start('fresh')
require(not (folder/'CampaignProfile').exists(), 'Profile created')
profile = folder/'CampaignProfile'
profile.mkdir()
for name in ('save.json','save.json.bak','save.json.tmp','input.json'):
    save(profile/name,('synthetic do not read '+name).encode())
before = index(profile)
start('restart')
require(before==index(profile) and source==index(PLAYER), 'Canaries or delivery modified')
print('PASS clean first launch; four synthetic canaries and original Player unchanged at restart')
