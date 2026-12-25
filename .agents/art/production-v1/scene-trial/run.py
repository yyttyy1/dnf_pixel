"""Stage an isolated, hidden DuskTown Play Mode trial, with separate save and input files."""
from pathlib import Path
import csv, hashlib, json, shutil, subprocess, sys, time
from PIL import Image

OUT=Path(__file__).resolve().parent
PACK=OUT.parent
ROOT=PACK.parents[2]
TMP=ROOT/'.agents/tmp/scene-trial'
P=TMP/'Project'
UNITY=Path('D:/Unity/2022.3.62f3/Editor/Unity.exe')
RES=P/'Assets/Resources/SceneCheck'
source={}
frames=[]

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n','utf8')

def stage():
    assert UNITY.exists() and P.resolve()==ROOT/'.agents/tmp/scene-trial/Project'
    assert not (P/'Temp/UnityLockfile').exists()
    # Same minimal dependencies and built-ins as production-a/unity-trial (no plugins or copied caches).
    files=set()
    for pattern in ('ProjectSettings/*','Assets/Scripts/**/*.cs','Assets/Data/CombatConfig.json',
                    'Assets/Scenes/DuskTown.unity','Assets/Art/Characters/Swordsman/**/*.png',
                    'Assets/Art/Characters/Swordsman/Hero*','Assets/Art/Training/TrainingDummy.png',
                    'Assets/Art/World/DuskTown/*.png'):
        for p in ROOT.glob(pattern):
            if not p.is_file() or p.suffix=='.meta':continue
            files.add(p)
            if p.is_relative_to(ROOT/'Assets'):
                while p!=ROOT/'Assets':
                    files.add(p.with_name(p.name+'.meta')); p=p.parent
    for p in sorted(files):
        rel=p.relative_to(ROOT); dest=P/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        source[rel.as_posix()]=sha(p)
        if not dest.exists() or sha(dest)!=sha(p):shutil.copyfile(p,dest)
    modules='animation audio imageconversion imgui jsonserialize physics physics2d screencapture ui'
    deps={'com.unity.modules.'+x:'1.0.0' for x in modules.split()}
    deps.update({'com.unity.ugui':'1.0.0','com.unity.2d.sprite':'1.0.0'})
    write(P/'Packages/manifest.json',{'dependencies':deps})
    for p in OUT.glob('*.cs.in'):
        dest=P/'Assets'/('Editor' if 'Editor' in p.name else '')/p.stem
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,dest)
    RES.mkdir(parents=True,exist_ok=True)
    catalog()
    write(RES/'list.json',dict(frames=frames))
    write(TMP/'inputs.json',dict(source=source,clips=frames))

meta=(ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png.meta').read_text('utf8')
def record(rel):
    p=PACK/rel
    source[p.relative_to(ROOT).as_posix()]=sha(p)
    return p

def add(key,rel,pivot,start=0,im=None,**fields):
    p=record(rel)
    uid=f'f{len(frames):04}'
    dest=RES/(uid+'.png')
    if im is None: shutil.copyfile(p,dest)
    else: im.save(dest)
    w,h=Image.open(dest).size
    x,y=pivot
    guid=hashlib.sha256(('SceneCheck/'+uid).encode()).hexdigest()[:32]
    m=meta.replace('388da026274da254ea380f03905b4797',guid).replace('alignment: 7','alignment: 9')
    dest.with_suffix('.png.meta').write_text(m.replace('spritePivot: {x: 0.5, y: 0}',
        f'spritePivot: {{x: {x/w}, y: {(h-y)/h}}}'),'utf8')
    frames.append(dict(uid=uid,key=key,path=rel,w=w,h=h,ox=x,oy=y,start=start,**fields))

def catalog():
    for i,name in enumerate(('battle_mountain','battle_mountain_pair','battle_mountain_sentry','available','used')):
        add(name,('S1' if i<3 else 'S2')+'/preview/'+name+'.png',(597,336))
    add('watcher_shadow','E1/shadow.png',(64,116))
    add('thrower_shadow','E2/props/shadow.png',(64,116))
    add('boss_shadow','E3/shadow.png',(128,212))
    for k,rows in json.loads(record('E1/frames.json').read_text('utf8'))['clips'].items():
        if k in ('warning','active','recover','stagger','idle'):
            for r in rows:add('e1_'+k,'E1/'+r['file'],r['root'],r['start_ms'])
    for r in csv.DictReader(record('E2/timing.csv').open(encoding='utf-8-sig')):
        if r['clip'] not in ('attack','idle','move'):continue
        thumb=r['thumb']
        if thumb:add('thumb_'+r['pose_id'],'E2/'+thumb,(64,116))
        add('e2_'+r['clip'],'E2/'+r['source_frame'],(64,116),int(r['start_ms']),
            thumb='thumb_'+r['pose_id'] if thumb else '',rx=int(r['rock_x'] or 0),ry=int(r['rock_y'] or 0))
    for k in range(8): add('rock',f'E2/props/stone_{k:02}.png',(14,14),k)
    for r in csv.DictReader(record('E3/anchors.csv').open(encoding='utf-8-sig')):
        if r['segment'] in ('warning','active','recovery','stagger','loop'):
            add(r['clip']+'_'+r['segment'],'E3/'+r['file'],(128,212),int(r['segment_ms']))
    for k,c in json.loads(record('F3/manifest.json').read_text('utf8'))['clips'].items():
        rel='F3/'+c['image']; atlas=Image.open(record(rel)).convert('RGBA')
        for r in c['frames']:
            f=r['frame']; x,y,w,h=[f[t] for t in ('x','y','w','h')]
            cell=atlas.crop((x,y,x+w,y+h))
            add(k,rel,c['origin'],r['start'] or 0,cell,ax=x,ay=y)

if __name__=='__main__':
    stage()
    warm='--warm' in sys.argv
    run=TMP/(('warm-' if warm else 'run-')+str(time.time_ns()))
    run.mkdir()
    startup=subprocess.STARTUPINFO();startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow=subprocess.SW_HIDE
    cmd=[UNITY,'-batchmode','-projectPath',P,'-logFile',run/'unity.log','-save-path',run/'save.json',
         '-input-settings-path',run/'input.json','-trial-folder',run]
    cmd+=['-quit'] if warm else ['-executeMethod','SceneCheckEditor.Run']
    print(len(frames),'frames',run,flush=True)
    subprocess.run(list(map(str,cmd)),cwd=P,startupinfo=startup,check=True,timeout=360)
    if not warm:
        assert 'SCENE_CHECK_PASS' in (run/'unity.log').read_text('utf8',errors='replace')
        (TMP/'latest.txt').write_text(run.name,'utf8')
