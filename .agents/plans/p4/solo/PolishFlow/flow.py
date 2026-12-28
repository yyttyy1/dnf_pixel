"""Record a continuous first-clear, entirely in a private, pinned Win64 D3D11 player."""
import argparse, csv, inspect, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from collections import Counter

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BattleFilm'))
import capture as base
from capture import check, digest, qa, replace, load_manifest, snapshot, fingerprint

OUT = qa.TMP/'polish-flow'
BUILD = qa.TMP/'polish-build'
LOOK = HERE.parent/'PolishLookQA/Look.cs'

def setup(look, preview=False, pipe=None):
    # Reuse the existing isolated QA compiler, event logger, framebuffer and player host.
    check(digest(Path(base.__file__))=='c27768789a83753ce6ca2bd5219399a69a299b7c14153f64c828e0e2e652ecdc','unexpected BattleFilm compiler')
    src = inspect.getsource(base.driver_tools)
    src = replace(src, '    host = dict(vars(graphics))', '''    window = replace(window,'time.monotonic()+240','time.monotonic()+900')
    host = dict(vars(graphics))''')
    src = replace(src, "    changes['CampaignSounds.cs']=", """    changes['M4Game.cs'].append(('TickReport(Time.unscaledDeltaTime);','TickReport(Time.deltaTime);'))
    changes['SettingsHud.cs']=[('Time.realtimeSinceStartupAsDouble','Time.timeAsDouble')]
    changes['ResidentStreet.cs']=[('Time.unscaledTimeAsDouble /','Time.timeAsDouble /'), ('Time.unscaledTimeAsDouble *','Time.timeAsDouble *')]
    changes['LandmarkHud.cs']=[('Time.unscaledTimeAsDouble * .75','Time.timeAsDouble * .75'), ('Time.unscaledTimeAsDouble * 1.2','Time.timeAsDouble * 1.2')]
    changes['CampaignSounds.cs']=""")
    start=src.index("    driver = replace(driver, 'if (game.Cleared)")
    end=src.index("''')",start)
    src=src[:start]+'''    driver = replace(driver, '                StepTest();', '                if (phase=="SAVE" || phase=="CHECK" || phase.StartsWith("EXIT") || phase=="EXPECT_QUIT") StepTest(); else FlowInput();')
    driver = replace(driver, 'phase!="FIGHT" && phase!="TRIAL"', 'phase!="FIGHT" && phase!="LOOKFIGHT" && phase!="TRIAL"')
    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')
    flow = (film_dir/'Flow.cs').read_text(encoding='utf8')
    if pipe_source:
        flow=replace(flow,'new FileStream(Path.Combine(FolderFilm,"frames.rgb"),FileMode.CreateNew,FileAccess.Write,FileShare.Read,1048576)','new Pipe()')
        flow+=chr(10)+pipe_source.read_text(encoding='utf8')
    if lookpath:
        flow = replace(flow, 'int beats;', 'int beats; bool inLook;')
        flow = replace(flow, 'switch (phase)', 'if (inLook && phase!="FINISH") { LookInput(); return; } switch (phase)')
        flow = replace(flow, 'Go("BAG"); Press(I); return;', 'inLook=true; Go("LOOK"); return;')
        flow = replace(flow, 'int DigitIndex => -1;', 'int DigitIndex => DnfPixel.Progression.DigitStyles.Current(game.P);')
        flow = replace(flow, 'int DigitChoice => -1;', 'int DigitChoice => digitPage ? digitChoice : -1;')
        shutil.copyfile(lookpath,run/'Look.cs')
        args.append('"Look.cs"')
    (run/'Flow.cs').write_text(flow,encoding='utf8')
    args.append('"Flow.cs"')'''+src[end:]
    if preview:
        src=replace(src, "    compiler = inspect.getsource(qa.compile_driver)", '''    compiler = inspect.getsource(qa.compile_driver)
    compiler = replace(compiler, "ref = TMP/'p4-solo-player/Summon/solo-iyz8v0g1/Project' if rehearsal else project", "ref = TMP/'polish-build/run-polish01/Project'")''')
    src=replace(src,'film_dir=HERE','film_dir=flow_dir,lookpath=look_path,pipe_source=pipe_path')
    env=dict(vars(base),flow_dir=HERE,look_path=LOOK if look else None,pipe_path=pipe)
    exec(src,env)
    return env['driver_tools']()

def record(case,raw,look,pipe=None,encoder=None,preview_runtime=None):
    check(case.parent==BUILD and case.resolve(strict=True)==case and re.fullmatch('run-polish[0-9]+',case.name),case)
    project = case/'Project'
    source = project/'Builds/Campaign'
    check(source.resolve(strict=True)==source and not (project/'Temp/UnityLockfile').exists(),source)
    validation = json.loads((case/'validated.json').read_bytes())
    check(digest(case/'raw.sha256')==raw==validation['raw.sha256'],'unapproved player manifest')
    inputs = digest(case/'inputs.sha256')
    check(inputs==validation['inputs.sha256'],'source manifest changed')
    pinned = load_manifest(case/'inputs.sha256')
    if preview_runtime:
        project,script_manifest = preview_runtime
        check(case.name=='run-polish01' and project.resolve(strict=True)==project and project.is_relative_to(qa.TMP),'unexpected preview source')
        candidate=load_manifest(script_manifest)
        def assets(table):
            return {k:v for k,v in table.items() if not k.startswith('Assets/Campaign/Runtime/')}
        check(assets(pinned)==assets(candidate),'preview contains different assets')
        pinned=candidate
    published = load_manifest(case/'raw.sha256')
    # qa.prepare_player checks the complete source hashes and the only three patched files.
    check(OUT.resolve()==OUT and shutil.disk_usage(qa.TMP).free>18*1024**3, OUT)
    OUT.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='take-',dir=OUT))
    print(run,flush=True)
    compile_driver, play=setup(look,preview=bool(preview_runtime),pipe=pipe)
    hashes=compile_driver(project,run,bool(preview_runtime))
    sources=json.loads((run/'sources.json').read_bytes())
    check(sources.keys()=={p.relative_to(project).as_posix() for p in (project/'Assets/Campaign/Runtime').rglob('*.cs')},'source list mismatch')
    check(all(pinned.get(k)==sha for k,sha in sources.items()),'unmatched source')
    if preview_runtime:
        check(sources.keys()=={k for k in pinned if k.startswith('Assets/Campaign/Runtime/') and k.endswith('.cs')},'incomplete frozen runtime')
        hashes.update(preview_runtime=project.relative_to(qa.TMP).as_posix(),preview_manifest=digest(script_manifest))
    exe=qa.prepare_player(source,run,hashes)
    check(hashes['raw']==raw and not (run/'User').exists(),'wrong copy')
    (run/'Local').mkdir()
    mutable=['Campaign_Data/'+s for s in ['app.info','globalgamemanagers','Managed/DnfPixel.Campaign.dll']]
    hashes.update(source=case.name,inputs=inputs,look=look,dll=hashes['campaign'],identity=hashes['qaIdentity'],
                  qa_dll=hashes['driver'],capture=digest(Path(__file__)),qa=digest(Path(qa.__file__)),
                  changed_scripts={p.name:digest(p) for p in sorted(run.glob('*.cs'))},
                  player_changes={k:[published[k],digest(run/'Player'/k)] for k in mutable})
    env=dict(P4_SOLO_TEST='flow',P4_FLOW_PREVIEW='full',P4_SOLO_NAME='初行剑士',P4_SOLO_DIR=str(run/'User/CampaignProfile'),LOCALAPPDATA=str(run/'Local'))
    if pipe:
        hashes.update(encoder=digest(encoder), pipe=digest(pipe))
        env['P4_FLOW_ENCODER']=str(encoder)
    (run/'inputs.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
    # Reduce I/O for new raw frames only. Existing player files are outside the compression scope.
    if not pipe:
        subprocess.run(['compact.exe','/c',run],creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    log=run/'game.log'
    play(exe,log,env)
    text=log.read_text(encoding='utf-8-sig',errors='replace')
    check(all(x in text for x in ['Direct3D 11',' START_RECORD 1280x720',' END_RECORD ',' PASS saved ','EXPECT_QUIT adapter=Z']),log)
    check(not re.search('Exception|SOLO FAIL|Assertion failed|Invalid monster atlas|图集不完整|备用绘制|defeat=',text),log)
    check(not (run/'Local/DnfPixel').exists() and (run/'User/CampaignProfile').is_dir(),'bad private profile')
    check(published==snapshot(source) and raw==digest(case/'raw.sha256') and inputs==digest(case/'inputs.sha256'),'build changed')
    check(hashes['copy']==fingerprint(snapshot(run/'Player')),'private player changed during capture')
    (run/'exit.json').write_text(json.dumps(dict(exit=0,source=case.name,raw=raw)),encoding='utf8')
    return run

def validate(run):
    check(run.parent==OUT and run.resolve(strict=True)==run and run.name.startswith('take-'),run)
    inputs=json.loads((run/'inputs.json').read_bytes())
    report=json.loads((run/'exit.json').read_bytes())
    check(report['exit']==0 and report['raw']==inputs['raw'],'missing exit')
    with (run/'frames.tsv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    start=int(rows[0]['frame'])
    count=len(rows)
    if 'pipe' in inputs:
        check((run/'frames.mkv').stat().st_size>0 and (run/'pixels.tsv').stat().st_size>0,'missing lossless capture')
    else:
        check((run/'frames.rgb').stat().st_size==count*1280*720*3,'truncated framebuffer')
    check(all(int(r['index'])==i and int(r['frame'])==start+i and r['theme']=='0' and r['paused']=='False' for i,r in enumerate(rows)),'noncontinuous frames')
    audio=[int(line.split('\t')[0]) for line in (run/'audio.tsv').read_text(encoding='utf-8-sig').splitlines()]
    check(audio==list(range(audio[0],audio[-1]+1)) and audio[0]<=start and audio[-1]>=start+count-1,'audio event gap')
    phases=Counter(r['phase'] for r in rows)
    print('Phases',phases,flush=True)
    check(all(p in phases for p in 'STREET GATE ROUTE TRAIL STONE FIGHT CLEAR TOWN'.split()),'route incomplete')
    fight=[r for r in rows if r['phase']=='FIGHT' and r['room']=='C1-01']
    check(len(fight)>220 and any(r['action']=='Chase' for r in fight),'missing skill')
    check(any(int(r['warning']) for r in fight) and any(int(r['labels']) for r in fight),'missing battle effects')
    check(float(fight[0]['hp'])>float(fight[-1]['hp'])>0 and max(int(r['combo']) for r in fight)>=3,'missing hit or combo')
    check(any(r['phase']=='CLEAR' and r['level']=='2' and r['gold']=='30' for r in rows),'missing first settlement')
    report.update(first=start,count=count,fps=60,seconds=count/60,phase_counts=dict(phases),
                  phases=[(i,r['phase']) for i,r in enumerate(rows) if not i or rows[i-1]['phase']!=r['phase']],
                  audio_first=audio[0],audio_last=audio[-1],hp_start=fight[0]['hp'],hp_end=fight[-1]['hp'],
                  combo=max(int(r['combo']) for r in fight),look=inputs['look'])
    if inputs['look']:
        text=(run/'game.log').read_text(encoding='utf-8-sig',errors='replace')
        gain,=re.findall(r'LOOK_GAIN id=([2-5]) style=(\S+) gold=10 ',text)
        check('LOOK_ACTIVE id=%s style=%s '%gain in text and 'LOOK_CLEAR id=%s style=%s '%gain in text,'award not equipped')
        second=[r for r in rows if r['phase']=='FIGHT' and r['room']=='C1-02']
        check(len(second)>150 and all(r['digit']==gain[0] for r in second) and sum(int(r['labels'])>0 for r in second)>24,'unverified second encounter')
        check(all(r['digit']=='0' for r in fight) and rows[-1]['digit']==gain[0] and rows[-1]['gold']=='40' and rows[-1]['level']=='4','final profile')
        report.update(award=gain[1], second_combo=max(int(r['combo']) for r in second),
                      won_at=next(i for i,r in enumerate(rows) if r['gold']=='10'),
                      equipped_at=next(i for i,r in enumerate(rows) if r['digit']==gain[0]),
                      second_at=int(second[0]['index']))
    (run/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    evidence=run/'evidence.sha256'
    files=sorted(p for p in run.iterdir() if p.is_file() and p!=evidence)
    with evidence.open('x',encoding='utf8') as f:
        for p in files: f.write(f'{digest(p)}  {p.name}\n')
    print('Verified',run,count,'frames',count/60,'s',digest(evidence),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case',type=Path)
    parser.add_argument('raw')
    parser.add_argument('--look',action='store_true')
    a=parser.parse_args()
    validate(record(a.case.absolute(),a.raw,a.look))
