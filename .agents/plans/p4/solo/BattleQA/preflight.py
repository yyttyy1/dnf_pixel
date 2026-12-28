"""Exercise a frozen BattleJoin on a private, instrumented copy of run-town02."""
import argparse
import inspect
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parent / 'WinSword/QA'), str(HERE.parent / 'BattleJoin')]
import replay as qa
import graphics
import join
from replay import check, digest, fingerprint, replace, snapshot

CASE = qa.TMP / 'p4-townbuild/run-town02'
PROJECT = CASE / 'Project'
PLAYER = PROJECT / 'Builds/Campaign'
OUT = qa.TMP / 'p4-battleqa'
RAW = '7ebfe8b5ccc3dce3808b92912c799cba1cf41ed261ae5e4c35b1244d4ea8d742'
SEED = qa.OUT / 'journey-69ivvbe8/profile-readc4'
SEED_HASH = 'fc66258dd222361c59aaa798aa039321eaf3789b4d5ae2163afbc4b145aefcc8'
REF_HASH = 'c5ffba64d24dbef8ec1b7974817ad13a576eb7bd761f6f1ad297666adc79dede'
FIELDS = 'classId level experience gold encounterCounter skills features claimedRewards world'.split()


def baseline():
    ref = {}
    for task in qa.SUITES['journey'].split():
        payload = qa.payload(SEED.parent/('profile-'+task))
        ref[task] = {key:payload[key] for key in FIELDS}
    check(join.sha(json.dumps(ref,sort_keys=True).encode())==REF_HASH, 'WinSword reference changed')
    return ref


def compiler():
    # Keep WinSword's store redirection, player identity, input adapter and sprite probes.
    check(digest(Path(qa.__file__)) == 'be0cd156df10d23e1364e1825ba7e52427a79f657f18b7475910d7a2698c2190', qa.__file__)
    check(digest(Path(graphics.__file__)) == '630c6764041c6e5a8d29dfc01bb6982892542a584cedfb717e3bed38558028e8', graphics.__file__)
    script = inspect.getsource(qa.compile_driver)
    script = replace(script, "    if full:\n        from pages import patch_pages", "    full=False\n    if full:\n        from pages import patch_pages")
    script = replace(script, ' if rehearsal else project', ' if rehearsal else parent_project')
    script = replace(script, '    if rehearsal:', '''    check(set(sources) == original_sources, 'response inputs differ')
    sources = sorted(f.relative_to(project).as_posix() for f in (project/'Assets').rglob('*.cs'))
    if rehearsal:''')
    script = replace(script, '    hashes = {}', '''    changes['M4Game.cs'].append(('world.Frame(Time.unscaledDeltaTime * 1000f,false);','world.Frame(Time.deltaTime * 1000f,false);'))
    changes['LayeredHeroSprites.cs']=[('group.sortingLayerID = fallback.sortingLayerID;', 'M4Game.QaPose(clip,slot);\\n            group.sortingLayerID = fallback.sortingLayerID;')]
    changes['FightHudSkin.cs']=[
        ('GUIStyle.none)) fightTheme = i;', 'GUIStyle.none) || QaPickTheme(i)) fightTheme = i;'),
        ('hoverSlot = -1;', 'hoverSlot = -1; QaBeginHud();'),
        ('DrawFightSwitch();','DrawFightSwitch(); QaObserveHud(frame);'),
        ('fightLabel.Draw(new Rect', 'QaText(x,y,w,h,text,fightCaption.text);\\n            fightLabel.Draw(new Rect'),
        ('if (!new Rect(x, y, w, h).Contains(Event.current.mousePosition)) return;',
         'if (!QaHover(index,x,y,w,h) && !new Rect(x, y, w, h).Contains(Event.current.mousePosition)) return;')]
    hashes = {}''')
    script = replace(script, "    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')", '''    driver = replace(driver, 'Application.targetFrameRate=60; if (regional) Time.captureFramerate=30;', 'QualitySettings.vSyncCount=0; Application.targetFrameRate=-1; Time.captureFramerate=60;')
    driver = replace(driver, 'if (regional || task=="extend"', 'QaLoadout(); if (regional || task=="extend"')
    driver = replace(driver, 'FightTest(); return;', 'if (!QaFightInput()) FightTest(); return;')
    driver = replace(driver, 'case "TRIAL":', 'case "TRIAL":\\n                    QaTrialFrame();')
    driver = replace(driver, 'if (game.Defeated)\\n', 'if (game.Defeated) QaPhoto("defeat");\\n                    if (game.Defeated)\\n')
    driver = replace(driver, 'if (game.Cleared) { ++wins;', 'if (game.Cleared) { QaPhoto("clear"); ++wins;')
    driver = replace(driver, 'Trace("PASS "+result', 'QaFinish(); Trace("PASS "+result')
    (run/'SoloDriver.cs').write_text(driver,encoding='utf8')
    shutil.copyfile(qa_dir/'BattleProbe.cs',run/'BattleProbe.cs')
    args.append('"BattleProbe.cs"')''')
    script = replace(script, "    shutil.copyfile(HERE/'Probe.cs',run/'Probe.cs')", '''    probe = (HERE/'Probe.cs').read_text(encoding='utf-8-sig')
    probe = replace(probe, 'layers.Any(x => x.name == "Body")', 'QaBody(layers)')
    (run/'Probe.cs').write_text(probe,encoding='utf8')''')
    env = dict(vars(qa), parent_project=PROJECT, qa_dir=HERE,
               original_sources={p.as_posix() for p in join.parent()})
    exec(script, env)
    return env['compile_driver']


def make_run(approved):
    check(PROJECT == join.BASE and OUT.resolve() == OUT and digest(CASE / 'raw.sha256') == RAW, CASE)
    original = join.parent()
    overlay, records = join.verify(join.HERE, original)
    check(join.sha(records['SHA256SUMS']) == approved, 'wrong BattleJoin digest')
    rsp, = (PROJECT / 'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp')
    check(digest(rsp) == join.RESPONSE and not (PROJECT/'Temp/UnityLockfile').exists(), rsp)
    OUT.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='trial-', dir=OUT))
    print(run, flush=True)
    project = run / 'Project'
    for rel, data in (original | overlay).items():
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    for name, data in records.items():
        (run / name).write_bytes(data)
    hashes = compiler()(project, run, False)
    expected = {k.as_posix():join.sha(v) for k,v in (original|overlay).items() if k.suffix == '.cs'}
    check(json.loads((run/'sources.json').read_bytes()) == expected, 'incorrect source selection')
    check(hashes['rsp'] == join.RESPONSE, 'wrong response')
    exe = qa.prepare_player(PLAYER, run, hashes)
    hashes.update(overlay=approved, parent=join.PARENT, code=digest(Path(__file__)),
                  probe=digest(HERE/'BattleProbe.cs'), player=exe.relative_to(run).as_posix(),
                  changedScripts={p.name:digest(p) for p in run.glob('*.cs')})
    (run/'inputs.json').write_text(json.dumps(hashes, indent=2), encoding='utf8')
    return run, exe, hashes


def play(run, exe, hashes, tasks):
    ref = baseline()
    for task in tasks:
        qa.play(run, exe, task, gui=True)
        log = (run/(task+'.log')).read_text(encoding='utf-8-sig', errors='replace')
        check('QA_FAIL' not in log and 'QA_DONE' in log, task)
        for label in re.findall(r'QA_FRAME ([a-zA-Z0-9_-]+) ', log):
            image = run/(label + '.png')
            check(image.stat().st_size > 10000 and image.read_bytes()[16:24] == b'\0\0\x05\0\0\0\x02\xd0', image)
        payload = qa.payload(run/('profile-'+task))
        changed = [key for key in FIELDS if payload[key]!=ref[task][key]]
        check(not changed, (task, 'progression differs from WinSword', changed))
        print('WinSword progression matched', task, 'frames', len(list(run.glob(task+'-*.png'))), flush=True)
    check(digest(CASE/'raw.sha256') == hashes['raw'] == RAW, 'manifest changed')
    check(fingerprint(snapshot(PLAYER)) == hashes['package'] and fingerprint(snapshot(run/'Player')) == hashes['copy'], 'player changed')
    check(join.parent() and digest(join.HERE/'SHA256SUMS') == hashes['overlay'], 'input changed')
    checks = {p.name:digest(p) for p in run.iterdir() if p.is_file() and p.suffix in {'.png','.log','.json','.cs','.dll'}}
    checks['baseline']=REF_HASH
    for folder in run.glob('profile-*'):
        checks[folder.name] = fingerprint(snapshot(folder))
    (run/'evidence.json').write_text(json.dumps(checks, indent=2), encoding='utf8')
    print('unchanged', hashes['package'], flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('approved', help='SHA-256 of BattleJoin/SHA256SUMS')
    p.add_argument('--play', choices=['journey','full','first','summit'])
    p.add_argument('--resume', type=Path, help='previous matching journey profile-... under this QA root')
    args = p.parse_args()
    check(not args.resume or args.play == 'journey', 'resume is journey only')
    run, exe, hashes = make_run(args.approved)
    if not args.play: return
    if args.play == 'full':
        check(fingerprint(snapshot(SEED)) == SEED_HASH, SEED)
        qa.seed(run, SEED)
        tasks = ['chapter4','readfinal']
    else:
        tasks = qa.SUITES[args.play].split()
        if args.play == 'summit':
            final=SEED.parent/'profile-readfinal'
            check(qa.payload(final)['level']==50 and qa.payload(final)['classId']=='swordsman', final)
            qa.seed(run,final)
    if args.resume:
        old = args.resume.resolve()
        check(old.parent.parent==OUT and old.name.startswith('profile-'), old)
        prior = json.loads((old.parent/'inputs.json').read_bytes())
        check(all(hashes[k]==prior[k] for k in ('overlay','sources','package','rsp')), old)
        tasks=tasks[tasks.index(old.name.removeprefix('profile-'))+1:]
        check(tasks, 'already done')
        shutil.copytree(old,run/'User/CampaignProfile')
        if old.name == 'profile-readfinal': shutil.copytree(old,run/'profile-readfinal')
    play(run,exe,hashes,tasks)


if __name__ == '__main__': main()
