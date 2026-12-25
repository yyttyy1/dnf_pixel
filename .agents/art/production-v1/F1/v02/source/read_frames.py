"""Select B1 clean art and abstain from substituting geometry for missing art."""
import csv,hashlib,json,sys
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]
V1=OUT.parent
sys.path.insert(0,str(V1/'source'))
import anchors as old
H=old.H
ROOT=old.ROOT
SIZE=(256,192)
KEYS=('Grip_Main','Grip_Off','Guard','Tip')
NAMES=('Head','Expression','UpperBody','LowerBody')

def read(p): return json.loads(p.read_text(encoding='utf-8'))
def write(p,data): (OUT/p).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def rel(p): return p.relative_to(ROOT).as_posix()
def parse(p):
    with p.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))

def entries(k):
    base=H/f'H{dict(X=7,A=8,S=9,D=10)[k]}'/'clean-b'
    if k=='D':
        src=base/'anchors.json'
        for r in read(src)['frames']:
            yield src,r['source_frame'],r['hold_ms'],r['pose_id'],[r['measured'][a] for a in KEYS],base/r['file'],base/r['masks']
    else:
        src=base/('frames.csv' if k=='S' else 'timing.csv')
        for r in parse(src):
            if k=='S':
                time=float(r['source_frame']); parts=[base/r['piece_dir']/'masks']; file=base/r['file']
                pts=[[int(r[a+'_'+axis]) for axis in ('x','y')] for a in KEYS]
            else:
                time=float(r['time_ms'] if k=='A' else r['source_frame']); file=base/r['full']; parts=[file.parent/'masks']
                pts=[json.loads(r[a]) for a in KEYS]
            yield src,time,float(r['hold_ms']),r['pose_id'],pts,file,parts[0]

def load(*,record_inputs=False):
    specs=old.config()
    dp=H/'H9/samples.json'
    sw={int(ms):obj['game']['Tip'] for ms,obj in read(dp)['ms'].items() if 256<=int(ms)<=420}
    specs['S']['sweep']=sw
    inputs={dp,H/'H8/v02/playback.csv',H/'H7/v02/B1/pixel/315.png',H/'H7/v02/B1/poses/anchors.json'}
    for name in ('Animation','Skill','SkillSegment','SkillEvent'): inputs.add(ROOT/'Config'/f'{name}.csv')
    for k,spec in specs.items():
        poses=spec['poses']=[]
        at=0
        for src,t,hold,pose,pts,file,masks in entries(k):
            assert at==t,(k,at,t)
            inputs.add(src)
            segment=next((r for r in spec['segments'] if t<r['end']),None)
            overlays=[masks/f'{n}.png' for n in NAMES]
            ok=file.is_file() and all(m.is_file() for m in overlays)
            if ok: inputs.update([file,*overlays])
            # All source coordinates here are pixel indices, not continuous edges.
            main,off,guard,tip=[[float(v)+.5 for v in p] for p in pts]
            poses.append(dict(pose_id=pose,ms=t,hold=hold,segment=segment['id'] if segment else 'end',
                segment_ms=t-segment['start'] if segment else 0,measured=dict(zip(KEYS,pts)),
                main=main,off=off,guard=guard,tip=tip,image=rel(file),masks=[rel(m) for m in overlays],available=ok))
            at+=hold
        assert at==spec['end'],(k,at,spec['end'])
    digests={rel(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(inputs)}
    if record_inputs: write("inputs.json",digests)
    elif digests!=read(OUT/"inputs.json"): raise ValueError("Input fingerprints changed; review upstream before rebuilding")
    return specs
