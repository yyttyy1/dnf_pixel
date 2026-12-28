"""Use the same Studio.cs input timeline and isolated Win64 driver as BattleStudio."""
from pathlib import Path
import argparse, csv, inspect, json, shutil, sys, tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BASE_TOOLS = HERE.parent/'BattleStudio'
sys.path.insert(0, str(BASE_TOOLS))
import capture as source
import render as art
from capture import qa, check, digest, replace

BUILD = qa.TMP/'polish-build'
OUT = qa.TMP/'polish-studio'
BASE = qa.TMP/'p4-battlestudio/take-ka1ocnur'
PINS = {
    BASE_TOOLS/'Studio.cs': 'da159a1b408256cf960ff73891c5c7385b6748f1c09d15935706286e893a9660',
    BASE_TOOLS/'capture.py': 'e73bb656abc5c5154d2104ab1a2c5c58a408857565037ce0a3993c5ef27c9ad0',
    BASE_TOOLS/'render.py': '8c735b496bf1590fa9194f74300f00962cc8b621c452ffe8464e40580105af23',
    BASE/'evidence.sha256': 'c266513f0678e6b0ff013b676d921f0cb8fa9bffd925992efc37429f7e736b6f',
}
LINKS = (44,348)


def setup():
    for file,sha in PINS.items(): check(digest(file)==sha,file)
    prior = source.load_manifest(BASE/'evidence.sha256')
    for part in art.PARTS:
        key = part+'/frames.tsv'
        check(digest(BASE/key)==prior[key],key)
    check(source.fingerprint(source.snapshot(source.SEED))==source.SEED_HASH,'synthetic checkpoint')
    check(OUT.resolve()==OUT and shutil.disk_usage(qa.TMP).free>5*1024**3,OUT)
    OUT.mkdir(exist_ok=True)
    # Keep the original exercise chamber. Make it an error to draw even one
    # enemy or hero silhouette in a take, including an old renderer still held.
    code = replace(inspect.getsource(source.compiler),
        'if (battle.RoomActive) { DrawHero(battle,worn); return; }',
        'if (battle.RoomActive) { if (enemyViews.Count != 0) throw new InvalidOperationException(); DrawHero(battle,worn); return; }')
    capture = replace(inspect.getsource(source.capture),"'run-battle[0-9a-z-]+'", "'run-polish[0-9]+'")
    scope = dict(vars(source),BUILD=BUILD,OUT=OUT,__file__=__file__,PINS={**source.PINS, **PINS})
    exec(code+'\n'+capture,scope)
    # Keep both raw rows, and include them in the corresponding clip group.
    # Only phase sampling excludes the explicitly checked simulation gap.
    code = replace(inspect.getsource(art.validate), "groupby(r['segment'] for r in g)",
                   "groupby(r['segment'] for r in g if int(r['i']) not in LINKS)")
    rendering = dict(vars(art),BUILD=BUILD,OUT=OUT,LINKS=LINKS,__file__=__file__)
    exec(code,rendering)
    pick = art.pick
    art.pick = lambda g: pick([r for r in g if int(r['i']) not in LINKS])
    return scope['compiler'],scope['capture'],rendering['validate']


def rehearse(compiler,overlay):
    root = overlay.resolve(strict=True)
    check(root.name=='overlay' and root.is_relative_to(qa.TMP/'polish-join'),root)
    run = Path(tempfile.mkdtemp(prefix='compile-',dir=OUT))
    project = run/'Project'
    for base in [qa.TMP/'p4-battlebuild/run-battle01/Project',root]:
        for file in (base/'Assets/Campaign/Runtime').rglob('*.cs'):
            target = project/file.relative_to(base)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(file,target)
    compiler()(project,run,True)
    view = (run/'CombatSliceView.cs').read_text(encoding='utf8')
    check(view.index('if (enemyViews.Count != 0)') < view.index('silhouette.Begin(') < view.index('silhouette.Apply('),'studio order')
    check(Path(art.get_ffmpeg_exe()).is_file(),'ffmpeg')
    print('Offline compiler rehearsal only:',run,flush=True)


def table(root,part):
    with (root/part/'frames.tsv').open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f,delimiter='\t'))


def inspect_links(run,report):
    fields = 'i ms scale action segment step tick x y face hp mp target canChase'.split()
    report.update(old=BASE.name,matched_fields=fields,links={})
    for part in art.PARTS:
        now,old = table(run,part),table(BASE,part)
        check(len(now)==len(old)==390,part)
        changes = [(i,k,a[k],b[k]) for i,(a,b) in enumerate(zip(now,old)) for k in fields if a[k]!=b[k]]
        check(not changes, ('simulation or input drift',part,len(changes),changes[:3]))
        check([i for i,r in enumerate(now) if r['clip']=='cut' and not r['segment']]==list(LINKS), 'unexpected empty cut phase')
        links = report['links'][part] = []
        with (run/part/'frames.rgb').open('rb') as f:
            for i,face in zip(LINKS,['1','-1']):
                r=now[i]
                check(old[i]['clip']=='combatIdle' and old[i]['bend']=='False',old[i])
                wanted=dict(clip='cut',slot='15',bend='True',action='None',step='2',tick='27',segment='',face=face,lights='0')
                check(all(r[k]==v for k,v in wanted.items()),r)
                check([(a['clip'],a['slot'],a['segment'],a['face']) for a in [now[i-1],now[i+1]]]==[
                    ('cut','15','recovery',face),('cut','16','windup',face)],'broken clip handoff')
                x,y=round(float(r['x'])),round(float(r['y']))
                rect=x-125,y-137,x+125,y+6
                a,b=(art.frame(f,j).crop(rect) for j in [i-1,i])
                diff=art.ImageChops.difference(a,b)
                links.append(dict(row=r,previous=old[i],window=rect,difference_box=diff.getbbox(),max_rgb=max(v for _,v in diff.getextrema())))
    print('Same simulation, both directions, FX on/off; handoff crops:',
          [item['max_rgb'] for p in art.PARTS for item in report['links'][p]],flush=True)


def comparison(run,rows):
    # Raw 1:1, identical screen-space windows in older and current captures.
    # The second plate includes the sampled A 11–17 and S 9–12 action slots.
    output=run/'review'
    output.mkdir(exist_ok=True)
    for name,sets in [('cross-transitions',[(41,42,43,44,45,46),(345,346,347,348,349,350)]),
                      ('weapon-change',[(137,139,140,141,142,143),(184,186,187,188,190,192)])]:
        parts=art.PARTS if name=='cross-transitions' else ('no-flash',)
        instances=[(run,p) for p in parts] if len(parts)==2 else [(src,parts[0]) for src in (BASE,run)]
        sheet=art.Image.new('RGB',(6*246,4*182),art.INK)
        pen=art.ImageDraw.Draw(sheet)
        for j,(src,part) in enumerate(instances):
            title='旧版' if src==BASE else ('新版' if len(parts)==1 else ('关闭刀光' if j else '保留刀光'))
            if src==BASE:
                key=part+'/frames.rgb'
                check(digest(BASE/key)==source.load_manifest(BASE/'evidence.sha256')[key],key)
            with (src/part/'frames.rgb').open('rb') as file:
                for k,indices in enumerate(sets):
                    for c,i in enumerate(indices):
                        r=rows[i]
                        x,y=round(float(r['x'])),round(float(r['y']))
                        left,top=246*c,182*(2*k+j)
                        crop=art.frame(file,i).crop((x-110,y-142,x+132,y+12))
                        sheet.paste(crop,(left,top+24))
                        tint=art.GOLD if i in LINKS else (art.SEA if j else art.CREAM)
                        pen.text((left+5,top+2),f"{title}    #{i}    {r['clip']} {r['slot']}",fill=tint,font=art.font(14))
        sheet.save(output/(name+'.png'))


def render(run,validate,movies):
    check(not (run/'evidence.sha256').exists(),'sealed evidence')
    rows,groups,report=validate(run)
    inspect_links(run,report)
    for part in art.PARTS: art.board(run,groups,report,part)
    comparison(run,rows)
    if not movies: return
    art.movies(run,rows,report)
    (run/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    files=[*run.glob('*.*'),*(f for p in (*art.PARTS,'review') for f in (run/p).glob('*'))]
    with (run/'evidence.sha256').open('x',encoding='utf8') as f:
        for path in sorted(p for p in files if p.is_file()):
            f.write(f'{digest(path)}  {path.relative_to(run).as_posix()}\n')
    print(run,digest(run/'evidence.sha256'),flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    commands=cli.add_subparsers(required=True,dest='mode')
    commands.add_parser('prepare').add_argument('overlay',type=Path)
    take=commands.add_parser('capture')
    take.add_argument('case',type=Path)
    take.add_argument('raw_sha256')
    output=commands.add_parser('render')
    output.add_argument('take',type=Path)
    output.add_argument('--movies',action='store_true')
    opt=cli.parse_args()
    compiler,capture,validate=setup()
    if opt.mode=='prepare': rehearse(compiler,opt.overlay)
    elif opt.mode=='capture': capture(opt.case.absolute(),opt.raw_sha256)
    else: render(opt.take.absolute(),validate,opt.movies)
