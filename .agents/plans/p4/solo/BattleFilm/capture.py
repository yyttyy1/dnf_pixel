"""Record a new, isolated Win64 QA player from a manifest-pinned, completed battle build."""
from pathlib import Path
import argparse, inspect, json, re, shutil, sys, tempfile

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent/'WinSword/QA'))
import replay as qa
import graphics
from replay import check, digest, snapshot, fingerprint, replace

OUT = qa.TMP/'p4-battlefilm'
BUILD = qa.TMP/'p4-battlebuild'
SEED = qa.OUT/'journey-69ivvbe8/profile-readc4'
SEED_HASH = 'fc66258dd222361c59aaa798aa039321eaf3789b4d5ae2163afbc4b145aefcc8'


def load_manifest(path):
    pairs = [line.split('  ', 1) for line in path.read_text(encoding='utf-8-sig').splitlines()]
    rows = {key:sha for sha,key in pairs}
    check(len(rows)==len(pairs) and all(re.fullmatch('[a-f0-9]{64}',v) for v in rows.values()), path)
    return rows


def driver_tools():
    # Reuse the pinned solo QA compiler and hidden D3D11 child window, without changing
    # either shared tool. Suppress its optional ten-page side quest and record draw calls.
    check(digest(Path(qa.__file__))=='be0cd156df10d23e1364e1825ba7e52427a79f657f18b7475910d7a2698c2190', 'QA compiler changed')
    check(digest(Path(graphics.__file__))=='630c6764041c6e5a8d29dfc01bb6982892542a584cedfb717e3bed38558028e8', 'QA graphics changed')
    compiler = inspect.getsource(qa.compile_driver)
    compiler = replace(compiler, "    if full:\n        from pages import patch_pages", "    full=False\n    if full:\n        from pages import patch_pages")
    compiler = replace(compiler, '    hashes = {}', '''    changes['M4Game.cs'].append(('world.Frame(Time.unscaledDeltaTime * 1000f,false);','world.Frame(Time.deltaTime * 1000f,false);'))
    changes['CampaignSounds.cs']=[('if (reset)', 'RecordSound(scene, levels, paused, focused);\\n                if (reset)')]
    changes['LayeredHeroSprites.cs']=[('group.sortingLayerID = fallback.sortingLayerID;', 'M4Game.RecordPose(clip,slot);\\n            group.sortingLayerID = fallback.sortingLayerID;')]
    hashes = {}''')
    compiler = replace(compiler, '            file = run/file.name', '''            if file.name=='CampaignSounds.cs':
                text=text[:text.rindex('}')].rstrip()[:-1]+mixer+'\\n    }\\n}\\n'
            file = run/file.name''')
    compiler = replace(compiler, "    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')", '''    driver = replace(driver, 'Application.targetFrameRate=60; if (regional) Time.captureFramerate=30;', 'QualitySettings.vSyncCount=0; Application.targetFrameRate=-1; Time.captureFramerate=60; StartCoroutine(Film());')
    driver = replace(driver, 'if (game.Cleared) { ++wins;', 'if (game.Cleared && wins==3 && ++endFrames<=20) return; if (game.Cleared) { ++wins;')
    driver = replace(driver, 'FightTest(); return;', 'if (!CheckFilmControls()) FightTest(); return;')
    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')
    shutil.copyfile(film_dir/'Film.cs',run/'Film.cs')
    args.append('"Film.cs"')''')
    mixer = '''
        readonly CampaignMixer offline=new CampaignMixer();
        void RecordSound(Score scene,AudioPrefs levels,bool paused,bool focused)
        {
            offline.Update(Time.frameCount/60.0,scene,levels,paused,focused,true);
            foreach (var it in pending) {
                if (it.id=="Reset") offline.Clear();
                else if (it.id=="StopPreview") offline.Stop("UiPreview");
                else if (it.id=="StopPulse") offline.Stop("TrialPulseWarning");
                else if (offline.SfxGain>0) offline.Emit(it.id,it.ms);
            }
            M4Game.LogTrack(offline);
        }
'''
    scope = dict(vars(qa),mixer=mixer,film_dir=HERE)
    exec(compiler,scope)
    window = replace(inspect.getsource(graphics.graphics),'                        visible = bool(ui.IsWindowVisible(child))', '''                        if observed is None:
                            (log.parent/'child.txt').write_text(str(child),encoding='ascii')
                        visible = bool(ui.IsWindowVisible(child))''')
    host = dict(vars(graphics))
    exec(window,host)
    return scope['compile_driver'],host['graphics']


def capture(case, raw):
    check(case.parent==BUILD and case.resolve(strict=True)==case and re.fullmatch('run-battle[0-9a-z-]+',case.name),case)
    project = case/'Project'
    source = project/'Builds/Campaign'
    check(source.resolve(strict=True)==source and not (project/'Temp/UnityLockfile').exists(),source)
    validation = json.loads((case/'validated.json').read_bytes())
    check(digest(case/'raw.sha256')==raw==validation['raw.sha256'],'unapproved player manifest')
    inputs = digest(case/'inputs.sha256')
    check(inputs==validation['inputs.sha256'],'source manifest changed')
    pinned = load_manifest(case/'inputs.sha256')
    published = load_manifest(case/'raw.sha256')
    check(published==snapshot(source),'build snapshot changed')
    check(fingerprint(snapshot(SEED))==SEED_HASH,'synthetic chapter 4 save changed')
    check(OUT.resolve()==OUT and shutil.disk_usage(qa.TMP).free>8*1024**3, OUT)
    OUT.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='take-',dir=OUT))
    print(run,flush=True)
    compile_driver, play = driver_tools()
    hashes = compile_driver(project,run,False)
    sources = json.loads((run/'sources.json').read_bytes())
    check(all(pinned.get(k)==sha for k,sha in sources.items()), 'unmatched source file')
    exe = qa.prepare_player(source,run,hashes)
    qa.seed(run,SEED)
    (run/'Local').mkdir()
    patches = {p.name:digest(p) for p in sorted(run.glob('*.cs'))}
    originals = {Path(k).name:v for k,v in sources.items() if Path(k).name in patches}
    copies = snapshot(run/'Player')
    changes = {k:[published[k],v] for k,v in copies.items() if v!=published[k]}
    hashes.update(source=case.name, raw=raw, inputs=inputs, dll=hashes['campaign'], identity=hashes['qaIdentity'],
                  qa_dll=hashes['driver'], seed=SEED_HASH, originals=originals, changed_scripts=patches,
                  player_changes=changes, capture=digest(Path(__file__)), qa=digest(Path(qa.__file__)),
                  graphics=digest(Path(graphics.__file__)), qa_player=exe.relative_to(run).as_posix())
    (run/'inputs.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
    log = run/'game.log'
    play(exe,log,dict(P4_SOLO_TEST='chapter4',P4_SOLO_NAME='独行实测',P4_SOLO_DIR=str(run/'User/CampaignProfile'),LOCALAPPDATA=str(run/'Local')))
    text=log.read_text(encoding='utf-8-sig',errors='replace')
    check(all(x in text for x in ['Direct3D 11','CLICK_PAUSE_PASS','ESC_PAUSE_PASS',' START_RECORD 1280x720 晷心深庭',' END_RECORD ',' PASS saved ','EXPECT_QUIT adapter=Z']),log)
    check(not re.search('Exception|SOLO FAIL|Assertion failed|Invalid monster atlas|图集不完整|备用绘制|defeat=',text),log)
    check(not (run/'Local/DnfPixel').exists() and fingerprint(snapshot(SEED))==SEED_HASH,'legacy write or seed changed')
    check(published==snapshot(source) and raw==digest(case/'raw.sha256') and inputs==digest(case/'inputs.sha256'),'build changed')
    check(copies==snapshot(run/'Player'),'QA player changed during capture')
    (run/'exit.json').write_text(json.dumps(dict(exit=0,source=case.name,raw=raw)),encoding='utf8')
    print('verified',len(published),'player files,',(run/'frames.rgb').stat().st_size//2764800,'raw frames',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case',type=Path)
    parser.add_argument('raw_sha256')
    args=parser.parse_args()
    capture(args.case.absolute(),args.raw_sha256)
