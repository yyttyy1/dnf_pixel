"""Build a disposable DuskTown Windows player and capture its full backbuffer, including IMGUI."""
from pathlib import Path
import sys, subprocess, time, json, shutil, re, difflib
import ctypes as ct
from ctypes import wintypes as win
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'unity-trial'))
import run as trial
from PIL import Image
TMP = HERE/'.work'
PROJECT = TMP/('M' if 'mono' in sys.argv else 'B')
EXE = PROJECT/'Builds/DuskTown/DnfPixelM3.exe'
trial.TMP, trial.PROJECT, trial.OUT = TMP, PROJECT, HERE
KIT=trial.ROOT/'.agents/art/production-v1'
GAME=trial.HUD.with_name('M3TownGame.cs')

def install():
    ui=PROJECT/'Assets/Resources/TownU4'
    ui.mkdir(parents=True,exist_ok=True)
    files={}
    groups={'U1':'bell-clasp button-danger button-disabled button-focus button-hover button-normal button-pressed focus keycap lock panel selected tooltip well',
            'I2':'bell_gate experience hp mountain_trial mp sentry_route','U4':'top bottom hook roof knot','I1':'*'}
    for k,names in groups.items():
        for name in names.split():
            for p in (KIT/k/'png').glob(name+'.png'):
                if p.stem.startswith('frame_'): continue
                shutil.copyfile(p,ui/(p.stem+'.bytes'))
                files[p.relative_to(trial.ROOT).as_posix()]=trial.sha(p)
    if len(files)!=len(list(ui.glob('*.bytes'))): raise RuntimeError('Unexpected HUD texture set')
    trial.write(TMP/'parts.json',files)
    base=(trial.ROOT/trial.HUD).read_text('utf8')
    text=base[:base.index('            GUI.matrix = Matrix4x4.TRS')] + '''            if (Game.Mode == M3Mode.Town) { DrawTown(scale,offsetX,offsetY); return; }
            var original = GUI.matrix;
            GUI.matrix = Matrix4x4.TRS(new Vector3(offsetX, offsetY, 0), Quaternion.identity,
                new Vector3(scale, scale, 1));
            try { DrawDungeon(); } finally { GUI.matrix = original; }
        }

''' + (HERE/'Town.cs.src').read_text('utf8') + base[base.index('        private void DrawDungeon()'):]
    text=text.replace('private Vector2 inventoryScroll;', '').replace('        \n','\n').replace('selectedInstanceId = null;', 'selectedInstanceId = null;\n            page = 0;')
    text=text.replace('if (font) Destroy(font);','foreach (var part in parts.Values) Destroy(part);\n            if (font) Destroy(font);')
    game=(trial.ROOT/GAME).read_text('utf8').replace('            bool blocked = hud.HasModal || Paused;', '''            if (hud.HasModal && Input.IsPressed(InputActionId.Pause))
            {
                hud.CloseModal();
                Input.ClearUnconsumed();
                return;
            }
            bool blocked = hud.HasModal || Paused;''')
    patch=''
    for path,code in [(trial.HUD,text),(GAME,game)]:
        original=(trial.ROOT/path).read_text('utf8')
        patch+=''.join(difflib.unified_diff(original.splitlines(True),code.splitlines(True),'a/'+path.as_posix(),'b/'+path.as_posix()))
        (PROJECT/path).write_text(code,encoding='utf8',newline='\n')
    (TMP/'M3-U4.patch').write_text(patch,encoding='utf8',newline='\n')
    (PROJECT/trial.HUD).write_text('#define TOWN_U4_PROBE\n'+text,encoding='utf8',newline='\n')

def stage():
    # Build in this candidate alone. The shared staging routine accepts only .agents/tmp.
    if not trial.UNITY.is_file() or not (trial.ROOT/trial.SCENE).is_file():
        raise RuntimeError('Missing Unity 2022.3.62f3 or scene')
    if TMP.resolve()!=HERE/'.work' or PROJECT not in (HERE/'.work/M',HERE/'.work/B') or PROJECT.resolve()!=PROJECT or (PROJECT/'Temp/UnityLockfile').exists():
        raise RuntimeError('Unsafe path or busy project')
    manifest=json.loads((trial.ASSEMBLY/'runtime-manifest.json').read_text('utf8'))
    if manifest['provenanceSha256']!=trial.sha(trial.ASSEMBLY/'provenance.json'):
        raise ValueError('Town provenance mismatch')
    maps={f['name']:f for f in manifest['files']}
    if len(maps)!=8 or set(maps)!={p.name for p in (trial.ROOT/trial.ART).glob('town_*.png')}:
        raise ValueError('Unexpected town textures')
    modules='animation audio imageconversion imgui jsonserialize physics physics2d screencapture ui'
    packages={'dependencies':{'com.unity.modules.'+k:'1.0.0' for k in modules.split()}}
    packages['dependencies'].update({'com.unity.ugui':'1.0.0','com.unity.2d.sprite':'1.0.0'})
    sources={}
    patterns=['ProjectSettings/*','Assets/Scripts/**/*.cs','Assets/Editor/BuildDuskTown.cs',
              'Assets/Editor/M3PlayModeSmoke.cs',trial.SCENE.as_posix(),'Assets/Data/CombatConfig.json',
              'Assets/Art/Characters/Swordsman/**/*.png','Assets/Art/Characters/Swordsman/Hero*',
              'Assets/Art/Training/TrainingDummy.png',trial.ART.as_posix()+'/*.png']
    for pattern in patterns:
        for src in trial.ROOT.glob(pattern):
            if not src.is_file() or src.suffix=='.meta': continue
            sources[src.relative_to(trial.ROOT)]=src
            if src.is_relative_to(trial.ROOT/'Assets'):
                while src!=trial.ROOT/'Assets':
                    meta=src.with_name(src.name+'.meta')
                    sources[meta.relative_to(trial.ROOT)]=meta
                    src=src.parent
    scene=(trial.ROOT/trial.SCENE).read_text('utf8')
    for name,row in maps.items():
        src=trial.ASSEMBLY/'exports'/name
        meta=trial.ROOT/trial.ART/(name+'.meta')
        guid=re.search(r'^guid: (.+)$',meta.read_text(),re.M)[1]
        with Image.open(src) as im:
            if guid not in scene or trial.sha(src)!=row['fileSha256'] or im.mode!='RGBA' or im.size!=(640,360) or trial.hashlib.sha256(im.tobytes()).hexdigest()!=row['rgbaSha256']:
                raise ValueError('Invalid map '+name)
            if name=='town_base.png' and im.getpixel((68,236))!=(111,114,86,255):
                raise ValueError('Wrong town revision')
        sources[trial.ART/name]=src
    fingerprints={}
    for path,src in sorted(sources.items()):
        dst=PROJECT/path
        if dst.resolve()!=dst: raise ValueError('Redirected destination '+str(path))
        dst.parent.mkdir(parents=True,exist_ok=True)
        digest=trial.sha(src)
        if not dst.exists() or trial.sha(dst)!=digest: shutil.copyfile(src,dst)
        fingerprints[path.as_posix()]=digest
    trial.write(PROJECT/'Packages/manifest.json',packages)
    install()
    probe=PROJECT/'Assets/VisibleTrial.cs'
    shutil.copyfile(HERE/'VisibleTrial.cs.in',probe)
    if trial.sha(probe)!=trial.sha(HERE/'VisibleTrial.cs.in') or 'VisibleTrial.Observe(' not in (PROJECT/trial.HUD).read_text('utf8'):
        raise RuntimeError('HUD observer not installed')
    trial.write(TMP/'fingerprint.json',dict(inputs=fingerprints,manifest=trial.sha(trial.ASSEMBLY/'runtime-manifest.json'),
        packages=packages,probe=trial.sha(probe),hud=trial.sha(PROJECT/trial.HUD),game=trial.sha(PROJECT/GAME),parts=trial.sha(TMP/'parts.json')))
    settings = PROJECT/'ProjectSettings/ProjectSettings.asset'
    s = settings.read_text('utf8')
    for k,v in [('companyName','TownHudTrial'),('productName','IsolatedDuskTown'),('runInBackground','1'),('displayResolutionDialog','0'),('m_ShowUnitySplashScreen','0')]:
        s = re.sub(r'(?m)^  '+k+': .*$', '  '+k+': '+v,s)
    settings.write_text(s,encoding='utf8',newline='\n')

def mono():
    # The first probe and the replacement probe share the same runtime init entry and scene.
    # Recompile our C# in a fresh copy of that Mono build, without starting the Unity editor.
    old=trial.ROOT/'.agents/tmp/town-hud-visible/Project'
    data=Path('Builds/DuskTown/DnfPixelM3_Data')
    prev=json.loads((old.parent/'fingerprint.json').read_text('utf8'))
    now=json.loads((TMP/'fingerprint.json').read_text('utf8'))
    if (old/'Temp/UnityLockfile').exists() or prev['manifest']!=now['manifest'] or prev['packages']!=now['packages']['dependencies']:
        raise RuntimeError('Incompatible cached player')
    assets=lambda f:{k:v for k,v in f['inputs'].items() if k.startswith('Assets/') and not k.endswith('.cs')}
    if assets(prev)!=assets(now): raise ValueError('Cached player assets differ')
    if json.loads((old.parent/'parts.json').read_text('utf8'))!=json.loads((TMP/'parts.json').read_text('utf8')):
        raise ValueError('HUD resources differ')
    for f in (PROJECT/'Assets/Resources/TownU4').glob('*.bytes'):
        if trial.sha(f)!=trial.sha(old/f.relative_to(PROJECT)): raise ValueError('Changed component: '+f.name)
    init=(old/data/'RuntimeInitializeOnLoads.json').read_text('utf8')
    if 'VisibleTrial' not in init or 'Install' not in init: raise ValueError('Old player lacks init method')
    if not (old/'Builds/DuskTown/MonoBleedingEdge').is_dir(): raise ValueError('Requires an isolated Mono player')
    rsp,=old.glob('Library/Bee/artifacts/*P.dag/Assembly-CSharp.rsp')
    code=rsp.read_text('utf8').splitlines()+rsp.with_suffix('.rsp2').read_text('utf8').splitlines()
    flags=[line for line in code if line.startswith(('-define:', '-langversion:', '/nowarn:', '/nostdlib', '-nostdlib', '/RuntimeMetadataVersion:', '/utf8output', '/preferreduilang:', '/optimize+', '/deterministic','/nologo'))]
    for line in code:
        if not line.startswith('-r:'): continue
        path=(old/line[3:].strip('"')).resolve(strict=True)
        if not path.is_relative_to(trial.UNITY.parent) and not path.is_relative_to(old/'Library'):
            raise RuntimeError('Unexpected player reference: '+str(path))
        flags.append('-r:"'+path.as_posix()+'"')
    sources=sorted(p.relative_to(PROJECT).as_posix() for p in (PROJECT/'Assets').rglob('*.cs') if not p.is_relative_to(PROJECT/'Assets/Editor'))
    if set(sources)!={v.strip('"') for v in code if v.startswith('"Assets/') and v.endswith('.cs"')}:
        raise RuntimeError('Player source set mismatch')
    args=PROJECT/'hud.rsp'
    args.write_text('\n'.join(['-target:library','-out:Assembly-CSharp.dll',*flags,*('"'+f+'"' for f in sources)])+'\n','utf8')
    tools=trial.UNITY.parent/'Data'
    subprocess.run([tools/'NetCoreRuntime/dotnet.exe',tools/'DotNetSdkRoslyn/csc.dll','-noconfig','@hud.rsp'],cwd=PROJECT,check=True)
    shutil.copytree(old/data.parent,PROJECT/data.parent,dirs_exist_ok=True)
    dll=PROJECT/data/'Managed/Assembly-CSharp.dll'
    if dll.resolve()!=dll or (old/data/'Managed/Assembly-CSharp.dll').samefile(dll): raise RuntimeError('Assembly not isolated')
    shutil.copyfile(PROJECT/'Assembly-CSharp.dll',dll)
    trial.write(TMP/'mono.json',dict(engine='Unity 2022.3.62f3',build='Cached isolated Mono player; runtime C# recompiled with Unity Roslyn',
        originalPlayer=trial.sha(EXE),assembly=trial.sha(dll),runtimeInit=trial.sha(old/data/'RuntimeInitializeOnLoads.json'),
        compiler=trial.sha(tools/'DotNetSdkRoslyn/csc.dll'),response=trial.sha(rsp),resources=trial.sha(old/data/'resources.assets'),scene=trial.sha(old/data/'level0')))

def offscreen(args,w,h,folder):
    # Parent just this standalone probe, away from the user's desktop. Never attach to another window.
    u=ct.WinDLL('user32',use_last_error=True)
    u.CreateWindowExW.restype=win.HWND
    u.CreateWindowExW.argtypes=[win.DWORD,win.LPCWSTR,win.LPCWSTR,win.DWORD,ct.c_int,ct.c_int,ct.c_int,ct.c_int,win.HWND,win.HMENU,win.HINSTANCE,win.LPVOID]
    u.DestroyWindow.argtypes=[win.HWND]
    u.PostMessageW.argtypes=[win.HWND,win.UINT,win.WPARAM,win.LPARAM]
    u.GetWindow.argtypes=[win.HWND,win.UINT]
    u.GetWindow.restype=win.HWND
    u.SetProcessDPIAware()
    host=u.CreateWindowExW(0x08000080,'STATIC','TownHudTrial',0x90000000,-22000,-22000,w,h,None,None,None,None)
    if not host: raise ct.WinError(ct.get_last_error())
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = 4 # SW_SHOWNOACTIVATE, for the child under the offscreen host
    try:
        with subprocess.Popen([*args,'-parentHWND',str(host)],cwd=PROJECT,startupinfo=info) as proc:
            message=win.MSG()
            end=time.monotonic() + 90
            handled=set()
            while proc.poll() is None:
                while u.PeekMessageW(ct.byref(message),None,0,0,1):
                    u.TranslateMessage(ct.byref(message))
                    u.DispatchMessageW(ct.byref(message))
                if time.monotonic()>end:
                    proc.kill()
                    raise RuntimeError('Timed out: '+str(args[-1]))
                child=u.GetWindow(host,5) # GW_CHILD, never sends input outside the probe window.
                if child:
                    for path in folder.glob('click-*.txt'):
                        if path in handled: continue
                        detail=path.read_text('utf8').split()
                        if len(detail)!=2: continue
                        x,y=map(int,detail)
                        xy=x|(y<<16)
                        for code,key in [(0x200,0),(0x201,1),(0x202,0)]:
                            if not u.PostMessageW(child,code,key,xy): raise ct.WinError(ct.get_last_error())
                            time.sleep(.025)
                        handled.add(path)
                time.sleep(0.01)
            if proc.returncode: raise RuntimeError('player error '+str(proc.returncode))
    finally:
        u.DestroyWindow(host)

def player(name,w,h):
    folder=TMP/('town-hud-visible-'+name)
    folder.mkdir(parents=True,exist_ok=False)
    args = [EXE,'-screen-fullscreen','0','-screen-width',str(w),'-screen-height',str(h),'-popupwindow',
            '-runInBackground','-force-d3d11','-noaudio','-logFile',folder/'unity.log','-save-path',folder/'save.json',
            '-input-settings-path',folder/'input.json','-trial-folder',folder]
    print('Running',folder,flush=True)
    offscreen(args,w,h,folder)
    im=Image.open(folder/'town.png')
    print('Captured',im.size,im.getextrema(),flush=True)
    assert im.size==(w,h) and im.getextrema()[0][1]>180
    assert (folder/'pass.txt').is_file(), (folder/'unity.log').read_text('utf8')

if __name__=='__main__':
    label=str(time.time_ns())
    if 'build' in sys.argv:
        stage()
        if 'mono' in sys.argv: mono()
        else: trial.editor('build-'+label, 'DnfPixel.EditorTools.BuildDuskTown.Windows', True)
    for size in sys.argv[1:]:
        if re.fullmatch(r'[1-9][0-9]*x[1-9][0-9]*',size):
            w,h=map(int,size.split('x'))
            player(label+'-'+size,w,h)
