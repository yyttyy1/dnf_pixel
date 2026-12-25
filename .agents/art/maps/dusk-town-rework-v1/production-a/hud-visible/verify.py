"""Validate and publish just the pictures and HUD records of one isolated player run."""
import csv, json, hashlib, re, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
TMP=HERE/'.work'
SIZES=('640x360','1280x720')
SCENES='town gate53 gate52 gate36 gate34 routes-unselected storage workshop dojo board-new clue inn-before inn-open bridge-short bridge-confirm bridge-confirm-again bridge-done clock-locked long-key routes-bridge ordinary board-ordinary clock-confirm bridge-locked routes-clock hidden no-clue board-hidden keys'.split()
GATES={'gate53':616,'gate52':444,'gate36':444,'gate34':None}

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p): return p.read_text('utf-8-sig')
def require(ok,msg):
    if not ok: raise ValueError(msg)

def analyse(folder,size):
    w,h=map(int,size.split('x'))
    log=read(folder/'unity.log')
    checks=read(folder/'pass.txt').splitlines()
    require(not (folder/'failed.txt').exists() and all(s.startswith('PASS ') for s in checks) and len(checks)>=100, 'player checks missing')
    require({f.stem for f in folder.glob('*.png')}==set(SCENES), 'capture set mismatch')
    require(set(SCENES)=={c[13:] for c in checks if c.startswith('PASS repaint ')}, 'repaint mismatch')
    images={}
    for scene in SCENES:
        path=folder/(scene+'.png')
        with Image.open(path) as im:
            im.load()
            require(im.size==(w,h) and im.getextrema()[0][1]>180, f'{scene} empty or wrong size')
        images[path.name]=sha(path)
    rows=list(csv.DictReader(read(folder/'text.tsv').splitlines(),delimiter='\t'))
    require({r['shot'] for r in rows}==set(SCENES), 'missing observed frame')
    result=[line for line in log.splitlines() if line.startswith(('HUD_PASS ','HUD_FONT '))]
    require(any(f'HUD_PASS size={size} ' in s and f' font={len(rows)} ' in s for s in result), 'missing success marker')
    bounds=[]; bad=[]; missing=set(); gates={}; overlaps=set(); byscene={}
    for r in rows:
        shot=r['shot']; text=r['text']; x,y,rw,rh,tw,th=[int(r[k]) for k in ('x','y','w','h','usedW','usedH')]
        if x<0 or y<0 or x+rw>w or y+rh>h: bounds.append([shot,text])
        if tw>rw or th>rh: bad.append([shot,text])
        missing.update(r['missing'])
        if shot in GATES and text=='查看当前可进入的地区与路线': gates[shot]=y
        if tw and shot in ('workshop','long-key','town','board-hidden','storage','routes-bridge','bridge-confirm'):
            # Flag intersecting label rectangles for human inspection, even when ink does not intersect.
            for ax,ay,bx,by,t in byscene.setdefault(shot,[]):
                if max(ax,x)<min(bx,x+rw) and max(ay,y)<min(by,y+rh): overlaps.add((shot,t,text))
            byscene[shot].append((x,y,x+rw,y+rh,text))
    for key,dy in GATES.items():
        expected=None if dy is None else dy*w//1280
        require(gates.get(key)==expected, f'{key} prompt: {gates.get(key)}, expected {expected}')
    require(not any(r['shot'] in ('gate34','no-clue') and r['text'] in ('查看当前可进入的地区与路线','观察裂墙与盾沿高度') for r in rows), 'hidden prompt still shown')
    require(any(r['shot']=='long-key' and r['text']=='右Shift' and int(r['y'])<h*0.93 for r in rows), 'missing remapped keycap')
    require(not missing and not bounds and not bad, f'missing={missing}, bounds={bounds[:10]}, overflow={bad[:10]}')
    print(size,'scenes',len(images),'checks',len(checks),'labels',len(rows),'warnings for manual inspection:',sorted(overlaps))
    print('real log',result,'possible log issues',[line for line in log.splitlines() if re.search(r'(?i)error|exception|fail|warning',line)][:8])
    if size=='640x360':
        for scene in ['long-key','workshop','storage','routes-clock','bridge-confirm']:
            print(scene,[(r['x'],r['y'],r['w'],r['usedW'],r['text']) for r in rows if r['shot']==scene and (scene=='long-key' or 45<int(r['y'])<330)])
    return dict(log=result,checks=len(checks),rows=len(rows),missing=sorted(missing),bounds=bounds,overflow=bad,
        promptY={k:gates.get(k) for k in GATES},fontPixels=sorted({int(r['pt']) for r in rows}),
        uniqueNonSpaceCharacters=len({c for r in rows for c in r['text'] if not c.isspace()}),
        checksSha256=sha(folder/'pass.txt'),textSha256=sha(folder/'text.tsv'),images=images)

def validate(label,publish=False):
    require(re.fullmatch(r'[0-9]+',label) is not None,'invalid label')
    fp=json.loads(read(TMP/'fingerprint.json'))
    require(sha(HERE/'VisibleTrial.cs.in')==fp['probe'] and sha(TMP/'parts.json')==fp['parts'],'probe or components changed')
    report={'run':label,'inputCount':len(fp['inputs']),'components':len(json.loads(read(TMP/'parts.json'))),'mapManifest':fp['manifest'],'probe':fp['probe'],'hud':fp['hud'],'game':fp['game'],'source':sha(HERE/'Town.cs.src'),'patch':sha(TMP/'M3-U4.patch'),'resolutions':{}}
    if (TMP/'mono.json').exists():report['mono']=json.loads(read(TMP/'mono.json'))
    folders={size:TMP/('town-hud-visible-'+label+'-'+size) for size in SIZES}
    for size,folder in folders.items():report['resolutions'][size]=analyse(folder,size)
    if not publish: return
    out=HERE/'captures'
    require(out.resolve()==out,'redirected output')
    for size,folder in folders.items():
        dest=out/size
        dest.mkdir(parents=True,exist_ok=True)
        for f in [*report['resolutions'][size]['images'],'pass.txt','text.tsv']:
            shutil.copyfile(folder/f,dest/f)
            require(sha(folder/f)==sha(dest/f),'copy changed')
    for fn in ('parts.json','M3-U4.patch'):shutil.copyfile(TMP/fn,out/fn)
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
    print('Published:',out)

if __name__=='__main__': validate(sys.argv[1],'--publish' in sys.argv)
