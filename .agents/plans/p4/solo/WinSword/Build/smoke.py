"""Check the real Windows build and launch an isolated D3D11 copy, with the production DLL."""
import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import secrets
import shutil
import struct
import subprocess
import tempfile
import time

from build import COMPANY, PRODUCT, OUT, PLAYER, check, digest, load, output, ready
import full


def private_case(name):
    case = OUT/name
    check(case.resolve(strict=True) == case and case.parent == OUT and case.name.startswith('run-'),case)
    ready(case)
    return case


def textures(case):
    # J34 removes the two developer-only laboratory sheets required by the J30 source counter.
    # Build the exact player-only set from the verified inputs and use the same binary reader.
    source = case/'Project/Assets/Resources'
    pinned = {line.split('  ',1)[1]:line[:64] for line in (case/'inputs.sha256').read_text(encoding='utf8').splitlines()}
    images = {}
    for png in (source/'P4').rglob('*.png'):
        key = png.relative_to(source).with_suffix('').as_posix().lower()
        check(key not in images and digest(png) == pinned[png.relative_to(case/'Project').as_posix()], png)
        with png.open('rb') as f:
            header = f.read(24)
        check(header.startswith(b'\x89PNG\r\n\x1a\n') and header[12:16] == b'IHDR', png)
        images[key] = struct.unpack('>II',header[16:24])
    check(len(images) == 174 and images['p4/finale/silencer'] == (2048,1920), len(images))
    scanner = load(PLAYER/'Atlas/scan.py')
    check(not scanner.scan(output(case)/'Campaign_Data', images, False), 'Unexpected texture import')


def request_close(pid):
    user = ctypes.WinDLL('user32',use_last_error=True)
    requested = False
    def visit(hwnd, _):
        nonlocal requested
        found = wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd,ctypes.byref(found))
        if found.value == pid:
            name = ctypes.create_unicode_buffer(256)
            user.GetClassNameW(hwnd,name,len(name))
            if name.value == 'UnityWndClass':
                requested = bool(user.PostMessageW(hwnd,0x10,0,0))  # WM_CLOSE to this test player's window only.
        return True
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.GetClassNameW.argtypes = [wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    user.PostMessageW.argtypes = [wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
    enum = ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    user.EnumWindows(enum(visit),0)
    return requested


def launch(case):
    run = Path(tempfile.mkdtemp(prefix='smoke-',dir=case))
    origin = output(case)
    private = run/'Player'
    print(run,flush=True)
    check(not any(origin.glob('CampaignProfile*')), origin)
    shutil.copytree(origin,private,ignore=shutil.ignore_patterns('*DoNotShip*'),copy_function=shutil.copyfile)
    tag = ('QA'+secrets.token_hex(16))[:len(PRODUCT)]
    save = Path(os.environ['USERPROFILE'])/'AppData/LocalLow'/COMPANY/tag
    check(not save.exists() and save.resolve() == save, save)
    info = private/'Campaign_Data/app.info'
    check(info.read_bytes().splitlines() == [COMPANY.encode(),PRODUCT.encode()], info)
    for file in (info, private/'Campaign_Data/globalgamemanagers'):
        data = file.read_bytes()
        check(data.count(PRODUCT.encode()) == 1, file)
        file.write_bytes(data.replace(PRODUCT.encode(),tag.encode()))
    for file in ('Campaign.exe','UnityPlayer.dll','Campaign_Data/Managed/DnfPixel.Campaign.dll'):
        check(digest(output(case)/file) == digest(private/file), file)
    log = run/'graphics.log'
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = subprocess.SW_HIDE
    args = [private/'Campaign.exe','-batchmode','-force-d3d11','-logFile',log,'-screen-fullscreen','0',
            '-screen-width','1280','-screen-height','720','-silent-crashes','-noanalytics']
    proc = subprocess.Popen(args, cwd=private, startupinfo=si, creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        deadline = time.monotonic()+40
        while proc.poll() is None and time.monotonic() < deadline:
            time.sleep(0.5)
            if log.exists() and 'M4 campaign ready:' in log.read_text(encoding='utf8',errors='replace'):
                time.sleep(4)
                break
        check(proc.poll() is None, 'unexpected early player exit')
        if request_close(proc.pid):
            proc.wait(timeout=12)
            check(proc.returncode == 0,log)
        else:
            # Batchmode can have no top-level Unity window. This is a startup probe only.
            print('No Unity window in batchmode; stopping private startup probe.',flush=True)
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=10)
    text = log.read_text(encoding='utf8',errors='replace')
    for line in text.splitlines():
        if any(s in line for s in ['Renderer:', 'Direct3D', 'ready:', 'Exception', 'ERROR']):
            print(line)
    check('Direct3D 11' in text and 'M4 campaign ready:' in text and
          'Town v02 ready:' in text and 'Exception' not in text and 'ERROR' not in text, log)
    check((save/'CampaignProfile/input.json').is_file(), 'Isolated settings missing')
    print('PASS D3D11 production assembly',tag,digest(log),flush=True)
    return log


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--check-only',action='store_true')
    args = parser.parse_args()
    case = private_case(args.run)
    full.player(case,load(PLAYER/'Atlas/scan.py'))
    textures(case)
    if not args.check_only:
        log = launch(case)
        (case/'smoke.json').write_text(json.dumps(dict(log=log.relative_to(case).as_posix(),
            sha=digest(log),raw=digest(case/'raw.sha256')),indent=2),encoding='utf8')
