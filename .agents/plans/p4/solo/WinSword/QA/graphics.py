"""Run the QA player in a child of a private, non-visible Win32 window for IMGUI tests."""
import ctypes as ct
from ctypes import wintypes as wt
import os, subprocess, time

def graphics(exe, log, env):
    if log.exists(): raise ValueError(log)
    ui = ct.WinDLL('user32',use_last_error=True)
    ui.CreateWindowExW.argtypes = [wt.DWORD,wt.LPCWSTR,wt.LPCWSTR,wt.DWORD,ct.c_int,ct.c_int,ct.c_int,ct.c_int,
                                   wt.HWND,wt.HMENU,wt.HINSTANCE,wt.LPVOID]
    ui.CreateWindowExW.restype = wt.HWND
    ui.DestroyWindow.argtypes = [wt.HWND]
    ui.SetLayeredWindowAttributes.argtypes = [wt.HWND,wt.DWORD,wt.BYTE,wt.DWORD]
    ui.ShowWindow.argtypes = [wt.HWND,ct.c_int]
    ui.ShowWindowAsync.argtypes = [wt.HWND,ct.c_int]
    ui.GetWindowThreadProcessId.argtypes = [wt.HWND,ct.POINTER(wt.DWORD)]
    ui.FindWindowExW.argtypes = [wt.HWND,wt.HWND,wt.LPCWSTR,wt.LPCWSTR]
    ui.FindWindowExW.restype = wt.HWND
    ui.IsWindowVisible.argtypes = [wt.HWND]
    hwnd = ui.CreateWindowExW(0x080800a0,'STATIC','QA',0x80000000,-16000,-16000,1280,720,None,None,None,None)
    if not hwnd: raise ct.WinError(ct.get_last_error())
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    args = [exe,'-force-d3d11','-parentHWND',str(hwnd),'-logFile',log,'-screen-fullscreen','0',
            '-screen-width','1280','-screen-height','720','-silent-crashes','-noanalytics','-noaudio']
    child_env = dict(os.environ,**env,P4_QA_GRAPHICS='child',HTTP_PROXY='http://127.0.0.1:1',HTTPS_PROXY='http://127.0.0.1:1')
    try:
        # Off-screen, alpha zero, click-through, no activation. A hidden/minimized host suppresses IMGUI.
        if not ui.SetLayeredWindowAttributes(hwnd,0,0,2): raise ct.WinError(ct.get_last_error())
        ui.ShowWindow(hwnd,4)
        with subprocess.Popen(args, cwd=exe.parent, env=child_env, startupinfo=si,
                              creationflags=subprocess.CREATE_NO_WINDOW) as proc:
            try:
                until = time.monotonic()+240
                msg = wt.MSG()
                observed = None
                while proc.poll() is None:
                    if time.monotonic() > until: raise RuntimeError('graphics timeout')
                    # SW_HIDE also hides the embedded window. On this Unity version that disables
                    # OnGUI and vsync altogether. Wake only our own child under the invisible host.
                    child = ui.FindWindowExW(hwnd,None,'UnityWndClass',None)
                    if child:
                        pid = wt.DWORD()
                        ui.GetWindowThreadProcessId(child,ct.byref(pid))
                        if pid.value != proc.pid: raise RuntimeError('unexpected child pid')
                        visible = bool(ui.IsWindowVisible(child))
                        if observed != visible:
                            print('QA embedded child',proc.pid,'renderable',visible,flush=True)
                            observed = visible
                        if not visible: ui.ShowWindowAsync(child,4)
                    while ui.PeekMessageW(ct.byref(msg),None,0,0,1):
                        ui.TranslateMessage(ct.byref(msg))
                        ui.DispatchMessageW(ct.byref(msg))
                    time.sleep(.02)
            finally:
                if proc.poll() is None: proc.terminate()
            if proc.returncode: raise RuntimeError((proc.returncode, log))
    finally:
        ui.DestroyWindow(hwnd)
