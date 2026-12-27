"""Try a window-only readback and key messages on an isolated, unmodified DLL first."""
from pathlib import Path
import ctypes as c
from ctypes import wintypes as w
import json, sys, tempfile, time, shutil, os, secrets
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
QA = HERE.parent/'WinSword/QA'
sys.path.insert(0, str(QA))
from replay import check, snapshot, digest, replace, fingerprint, TMP
OUT = TMP/'p4-walkqa'
OLD = TMP/'p4-win-sword/run-uzww46nv'

def private(case, prefix):
    check(case.resolve(strict=True) == case and case.is_relative_to(TMP),case)
    check(OUT.resolve()==OUT and not (case/'Project/Temp/UnityLockfile').exists(),case)
    OUT.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=OUT,prefix=prefix+'-'))
    print(run,flush=True)
    package = case/'Project/Builds/Campaign'
    manifest = case/'raw.sha256'
    expected = {n:h for h,n in (s.split('  ',1) for s in manifest.read_text(encoding='utf-8-sig').splitlines())}
    check(not any(package.glob('CampaignProfile*')) and expected==snapshot(package),manifest)
    shutil.copytree(package,run/'Player',copy_function=shutil.copyfile,ignore=shutil.ignore_patterns('*DoNotShip*'))
    tag = 'QA'+secrets.token_hex(5)
    data = run/'Player/Campaign_Data'
    check((data/'app.info').read_bytes().splitlines()==[b'DuskBell',b'SwordJourney'],data)
    user = Path(os.environ['USERPROFILE'])/'AppData/LocalLow/DuskBell'/tag
    check(user.resolve()==user and not user.exists(),tag)
    changed = [data/'app.info',data/'globalgamemanagers']
    for f in changed: f.write_bytes(replace(f.read_bytes(),b'SwordJourney',tag.encode()))
    files = snapshot(run/'Player')
    check({n for n in expected if expected[n]!=files.get(n)}=={p.relative_to(run/'Player').as_posix() for p in changed},tag)
    info = dict(raw=digest(manifest),source=case.name,identity=tag,origin=fingerprint(expected),count=len(expected),
                dll=files['Campaign_Data/Managed/DnfPixel.Campaign.dll'],native=fingerprint(files))
    (run/'inputs.json').write_text(json.dumps(info,indent=2),encoding='utf8')
    return run, info

def screenshot(child,quiet=False):
    ui = c.WinDLL('user32'); gd = c.WinDLL('gdi32')
    for f,ret,types in [(gd.CreateCompatibleDC,w.HDC,[w.HDC]),
        (gd.CreateDIBSection,w.HBITMAP,[w.HDC,w.LPVOID,w.UINT,c.POINTER(w.LPVOID),w.HANDLE,w.DWORD]),
        (gd.SelectObject,w.HANDLE,[w.HDC,w.HANDLE]),(gd.DeleteObject,w.BOOL,[w.HANDLE]),(gd.DeleteDC,w.BOOL,[w.HDC]),
        (ui.PrintWindow,w.BOOL,[w.HWND,w.HDC,w.UINT])]: f.restype, f.argtypes = ret,types
    dc = gd.CreateCompatibleDC(None)
    pixels = w.LPVOID()
    hdr = (c.c_int*10)(40,1280,-720,1+(32<<16),0,0,0,0,0,0)
    bitmap = gd.CreateDIBSection(dc,c.byref(hdr),0,c.byref(pixels),None,0)
    check(bitmap and pixels.value,'DIB')
    prev = gd.SelectObject(dc,bitmap)
    try:
        # PW_CLIENTONLY | PW_RENDERFULLCONTENT. Never read a desktop DC.
        success = ui.PrintWindow(child,dc,3)
        img = Image.frombytes('RGB',(1280,720),c.string_at(pixels,1280*720*4),'raw','BGRX')
        check(success,'PrintWindow')
        if not quiet: print('PrintWindow',success,'range',img.getextrema(),flush=True)
        return img
    finally:
        gd.SelectObject(dc,prev); gd.DeleteObject(bitmap); gd.DeleteDC(dc)

def play(run, case, info, probe,delay=0.02):
    log = run/'native.log'
    # Reuse the official QA's invisible child-window loop, after its process ID check.
    src = replace((QA/'graphics.py').read_text(encoding='utf8'), 'if not visible: ui.ShowWindowAsync(child,4)',
                  'if not visible: ui.ShowWindowAsync(child,4)\n                        elif probe(proc, child, ui): break')
    src = replace(src,'if proc.returncode: raise RuntimeError((proc.returncode, log))','print("probe stopped",proc.pid)')
    src = replace(src,'time.sleep(.02)',f'time.sleep({float(delay)})')
    src = replace(src,'time.monotonic()+240','time.monotonic()+60')
    ns = {'probe':probe}
    exec(compile(src,str(QA/'graphics.py'),'exec'),ns)
    ns['graphics'](run/'Player/Campaign.exe',log,{})
    check(info['origin']==fingerprint(snapshot(case/'Project/Builds/Campaign')),case)
    check(info['native']==fingerprint(snapshot(run/'Player')),run)
    text=log.read_text(encoding='utf8',errors='replace')
    check('Exception' not in text and 'Direct3D 11' in text and 'M4 campaign ready:' in text and 'Town v02 ready:' in text,log)

def native(case):
    run, info = private(case,'native')
    log = run/'native.log'
    start = None; index = 0
    def probe(proc,child,ui):
        nonlocal start,index
        if not start:
            if not log.exists() or 'M4 campaign ready:' not in log.read_text(encoding='utf8',errors='replace'): return False
            start=time.monotonic()
        elapsed=time.monotonic()-start
        if elapsed<[2,3.1,4,7][index]: return False
        if index==3: return True
        img = screenshot(child)
        img.save(run/f'native{index}.png')
        ui.PostMessageW.argtypes = [w.HWND,w.UINT,w.WPARAM,w.LPARAM]
        if index<2:
            check(ui.PostMessageW(child,0x100+index,0x25,0x014B0001 | (0xC0000000 if index else 0)),child)
        else: ui.PostMessageW(child,0x10,0,0)
        index+=1
        return False
    play(run, case, info, probe)

if __name__=='__main__': native(OLD)
