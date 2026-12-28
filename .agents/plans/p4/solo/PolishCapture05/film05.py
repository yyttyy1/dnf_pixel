"""Win64 battle capture: fifth-edition warnings, COMBO artwork and cloth HUDs."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import argparse, csv, hashlib, inspect, json, os, shutil, subprocess, sys, tempfile

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'PolishFilm04'))
import film04
from film04 import film
from film import check, digest, old, original, qa, replace, Image
film.PINS[Path(film04.__file__)]='c24753eb101627274ce2c4afcfc0d916b2ff94edfcB7b7be189e632e4a4d3f8e'.lower()
film.__file__=__file__
OUT=film.OUT=qa.TMP/'polish-film05'
CASE=film.BUILD/'run-polish05'
ORDINARY=(231,278,324)
REPEAT=(771,818,864)
ECHO=(948,1026,1104)
PICKS=sorted({52,102,110,142,177,325,630,635,700,782,865,1002,1010,1019,1020,1072,1105,1116,
              1131,1160,1188,1189,1338,1484,1695,*ORDINARY,*REPEAT,*ECHO})


def setup(run, sparse):
    # Log actual warning progress, target and phase without changing the fight.
    probe=run/'probe'
    probe.mkdir()
    source=(film.TOOLS/'Film.cs').read_text(encoding='utf-8-sig')
    source=replace(source,'using (var meta=new StreamWriter(Path.Combine(FolderFilm,"frames.tsv")))',
            '''using (var cues=new StreamWriter(Path.Combine(FolderFilm,"cues.tsv")))
                using (var meta=new StreamWriter(Path.Combine(FolderFilm,"frames.tsv")))''')
    source=replace(source,'var b=game.Battle;',r'''var b=game.Battle;
                        var keeper=b.CourtKeeper;
                        cues.WriteLine(FormattableString.Invariant($"{Time.frameCount-start}\t{keeper?.CurrentAttack?.id}\t{keeper?.IsWarning}\t{keeper?.WarningProgress:R}\t{keeper?.TargetX:R}\t{keeper?.TargetY:R}\t{b.CourtEchoPending}\t{b.CourtEchoMs:R}\t{b.CourtEchoX:R}\t{b.CourtEchoY:R}\t{b.CourtWall?.Active}"));''')
    if sparse:
        select=' || '.join('Time.frameCount-start=='+str(n) for n in PICKS)
        source=replace(source,'frame.ReadPixels(', 'if ('+select+') { frame.ReadPixels(')
        source=replace(source,'file.Write(rgb,0,rgb.Length);','file.Write(rgb,0,rgb.Length); }')
    (probe/'Film.cs').write_text(source,encoding='utf8')
    compile_driver,play=film.driver_tools()
    compile_driver.__globals__['film_dir']=probe
    return compile_driver, play


def preview(folder):
    check(folder.parent==qa.TMP/'polish-join05' and folder.name.startswith(('preview-','freeze-')) and
          folder.resolve(strict=True)==folder,folder)
    pins=original.load_manifest(folder/'runtime.sha256')
    OUT.mkdir(exist_ok=True)
    run=Path(tempfile.mkdtemp(prefix='preview-',dir=OUT))
    print('Isolated sparse rehearsal',run,flush=True)
    compile_driver,play=setup(run,True)
    compile_driver(folder/'Project',run,True)
    sources=json.loads((run/'sources.json').read_bytes())
    check(all(pins.get(k)==v for k,v in sources.items()) and any(k.endswith('ComboArt.cs') for k in sources),folder)
    # Reuse the texture bank of a private player copy only. Its code and identity are replaced separately.
    donor=qa.TMP/'polish-flow/take-iaxeet3g'
    pinned=json.loads((donor/'inputs.json').read_bytes())
    check(donor.resolve(strict=True)==donor and pinned['raw']=='6d0429339bcb8b3e51347d6621a5b6ed3de2ac6a7297891e4674c81cfaea4007',donor)
    player=run/'Player'
    player.mkdir()
    for p in (donor/'Player').rglob('*'):
        check(p.resolve()==p,p)
        q=player/p.relative_to(donor/'Player')
        if p.is_dir(): q.mkdir(parents=True,exist_ok=True)
        elif p.name=='DnfPixel.Campaign.dll': shutil.copyfile(run/p.name,q)
        elif p.name=='resources.assets.resS': os.link(p,q)
        else: shutil.copyfile(p,q)
    data=player/'Campaign_Data'
    identity=pinned['identity'].encode()
    tag=('QA'+hashlib.sha256(run.name.encode()).hexdigest()).encode()[:len(identity)]
    for p in (data/'app.info',data/'globalgamemanagers'):
        p.write_bytes(replace(p.read_bytes(),identity,tag))
    qa.seed(run,original.SEED)
    (run/'Local').mkdir()
    play(player/'Campaign.exe',run/'game.log',dict(P4_SOLO_TEST='chapter4',P4_SOLO_NAME='独行实测',
         P4_SOLO_DIR=str(run/'User/CampaignProfile'),LOCALAPPDATA=str(run/'Local')))
    log=(run/'game.log').read_text(encoding='utf8',errors='replace')
    check(' PASS saved ' in log and 'Exception' not in log and 'SOLO FAIL' not in log and 'count=1696' in log,run)
    check((run/'frames.rgb').stat().st_size==len(PICKS)*old.BYTES,'sparse output length')
    with (run/'frames.rgb').open('rb') as src:
        for i,n in enumerate(PICKS): old.frame(src,i).save(run/f'frame-{n}.png')
    print('Sparse QA only',run,len(PICKS),flush=True)


def full_prepare():
    record=film.prepare()
    def tools():
        def compile_driver(project,run,rehearsal):
            check(run.parent==OUT and run.name.startswith('take-') and project==CASE/'Project',run)
            compiler,play=setup(run,False)
            context['play']=play
            return compiler(project,run,rehearsal)
        def capture(exe,log,env):
            # Only future writes to this newly allocated directory are compressed.
            check(log.parent.parent==OUT and log.parent.name.startswith('take-'),log)
            proc=subprocess.run(['compact.exe','/c','/q',str(log.parent)],capture_output=True,
                                creationflags=subprocess.CREATE_NO_WINDOW)
            print('Private capture directory NTFS compression:',proc.returncode,flush=True)
            return context['play'](exe,log,env)
        context={}
        return compile_driver,capture
    record.__globals__['driver_tools']=tools
    return record


def compare(run,rows,report):
    film04.compare(run,rows,report)
    check(report['source']==CASE.name and len(rows)==1696,report['source'])
    cues=[s.split('\t') for s in (run/'cues.tsv').read_text(encoding='utf-8-sig').splitlines()]
    check(len(cues)==len(rows) and all(int(r[0])==i and len(r)==11 for i,r in enumerate(cues)),'cue continuity')
    for phase in (ORDINARY,REPEAT):
        c=[cues[i] for i in phase]
        check(all(r[1:3]==['court_drain','True'] for r in c) and len({tuple(r[4:6]) for r in c})==1,c)
        check(float(c[0][3])<.1 and .4<float(c[1][3])<.6 and .9<float(c[2][3])<=1,c)
    echo=[cues[i] for i in ECHO]
    check(all(r[6]=='True' for r in echo) and len({tuple(r[8:10]) for r in echo})==1 and
          float(echo[0][7])>float(echo[1][7])>float(echo[2][7])>=0,echo)
    check(cues[1019][10]=='False' and cues[1020][10]=='True' and cues[1105][6]=='False','gate timing')
    check([int(rows[i]['combo']) for i in (102,177,630,1010)]==[2,4,12,4],'combo cadence')
    check(all(float(rows[i+1]['hp'])<float(rows[i]['hp']) for i in (324,864,1104)),'hit timing')
    report['signals']={'drain':ORDINARY,'repeat':REPEAT,'echo':ECHO,'gate':1020,'high_combo':630,'dual_warning':1010}
    with (run/'frames.rgb').open('rb') as f:
        for i in PICKS:
            p=run/f'frame-{i}.png'
            if not p.exists(): old.frame(f,i).save(p)
    print('Verified cue cadence and health',report['signals'],flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task',choices=['prepare','preview','capture','evidence','movie'])
    parser.add_argument('arg',nargs='?')
    args=parser.parse_args()
    record=full_prepare()
    film.compare=compare
    if args.task=='preview': preview(Path(args.arg).absolute())
    if args.task=='capture': record(CASE,args.arg)
    if args.task in ('evidence','movie'): getattr(film,args.task)(Path(args.arg).absolute())
