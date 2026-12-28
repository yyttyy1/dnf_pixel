"""Check combat-only changes in an isolated run-polish05 player."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PolishQA04.verify import HERE, OUT, BUILD, base, qa, digest, check, snapshot, fingerprint
from PolishQA04.pointer import slots, branch
from verify import replace

CASE = BUILD/'run-polish05'
ROOT = OUT/'fifth'
CLOCK = HERE/'clock/Clock.cs'


def patch_driver(src):
    return replace(src, '            switch (phase)', '            if (gameClockTest && ClockStep()) return;\n            switch (phase)')


def patch_probe(src):
    src = replace(src, 'if (y>=117 && y<=217) qaText.Add(drawn);', '''if (y>=117 && y<=217)
            {
                Require(x+w/2<240 || x+w/2>1040, "unexpected middle banner: "+drawn);
                qaText.Add(drawn);
            }''')
    src = replace(src, 'if (b.BellPreview && qaText.Any(x=>x.Contains("金线")))',
        'if (b.BellPreview && f.Target!=null && !f.Target.IsWarning && !f.Target.IsAttacking)')
    src = replace(src, 'if (b.BellStep!=GateBellStep.None && qaText.Count>0)', '''if (f.Target!=null && f.Boss && f.Target.IsWarning)
                {
                    float p=f.Target.WarningProgress;
                    if(p>=.1f && p<.3f) QaPhoto("boss-early");
                    if(p>=.5f && p<.7f) QaPhoto("boss-mid");
                    if(p>=.9f) QaPhoto("boss-late");
                }
                if (b.BellStep!=GateBellStep.None)''')
    src = replace(src, 'if (task=="extend") Require(qaNoticeCases>0,"no bell cues");', '''if (task=="extend")
            {
                if (!gameClockTest) Require(qaNoticeCases>0,"no bell mechanism");
                if (!gameClockTest) foreach (string stage in new[]{"Lure","Locked","Exposed"})
                    Require(qaShots.Contains(task+"-bell-"+stage),"missing state "+stage);
            }''')
    src = replace(src, '        string qaRoom;', '''        bool gameClockTest => task=="extend" && System.Environment.GetEnvironmentVariable("C1_CLOCK")=="1";
        string qaRoom;''')
    src = replace(src, '            qaSeenThemes|=', '            if (gameClockTest) ClockHud();\n            qaSeenThemes|=')
    src = replace(src, '        void QaFinish()\n        {', CLOCK.read_text(encoding='utf-8-sig') + '''
        void QaFinish()
        {
            if (gameClockTest) ClockFinish();''')
    return src


def compile_driver(run, raw, preview=None):
    if preview is None:
        project = CASE/'Project'
        check(CASE.resolve(strict=True)==CASE and not (project/'Temp/UnityLockfile').exists(), CASE)
        check(digest(CASE/'raw.sha256') == raw, 'wrong player')
        manifest = CASE/'inputs.sha256'
    else:
        check(preview.parent==qa.TMP/'polish-join05' and preview.name.startswith('preview-'), preview)
        project = run/'Project'
        manifest = preview/'runtime.sha256'
        shutil.copytree(preview/'Project/Assets/Campaign/Runtime',project/'Assets/Campaign/Runtime')
        reference = BUILD/'run-polish01/Project'
        rsp, = (reference/'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp')
        args = [line.replace('"Library/', f'"{reference.as_posix()}/Library/') for line in rsp.read_text(encoding='utf-8-sig').splitlines() if not line.startswith('"Assets/')]
        args.extend('"'+p.relative_to(project).as_posix()+'"' for p in sorted((project/'Assets').rglob('*.cs')))
        test_rsp = project/rsp.relative_to(reference)
        test_rsp.parent.mkdir(parents=True)
        test_rsp.write_text('\n'.join(args)+'\n',encoding='utf8')
    pinned = {name:sha for sha,name in (line.split('  ', 1) for line in manifest.read_text(encoding='utf-8-sig').splitlines())
              if name.startswith('Assets/Campaign/Runtime/') and name.endswith('.cs')}
    check(len(pinned)==269 and 'Assets/Campaign/Runtime/Adventure/ComboArt.cs' in pinned, 'not fifth build')
    saved, previous = base.old.HERE, base.add_town
    custom = run/'custom'
    custom.mkdir()
    probe = patch_probe((saved/'BattleProbe.cs').read_text(encoding='utf-8-sig'))
    (custom/'BattleProbe.cs').write_text(probe, encoding='utf8')
    try:
        base.old.HERE = custom
        base.add_town = lambda src: patch_driver(previous(src))
        hashes = base.compiler(project, run)
    finally:
        base.old.HERE = saved
        base.add_town = previous
    check(json.loads((run/'sources.json').read_bytes()) == pinned, 'different code')
    hashes.update(inputs=digest(manifest), runner=digest(Path(__file__)), clock_script=digest(CLOCK), source=CASE.name)
    return hashes


def destination(prefix):
    check(ROOT.resolve() == ROOT, ROOT)
    ROOT.mkdir(exist_ok=True, parents=True)
    run = Path(tempfile.mkdtemp(dir=ROOT, prefix=prefix+'-'))
    print('run', run, flush=True)
    return run


def first(raw):
    run = destination('trial')
    hashes=compile_driver(run, raw)
    base.play(CASE, run, hashes, raw)
    check(snapshot(run/'profile-fresh') == snapshot(run/'profile-reopen'), 'save changed on reopen')
    print('PASS first fight', run, flush=True)


def boss(raw, trial, clock):
    check(trial.resolve(strict=True)==trial and trial.parent==ROOT and trial.name.startswith('trial-'), trial)
    check((trial/'evidence.sha256').is_file(), 'first encounter incomplete')
    inputs = json.loads((trial/'inputs.json').read_bytes())
    check(inputs['raw']==raw==digest(CASE/'raw.sha256') and inputs['inputs']==digest(CASE/'inputs.sha256'), 'different build')
    check(inputs['runner']==digest(Path(__file__)), 'test changed')
    run = destination('clock' if clock else 'boss')
    dll=run/'DnfPixel.Campaign.dll'
    shutil.copyfile(trial/dll.name,dll)
    check(digest(dll)==inputs['driver'],'different driver')
    info=dict(trial=trial.name, branch='clock' if clock else 'standard', runner=digest(Path(__file__)))
    player=CASE/'Project/Builds/Campaign'
    exe=branch(trial,run,info)
    check(info['raw']==raw and info['qaIdentity']!=inputs['qaIdentity'], 'wrong player or shared identity')
    source=trial/'profile-reopen'
    shutil.copytree(source,run/'User/CampaignProfile')
    check(snapshot(source)==snapshot(run/'User/CampaignProfile')==snapshot(trial/'profile-fresh'), 'broken checkpoint')
    os.environ['C1_CLOCK']='1' if clock else '0'
    qa.play(run,exe,'extend',gui=True)
    text=(run/'extend.log').read_text(encoding='utf-8-sig',errors='replace')
    check('QA_DONE wins=3' in text and not re.search('QA_FAIL|Shader error|MissingReferenceException',text,re.I), 'failed chapter')
    data=qa.payload(run/'profile-extend')
    if clock:
        check(data['world']['landmarkChoice']=='clock', 'missing saved landmark')
        check(text.count('QA_CLOCK_RING consumed=true stagger=1800')==1, 'lost or repeated interrupt')
    else:
        check({k:data[k] for k in base.old.FIELDS}==base.old.baseline()['extend'], 'incorrect progress')
        info.update(rewards=slots(run/'extend-C1-04-clear.png'))
    frames=dict(re.findall(r'QA_FRAME (extend-\S+) (.+)', text))
    if clock:
        check('extend-clock-repair' in frames and 'Z 敲钟' in frames['extend-clock-ready'] and
              '敲钟' not in frames['extend-clock-used'], 'wrong ring prompt')
    else:
        for name in ['C1-04-warn','bell-Lure','bell-Locked','bell-Exposed','boss-early','boss-mid','boss-late']:
            check('extend-'+name in frames, name)
    for name in frames:
        with Image.open(run/(name+'.png')) as image:
            check(image.size==(1280,720) and image.getcolors(64) is None,name)
    info.update(frames=frames, progress=[data[k] for k in ['level','experience','gold','encounterCounter']])
    check(fingerprint(snapshot(player))==info['package'] and fingerprint(snapshot(run/'Player'))==info['copy'], 'changed player')
    (run/'record.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
    evidence=run/'evidence.sha256'
    evidence.write_text(''.join(f'{digest(p)}  {p.name}\n' for p in sorted(run.iterdir()) if p.is_file()),encoding='utf8')
    print('PASS', info['branch'], info['progress'], len(frames),digest(evidence),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', nargs='?')
    parser.add_argument('--compile-only', type=Path)
    parser.add_argument('--boss',type=Path)
    parser.add_argument('--clock',action='store_true')
    args=parser.parse_args()
    if args.compile_only:
        check(not args.raw and not args.boss, 'compile-only is independent of the player')
        print(compile_driver(destination('compile'), None, args.compile_only.resolve(strict=True)))
    elif args.boss: boss(args.raw, args.boss.absolute(),args.clock)
    else: first(args.raw)
