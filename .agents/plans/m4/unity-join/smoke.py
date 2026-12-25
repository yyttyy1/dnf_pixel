"""Start an unmodified copy on an offscreen host; no input or player accounts are shared."""
import ctypes as ct
from ctypes import wintypes as win
import json
from pathlib import Path
import shutil
import subprocess
import time

work = Path(__file__).resolve().parents[3] / 'tmp/m4-join-review'
assert work.resolve() == work and (work / 'Player/Campaign.exe').is_file()
folder = work / ('startup-' + str(time.time_ns()))
shutil.copytree(work / 'Player',folder,ignore=shutil.ignore_patterns('CampaignProfile'))
log = folder / 'player.log'
u = ct.WinDLL('user32',use_last_error=True)
u.CreateWindowExW.restype = win.HWND
u.CreateWindowExW.argtypes = [win.DWORD,win.LPCWSTR,win.LPCWSTR,win.DWORD,ct.c_int,ct.c_int,ct.c_int,ct.c_int,
                              win.HWND,win.HMENU,win.HINSTANCE,win.LPVOID]
u.GetWindow.argtypes = [win.HWND,win.UINT]
u.GetWindow.restype = win.HWND
u.PostMessageW.argtypes = [win.HWND,win.UINT,win.WPARAM,win.LPARAM]
u.DestroyWindow.argtypes = [win.HWND]
host = u.CreateWindowExW(0x08000080,'STATIC','M4 Campaign Smoke',0x90000000,-22000,-22000,1280,720,None,None,None,None)
if not host: raise ct.WinError(ct.get_last_error())
startup = subprocess.STARTUPINFO()
startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
startup.wShowWindow = subprocess.SW_HIDE
try:
    args = [folder/'Campaign.exe','-parentHWND',str(host),'-screen-fullscreen','0','-force-d3d11',
            '-runInBackground','-noaudio','-logFile',log]
    with subprocess.Popen(args,cwd=folder,startupinfo=startup) as proc:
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
            if ready is None and 'M4 campaign ready: C1-01' in text: ready = time.monotonic()
            if ready is not None and time.monotonic() - ready > 1.5:
                child = u.GetWindow(host,5)
                if child: u.PostMessageW(child,0x0010,0,0)  # close only this copy
            time.sleep(.05)
        assert proc.returncode == 0, (proc.returncode,log)
finally:
    u.DestroyWindow(host)
text = log.read_text(encoding='utf-8')
assert 'Direct3D 11' in text and 'M4 campaign ready: C1-01' in text and 'Exception' not in text, log
save = json.loads((folder/'CampaignProfile/save.json').read_text(encoding='utf-8-sig'))
assert save['version'] == 3 and json.loads(save['payload'])['level'] == 1
assert (folder/'CampaignProfile/input.json').is_file()
print('PASS D3D11 / C1-01 / private fresh Lv1 v3 save / input / closed normally:',log)
