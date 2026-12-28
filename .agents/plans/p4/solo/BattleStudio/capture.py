"""Record two deterministic motion takes in a frozen Win64 build's private QA copy."""
from pathlib import Path
import argparse, inspect, json, re, shutil, sys, tempfile

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from BattleFilm.capture import qa, BUILD, SEED, SEED_HASH, load_manifest, snapshot, digest, check, fingerprint, replace, graphics

OUT = qa.TMP/'p4-battlestudio'
EXPECTED = (1280,720,390)
PINS = {
    Path(qa.__file__): 'be0cd156df10d23e1364e1825ba7e52427a79f657f18b7475910d7a2698c2190',
    Path(graphics.__file__): '630c6764041c6e5a8d29dfc01bb6982892542a584cedfb717e3bed38558028e8',
}


def compiler():
    for path, sha in PINS.items(): check(digest(path)==sha, path)
    text = inspect.getsource(qa.compile_driver)
    text = replace(text, "    if full:\n        from pages import patch_pages", "    full=False\n    if full:\n        from pages import patch_pages")
    text = replace(text, '    hashes = {}', '''    changes['M4Game.cs'].append(('world.Frame(Time.unscaledDeltaTime * 1000f,false);','world.Frame(Time.deltaTime * 1000f,false);'))
    changes['CampaignHud.cs'].append(('++passes;', '++passes; if (phase=="FIGHT") return;'))
    changes['ChapterBattle.cs']=[('new BattleSimulation(service.Catalog.Config, true, build, slots);','new BattleSimulation(service.Catalog.Config, false, build, slots);')]
    changes['CombatSliceView.cs']=[('            mine.Draw(battle, stopped);','            if (battle.RoomActive) { DrawHero(battle,worn); return; }\\n            mine.Draw(battle, stopped);')]
    changes['LayeredHeroSprites.cs']=[('            var body = book.Source.cells[book.Id[WornBook.Body] - 1];','            M4Game.StudioPose(clip,slot,bend,group.transform.localScale.x);\\n            var body = book.Source.cells[book.Id[WornBook.Body] - 1];'),
      ('if (id < 1)', 'if (id < 1 || WornBook.IsLight(i) && !M4Game.DrawLight())')]
    hashes = {}''')
    text = replace(text, "        ('case \"FIGHT\":', 'case \"FIGHT\":\\n                    if (age==1) CheckSceneSprites(false);'),", "")
    text = replace(text, "    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')", '''    driver = replace(driver, 'Application.targetFrameRate=60; if (regional) Time.captureFramerate=30;', 'QualitySettings.vSyncCount=0; Application.targetFrameRate=-1; Time.captureFramerate=60;')
    driver = replace(driver, 'FightTest(); return;', 'StudioKeys(); return;')
    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')
    shutil.copyfile(studio_dir/'Studio.cs',run/'Studio.cs')
    args.append('"Studio.cs"')''')
    scope = dict(vars(qa), studio_dir=HERE)
    exec(text, scope)
    return scope['compile_driver']


def capture(case, raw):
    check(case.parent == BUILD and case.resolve(strict=True)==case and re.fullmatch('run-battle[0-9a-z-]+',case.name),case)
    project = case/'Project'
    source = project/'Builds/Campaign'
    check(source.resolve(strict=True)==source and not (project/'Temp/UnityLockfile').exists(),source)
    validation = json.loads((case/'validated.json').read_bytes())
    inputs = digest(case/'inputs.sha256')
    check(digest(case/'raw.sha256')==raw==validation['raw.sha256'] and inputs==validation['inputs.sha256'],'unapproved or changed build')
    pinned = load_manifest(case/'inputs.sha256')
    published = load_manifest(case/'raw.sha256')
    check(published == snapshot(source), 'build snapshot changed')
    check(fingerprint(snapshot(SEED)) == SEED_HASH, 'synthetic checkpoint changed')
    check(OUT.resolve()==OUT and shutil.disk_usage(qa.TMP).free>5*1024**3, OUT)
    OUT.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='take-',dir=OUT))
    print(run,flush=True)
    hashes = compiler()(project,run,False)
    sources = json.loads((run/'sources.json').read_bytes())
    check(all(pinned.get(k)==sha for k,sha in sources.items()),'unmatched source file')
    exe = qa.prepare_player(source,run,hashes)
    copies = snapshot(run/'Player')
    patches = {p.name:digest(p) for p in sorted(run.glob('*.cs'))}
    originals = {Path(k).name:v for k,v in sources.items() if Path(k).name in patches}
    changes = {k:[published[k],v] for k,v in copies.items() if v!=published[k]}
    hashes.update(source=case.name, raw=raw, inputs=inputs, seed=SEED_HASH, step_hz=60,
                  originals=originals, changed_scripts=patches, player_changes=changes,
                  capture=digest(Path(__file__)), scripts={p.name:sha for p,sha in PINS.items()})
    (run/'inputs.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
    profile = run/'User/CampaignProfile'
    before = qa.seed(run,SEED)
    local = run/'Local'
    local.mkdir()
    for quiet in (False, True):
        part = run/('no-flash' if quiet else 'original-fx')
        part.mkdir()
        log = part/'player.log'
        graphics.graphics(exe,log,dict(P4_SOLO_TEST='chapter4',P4_SOLO_NAME='独行实测',P4_SOLO_DIR=str(profile),
                                     STUDIO_NO_FLASH='1' if quiet else '0',LOCALAPPDATA=str(local)))
        text = log.read_text(encoding='utf-8-sig',errors='replace')
        w,h,n = EXPECTED
        check(all(s in text for s in ['Direct3D 11', f'STUDIO {w}x{h} 月晷外廊 noFlash={quiet}',f' PASS STUDIO frames={n}']),log)
        check(not re.search(r'Exception|SOLO FAIL|Assertion failed|图集不完整|备用绘制|defeat=',text),log)
        check((part/'frames.rgb').stat().st_size==w*h*n*3,'truncated film')
        check(not (local/'DnfPixel').exists() and before==snapshot(profile),'save changed')
    check(published==snapshot(source) and raw==digest(case/'raw.sha256') and inputs==digest(case/'inputs.sha256'),'build changed')
    check(copies==snapshot(run/'Player') and fingerprint(snapshot(SEED))==SEED_HASH,'QA player or checkpoint changed')
    (run/'exit.json').write_text(json.dumps(dict(exit=0,source=case.name,raw=raw)),encoding='utf8')
    print('verified',len(published),'player files; two runs,',EXPECTED[2],'frames each',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case',type=Path)
    parser.add_argument('raw_sha256')
    args=parser.parse_args()
    capture(args.case.absolute(),args.raw_sha256)
