"""Start an unmodified copy in a hidden child window. Never read a player's saves."""
import ctypes as ct
from ctypes import wintypes as win
import json
import shutil
import subprocess
import time
from pathlib import Path
from run import WORK, PLAYER, checked, local_env

folder = checked(WORK / ('startup-' + str(time.time_ns())))
folder.mkdir()
for name in ('Campaign.exe','Campaign_Data','MonoBleedingEdge','UnityPlayer.dll','UnityCrashHandler64.exe'):
    path = checked(PLAYER / name)
    if path.is_dir():
        shutil.copytree(path, folder / name)
    else:
        shutil.copy2(path, folder / name)
u = ct.WinDLL('user32',use_last_error=True)
u.CreateWindowExW.restype = win.HWND
u.CreateWindowExW.argtypes = [win.DWORD,win.LPCWSTR,win.LPCWSTR,win.DWORD,ct.c_int,ct.c_int,ct.c_int,ct.c_int,
                              win.HWND,win.HMENU,win.HINSTANCE,win.LPVOID]
u.GetWindow.argtypes = [win.HWND,win.UINT]
u.GetWindow.restype = win.HWND
u.GetWindowThreadProcessId.argtypes = [win.HWND,ct.POINTER(win.DWORD)]
u.PostMessageW.argtypes = [win.HWND,win.UINT,win.WPARAM,win.LPARAM]
u.DestroyWindow.argtypes = [win.HWND]
def start(name,goal):
    log=folder/(name+'.log')
    host = u.CreateWindowExW(0x08000080,'STATIC','M4 Play Smoke',0x80000000,-22000,-22000,1280,720,None,None,None,None)
    if not host: raise ct.WinError(ct.get_last_error())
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
            while proc.poll() is None:
                while u.PeekMessageW(ct.byref(msg),None,0,0,1):
                    u.TranslateMessage(ct.byref(msg))
                    u.DispatchMessageW(ct.byref(msg))
                if time.monotonic() > end:
                    proc.kill()
                    raise TimeoutError(str(log))
                text = log.read_text(encoding='utf-8',errors='replace') if log.exists() else ''
                if ready is None and goal in text: ready = time.monotonic()
                if ready is not None and time.monotonic() - ready > 1.5:
                    child = u.GetWindow(host,5)
                    pid = win.DWORD()
                    if child and u.GetWindowThreadProcessId(child,ct.byref(pid)) and pid.value == proc.pid:
                        u.PostMessageW(child,0x0010,0,0)  # WM_CLOSE only to this owned child
                time.sleep(.05)
            assert proc.returncode == 0, (proc.returncode,log)
    finally:
        u.DestroyWindow(host)
    text = log.read_text(encoding='utf-8')
    assert 'Direct3D 11' in text and goal in text and 'Town v02 ready: 8 layers, 2 masks, H11, gate' in text and 'Exception' not in text, log
    print('PASS private D3D11 startup, town v02 masks + H11, clean exit:',log,flush=True)

start('player','M4 campaign ready: C1-01')
save = json.loads((folder/'CampaignProfile/save.json').read_text(encoding='utf-8-sig'))
assert save['version'] == 3 and json.loads(save['payload'])['level'] == 1
assert (folder/'CampaignProfile/input.json').is_file()

profile=folder/'CampaignProfile'
assert not (PLAYER/'CampaignProfile').exists()
def snapshot(): return {f.name:f.read_bytes() for f in profile.glob('*.json')}
fresh=snapshot()
start('reload','M4 campaign ready: C1-01')
assert fresh==snapshot()
print('PASS private fresh Lv1 v3 save and bindings unchanged on restart')
# Import only our isolated campaign regression's ending into another test directory.
probe=checked(Path((WORK/'campaign.log').read_text('utf-8').splitlines()[0].split('test: ')[1]))
assert probe.parent==WORK and probe.name.startswith('probe-campaign-')
profile.rename(folder/'FreshLv1')
profile.mkdir()
for name in ['save.json','input.json']:
    shutil.copy2(checked(probe/name),profile/name)
late=snapshot()
start('ending','· Lv.90')
assert late==snapshot() and not (PLAYER/'CampaignProfile').exists()
assert json.loads(json.loads(late['save.json'])['payload'])['level']==90
print('PASS private Lv90 ending reloaded, profile and bindings unchanged, no delivery saves')
