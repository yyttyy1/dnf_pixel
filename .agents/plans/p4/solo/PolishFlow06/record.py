"""Capture two victories and one random unlock in an isolated Win64 player."""
import argparse
import csv
import hashlib
import inspect
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SOLO = HERE.parent
sys.path[:0] = [str(SOLO/'PolishFlow'), str(SOLO/'PolishMovie')]
import flow
import movie
from flow import check, digest, qa, replace, load_manifest

WORK = qa.TMP/'polish-flow06'
WORK.mkdir(exist_ok=True)
flow.HERE = HERE
flow.LOOK = HERE/'Look.cs'
movie.OUT = flow.OUT = WORK
OFFICIAL = flow.BUILD/'run-polish06'
PREVIEW = flow.BUILD/'run-polish04'
PIPE = SOLO/'PolishFlow04/Pipe.cs'
HOST = '0ab2d1ab4c98803b2f5e5754b018d59aa7f6a7e7e4e5cd8794741447e6113db4'


def checked_player(case, raw):
    check(case.resolve(strict=True)==case and not (case/'Project/Temp/UnityLockfile').exists(),case)
    valid=movie.read(case/'validated.json')
    for filename in ('inputs.sha256','polish.sha256','raw.sha256'):
        check(digest(case/filename)==valid[filename],filename)
    check(digest(SOLO/('PolishJoin'+case.name[-2:])/'SHA256SUMS')==valid['polish.sha256'],'freeze does not match player')
    check(valid['raw.sha256']==raw,'raw digest')


def setup(provisional=False):
    # The private QA compiler uses the latest validated Win64 references for a dry run.
    # The release path always uses the response file from its own Unity build.
    setup_src=replace(inspect.getsource(flow.setup),"TMP/'polish-build/run-polish01/Project'", "TMP/'polish-build/run-polish04/Project'")
    setup_src=replace(setup_src,"    changes['ResidentStreet.cs']=", "    changes['TownPortal.cs']=[('Time.unscaledTimeAsDouble','Time.timeAsDouble')]\n    changes['ResidentStreet.cs']=")
    if not provisional:
        setup_src=replace(setup_src,"    changes['ResidentStreet.cs']=", "    changes['GateAtlas.cs']=[('Time.unscaledTime*3','Time.time*3')]\n    changes['ResidentStreet.cs']=")
    exec(setup_src,vars(flow))


def cached_preview(run, hashes, cache):
    # Reuse only the read-only texture blob from this group's already verified private rehearsal.
    cache=cache.absolute()
    legacy=cache==qa.TMP/'polish-flow04/take-27__42l8'
    check(cache.resolve(strict=True)==cache and (legacy or cache.parent==WORK and cache.name.startswith('preview-')),cache)
    initial=movie.read(cache/'inputs.json')
    if legacy:
        resource='Campaign_Data/resources.assets.resS'
        prior=flow.BUILD/'run-polish01/raw.sha256'
        check(digest(prior)==initial['raw'] and load_manifest(prior)[resource]==load_manifest(PREVIEW/'raw.sha256')[resource],cache)
        check(digest(cache/'inputs.json')==load_manifest(cache/'evidence.sha256')['inputs.json'],cache)
        parent=PREVIEW/'Project/Builds/Campaign'
    else:
        check(initial['source']==PREVIEW.name and initial['raw']==HOST and initial['copy'],cache)
        parent=cache/'Player'
    player=run/'Player'
    player.mkdir()
    for src in parent.rglob('*'):
        check(src.resolve()==src,src)
        dst=player/src.relative_to(parent)
        if src.is_dir(): dst.mkdir(exist_ok=True,parents=True)
        elif src.name=='DnfPixel.Campaign.dll': shutil.copyfile(run/src.name,dst)
        elif src.name=='resources.assets.resS': os.link(cache/'Player'/src.relative_to(parent),dst)
        else: shutil.copyfile(src,dst)
    data=player/'Campaign_Data'
    old=(data/'app.info').read_bytes().splitlines()[1]
    new=('QA'+hashlib.sha256(run.name.encode()).hexdigest()).encode()[:len(old)]
    for p in (data/'app.info',data/'globalgamemanagers'):
        p.write_bytes(replace(p.read_bytes(),old,new))
    hashes.update(raw=HOST,cache=cache.name,qaIdentity=new.decode())
    return player/'Campaign.exe'


def preview(source, compile_only, provisional_gate, cache):
    source=source.absolute()
    check(source.resolve(strict=True)==source and source.parent==qa.TMP/'polish-join06' and
          re.fullmatch(r'(preview|freeze)-[a-z0-9_-]+', source.name),source)
    checked_player(PREVIEW, HOST)
    run=Path(tempfile.mkdtemp(prefix='preview-',dir=WORK))
    print('QA preview',run,flush=True)
    project=source/'Project'
    scripts=load_manifest(source/'runtime.sha256')
    if provisional_gate:
        check(not (project/'Assets/Campaign/Runtime/Adventure/TownPortal.cs').exists(),'portal already integrated')
        pilot=run/'Project'
        shutil.copytree(project,pilot)
        project=pilot
        overlay=SOLO/'PolishPortalArt06/overlay'
        for item in ('TownPortal.cs','TownPortal.cs.meta','TownCanvas.cs'):
            name='Assets/Campaign/Runtime/Adventure/'+item
            scripts[name]=digest(overlay/name)
            shutil.copyfile(overlay/name,project/name)
    build,play=flow.setup(True,preview=True)
    hashes=build(project,run,True)
    check({k:v for k,v in scripts.items() if k.endswith('.cs')}==movie.read(run/'sources.json'), 'preview source drift')
    if compile_only:
        return
    exe=cached_preview(run,hashes,cache) if cache else qa.prepare_player(PREVIEW/'Project/Builds/Campaign',run,hashes)
    check(hashes['raw']==HOST and not (run/'User').exists(),'wrong test host')
    hashes.update(source='run-polish04', preview=source.name, provisional_gate=provisional_gate, runtime=digest(source/'runtime.sha256'))
    (run/'inputs.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
    (run/'Local').mkdir()
    play(exe,run/'game.log',dict(P4_SOLO_TEST='flow', P4_FLOW_PREVIEW='sparse', P4_SOLO_NAME='初行剑士',
         P4_SOLO_DIR=str(run/'User/CampaignProfile'), LOCALAPPDATA=str(run/'Local')))
    log=(run/'game.log').read_text(encoding='utf-8-sig',errors='replace')
    check(' PASS saved ' in log and ' END_RECORD ' in log and 'Exception' not in log,run/'game.log')
    check(not (run/'Local/DnfPixel').exists() and (run/'User/CampaignProfile').is_dir(),'bad private profile')
    review(run)
    print('Preview images',sorted(i.name for i in run.glob('*.png')),flush=True)


def review(run):
    log=(run/'game.log').read_text(encoding='utf-8-sig',errors='replace')
    check(re.findall('GATE_OPEN next=([A-Z]+)',log)==['ROUTE','LOOKTURNIN','LOOKROOM'],'gate interaction missing')
    with (run/'frames.tsv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    changes=[]
    for i,row in enumerate(rows):
        if i==0 or row['gold']!=rows[i-1]['gold']:
            changes.append((i,int(row['gold'])*100,row['phase']))
    check([k for _,k,_ in changes]==[0,6000,4000,10000],changes)
    gates=[i for i,row in enumerate(rows) if i>0 and row['phase']=='ROUTE' and rows[i-1]['phase']!='ROUTE']
    check(len(gates)==3,gates)
    for i in gates:
        check(rows[i]['site']=='gate' and rows[i]['keys']=='DownArrow' and float(rows[i]['street_y'])>=746,rows[i])
    print('Gold',changes,'Portal activations',gates,flush=True)
    return rows,changes,gates


def validate(run):
    # Keep the first-flow assertions against the updated, real ledger balances.
    src=inspect.getsource(flow.validate)
    for old,new in [("r['gold']=='30'","r['gold']=='60'"),('style=(\\S+) gold=10 ', 'style=(\\S+) gold=40 '),
                    ("rows[-1]['gold']=='40'","rows[-1]['gold']=='100'"),("r['gold']=='10'","r['gold']=='40'")]:
        src=replace(src,old,new)
    scope=dict(vars(flow))
    exec(src,scope)
    review(run)
    scope['validate'](run)


def encode(run,raw):
    check(run.resolve(strict=True)==run and run.parent==WORK and run.name.startswith('take-'), run)
    checked_player(OFFICIAL,raw)
    info=movie.read(run/'inputs.json')
    check(info['source']==OFFICIAL.name and info['raw']==raw and 'preview_runtime' not in info,info['source'])
    report=movie.read(run/'report.json')
    check(report['look'] and report['award'] and 0<report['won_at']<report['equipped_at']<report['second_at']<report['count'],'loot sequence')
    rows,changes,gates=review(run)
    dest=Path(tempfile.mkdtemp(prefix='encode-',dir=WORK))
    print('Encoding to',dest,flush=True)
    takes=[movie.approve(run,0,0,None)]
    pcm=movie.audio(dest,takes)
    check({'Town','Field'}<=set(takes[0]['tracks']), 'missing soundtrack')
    cleared=[e['index'] for e in takes[0]['events'] if 'RoomClear' in e['voice']]
    check(cleared==[i for i,_,phase in changes if phase=='CLEAR'] and len(cleared)==2,'victory sound mismatch')
    target=movie.encode(dest,takes,pcm)
    result=movie.verify(target,takes)
    labels={gates[0]-64:'gate',gates[0]+65:'routes',cleared[0]+80:'clear',cleared[1]+80:'second-clear',
            report['won_at']+48:'won',report['equipped_at']+48:'equipped'}
    labels[next(i+55 for i,row in enumerate(rows) if row['phase']=='LOOKSHOP')]='shop'
    labels[max(range(len(rows)),key=lambda i:int(rows[i]['combo']))]='combo'
    for i,image in movie.references(takes,labels):
        image.save(dest/f'{labels[i]}.png')
    result.update(award=report['award'],gold=changes,portals=gates,markers=labels,recorder=digest(Path(__file__)))
    (dest/'report.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
    with (dest/'evidence.sha256').open('x',encoding='utf8') as f:
        for p in sorted(dest.iterdir()):
            if p.name!='evidence.sha256': f.write(f'{digest(p)}  {p.name}\n')
    print('Decoded',target,result['movie'],result['frames'],result['duration'],result['peak_db'],len(result['rgb_mae']),flush=True)
    print('Chapters',[(name,round(i/60,2)) for i,name in labels.items()],flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest='action',required=True)
    prev=modes.add_parser('preview')
    prev.add_argument('source',type=Path)
    prev.add_argument('--compile-only',action='store_true')
    prev.add_argument('--provisional-gate',action='store_true')
    prev.add_argument('--cache',type=Path)
    modes.add_parser('record').add_argument('raw')
    enc=modes.add_parser('encode')
    enc.add_argument('take',type=Path)
    enc.add_argument('raw')
    args=parser.parse_args()
    setup(args.action=='preview' and args.provisional_gate)
    if args.action=='preview':
        preview(args.source,args.compile_only,args.provisional_gate,args.cache)
    elif args.action=='record':
        checked_player(OFFICIAL,args.raw)
        take=flow.record(OFFICIAL,args.raw,True,pipe=PIPE,encoder=Path(movie.get_ffmpeg_exe()).resolve(strict=True))
        validate(take)
        encode(take,args.raw)
    else:
        take=args.take.absolute()
        if not (take/'report.json').exists(): validate(take)
        encode(take,args.raw)


if __name__=='__main__':
    main()
