"""J23 + J22 + J39/J40 + J42, offline only. All scratch writes stay under p4-j43."""
import difflib, os, re, runpy, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKS = HERE.parent
TMP = HERE.parents[3]/'tmp'
WORK = TMP/'p4-j43'
SRC = TMP/'p4-j23/Project'
PROJECT = WORK/'Project'
RT = Path('Assets/Campaign/Runtime')
PIN = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
base = runpy.run_path(str(PACKS/'J16/Checks/run.py'))
digest, manifest, fingerprint, require = (base[s] for s in ('digest','manifest','fingerprint','require'))
def text(f): return f.read_text(encoding='utf-8-sig')
def index(data): return {s[66:]:s[:64] for s in data.decode().splitlines()}
def sha(f): return digest(f.read_bytes())
def put(f,s): f.write_bytes(s.encode())
def replace(s,a,b):
    require(s.count(a)==1, a)
    return s.replace(a,b)
def edit(f,a,b): put(f,replace(text(f),a,b))
def run(cwd,*args,**opts):
    env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(WORK),TEMP=str(WORK),TMP=str(WORK),PYTHONUTF8='1')
    subprocess.run(args,cwd=cwd,env=env,check=True,**opts)
def patch(project,path):
    for extra in (['--check'],[],['--reverse','--check']):
        run(project,'git','apply','--no-index','--whitespace=error',*extra,path)
def source():
    data=(SRC.parent/'candidate.sha256').read_bytes()
    require(len(index(data))==1994 and digest(data)==PIN and data==fingerprint(SRC),'J23 drift')
    return data
def mirror(project):
    data=source()
    require(not project.exists() and project.resolve()==project and project.is_relative_to(WORK),'expected a fresh private mirror')
    require(fingerprint(SRC,project)==data==fingerprint(project),'bad mirror')
    (project.parent/'source.sha256').write_bytes(data)
    print('J23',PIN,flush=True)
def prepare():
    mirror(PROJECT)
    p=PACKS/'J22/J22.patch'
    require(sha(p)=='25aea88b8dfb726b38c8afca854a66013999e742e90b7bf9dcf28b111f930bd7','unexpected J22')
    put(WORK/'J22.patch',replace(text(p),'if (next == atlas ||','if (TestSeatLocked(next) || next == atlas ||'))
    patch(PROJECT,WORK/'J22.patch')
    atlas=PROJECT/RT/'Adventure/TownAtlas.cs'
    edit(atlas,'var hallKey = AtlasShortcut(InputKey.F3);','var hallKey = TestSeatLocked(AtlasPage.Lobby) ? InputKey.None : AtlasShortcut(InputKey.F3);')
    edit(atlas,'else if (UnityKeyboardAdapter.IsDown(AtlasShortcut(InputKey.F3)))','else if (!TestSeatLocked(AtlasPage.Lobby) && UnityKeyboardAdapter.IsDown(AtlasShortcut(InputKey.F3)))')
    patch(PROJECT,PACKS/'J39/integration/ResidentStreet.patch')
    idle=PROJECT/'Assets/Resources/P4/idle'
    idle.mkdir()
    template=text(idle.parent/'forge/staves.png.meta')
    for name in '01A 02B 03B 04A 05B 06B'.split(): shutil.copyfile(PACKS/('J39/atlas/'+name+'.png'),idle/(name+'.png'))
    for path in [idle,*idle.glob('*.png')]:
        guid=digest(('dnf_pixel:J43:'+path.relative_to(PROJECT).as_posix()).encode())[:32]
        meta=re.sub('guid: [0-9a-f]{32}', 'guid: '+guid,template,count=1) if path.is_file() else f'fileFormatVersion: 2\nguid: {guid}\nfolderAsset: yes\n'
        put(path.with_name(path.name+'.meta'),meta)
    runpy.run_path(str(PACKS/'J40/apply.py'))['apply'](PROJECT)
    # J42 replaces the second branch with AfterRoom(). Reset both jobs first, then set the landing facing.
    driver=PROJECT/RT/'Adventure/WorldDriver.cs'
    edit(driver,'if (room && !away) Nav.Reset();\n            if (room != away) { Motion.Reset(1); SummonMotion?.Reset(); }',
         'if (room != away) { Motion.Reset(1); SummonMotion?.Reset(); }\n            if (room && !away) { Nav.Reset(); Motion.Reset(1); }')
    wire()
def wire():
    runpy.run_path(str(PACKS/'J42/apply.py'))['apply'](PROJECT)
    travel=PROJECT/RT/'Adventure/QuayTravel.cs'
    edit(travel,'Motion.Reset(entered < 2 ? -1 : 1);','FaceLanding(entered < 2 ? -1 : 1);')
    edit(travel,'Motion.Reset(spawn ? 1 : -1);','FaceLanding(spawn ? 1 : -1);')
    edit(travel,'game.StopTracking(); Motion.Reset(1); BlockTravelInput();','game.StopTracking(); FaceLanding(1); BlockTravelInput();')
    edit(travel,'        void AfterRoom()', '''        void FaceLanding(int face)
        {
            Motion.Reset(face);
            SummonMotion?.Reset(face);
        }
        void AfterRoom()''')
    guides()
def guides():
    guide=PROJECT/RT/'Features/guide/GuideHud.cs'
    edit(guide,'50 级且交付第四章后，从南门进入。只能用基础招式，击败后记得记录通关并回镇。','50 级且交付深庭星图后，从南街阵到候钟埠，进北边的双钟院。首胜后确认交班。')
    edit(guide,'仅使用基础招式。起拍等窗口亮起后，普攻两次或普攻接追斩。','南门可标路。经南街阵到候钟埠，向北走到双钟院再确认挑战。')
def compile_campaign(project):
    case=project.parent
    deps=Path('D:/Unity/2022.3.62f3/Editor/Data')
    lines=[s for s in text(SRC.parent/'compile.rsp').splitlines() if s.startswith('-')]
    require([s for s in lines if s.startswith('-out:')]==['-out:DnfPixel.Campaign.dll'],'output path')
    sources=sorted((project/RT).rglob('*.cs'))
    args=['-utf8output',*lines,*(f'"{f.as_posix()}"' for f in sources)]
    (case/'compile.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    with (case/'compile.log').open('wb') as out:
        run(case,deps/'NetCoreRuntime/dotnet.exe',deps/'DotNetSdkRoslyn/csc.dll','-noconfig','@compile.rsp',stdout=out,stderr=subprocess.STDOUT)
    print('C# 9 compiled',len(sources),text(case/'compile.log'))
def lock():
    old=index(source()); data=fingerprint(PROJECT); new=index(data)
    require(old.keys()<=new.keys(),'lost input')
    delta={k:v for k,v in new.items() if old.get(k)!=v}
    require(len(delta)==61,'unexpected delta: '+str(len(delta)))
    chunks=[]
    for key in sorted(delta):
        if key not in old:
            out=HERE/'overlay'/key
            out.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(PROJECT/key,out)
        else:
            require(key.endswith('.cs'),key)
            chunks.extend(difflib.unified_diff(text(SRC/key).splitlines(True),text(PROJECT/key).splitlines(True),fromfile='a/'+key,tofile='b/'+key))
    put(HERE/'J43.patch',''.join(chunks))
    (HERE/'changes.sha256').write_bytes(manifest(delta))
    (WORK/'candidate.sha256').write_bytes(data)
    print('J43',len(new),digest(data),len(delta),'changes,',len(new)-len(old),'new')
def verify():
    original=index(source()); candidate=(WORK/'candidate.sha256').read_bytes()
    delta=index((HERE/'changes.sha256').read_bytes())
    require(candidate==fingerprint(PROJECT)==manifest({**original,**delta}),'delta')
    metas=[p for p in (PROJECT/'Assets').rglob('*.meta')]
    guids={re.search(rb'(?m)^guid: ([0-9a-f]{32})',p.read_bytes()).group(1) for p in metas}
    require(len(guids)==len(metas) and all(p.with_suffix('').exists() for p in metas),'guid collision')
    require(all(p.with_name(p.name+'.meta').exists() for p in (PROJECT/'Assets').rglob('*') if p.suffix!='.meta'),'missing meta')
    print('verified',len(original),len(index(candidate)),digest(candidate),len(guids),'unique GUIDs')
def replay():
    verify()
    empty=Path(tempfile.mkdtemp(prefix='patch-',dir=WORK))/'Project'
    mirror(empty)
    run(empty,sys.executable,'-B',HERE/'apply.py',empty)
    require(fingerprint(empty)==fingerprint(PROJECT),'replay mismatch')
    run(empty,'git','apply','--no-index','--reverse','--check',HERE/'J43.patch')
    run(empty,'git','apply','--no-index','--reverse',HERE/'J43.patch')
    actual=index(fingerprint(empty))
    for k,v in index(source()).items(): require(actual.get(k)==v,k)
    print('forward patch byte-identical; reverse restored all J23 originals',empty)
if __name__=='__main__':
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve()==WORK,'redirected J43')
    for op in sys.argv[1:]:
        if op=='compile': compile_campaign(PROJECT)
        else: {'prepare':prepare,'lock':lock,'verify':verify,'replay':replay}[op]()
