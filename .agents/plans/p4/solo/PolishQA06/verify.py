"""Run gate, first-win, disk, and boss reward checks in a private Win64 player."""
import argparse
import inspect
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from PolishQA04 import fifth as old
from PolishQA04.fifth import qa, base, BUILD, check, digest, snapshot, fingerprint, replace
from PolishQA04.pointer import slots as old_slots
from PolishLookQA import fast

OUT = qa.TMP/'polish-qa06'
OFFICIAL = BUILD/'run-polish06'
PREVIEW = BUILD/'run-polish04'
PREVIEW_RAW = '0ab2d1ab4c98803b2f5e5754b018d59aa7f6a7e7e4e5cd8794741447e6113db4'
PROBE = HERE/'GateProbe.cs'


def driver(src):
    src = replace(src, '            switch (phase)', '            if (GateTest()) return;\n            switch (phase)')
    src = replace(src, '        string lastMenu;', PROBE.read_text(encoding='utf8')+'\n        string lastMenu;')
    src = replace(src, '                string menu=', '                GateMouse();\n                string menu=')
    src = replace(src, 'guide={guideSite}', 'guide={guideSite} x={world.Nav.X} y={world.Nav.Y}')
    src = replace(src, '                    Require(game.Walking && !controls.Paused && world.Near=="gate" && atlas==AtlasPage.Closed, "spawn "+Snapshot());', '''                    CheckArrival("spawn");
                    Require(!controls.Paused && atlas==AtlasPage.Closed, "spawn "+Snapshot());''')
    src = replace(src, 'game.Walking && world.Near=="gate" && roster.Count==2', 'game.Walking && !game.SiteMenu && roster.Count==2')
    src = replace(src, 'CheckSaved(); QaPhoto("town");', 'CheckArrival("created"); CheckSaved(); QaPhoto("town");')
    src = replace(src, '''                case "GATE":
                    Require(world.Near=="gate" && game.Walking,"not at south gate");
                    Go("ROUTE"); Press(Z); return;
''', '')
    src = replace(src,'if (game.Cleared) { QaPhoto(task=="fresh" ? "clear" : game.Battle.EncounterId+"-clear"); ++wins; Go("TOWN"); Press(Z); return; }', 'if (game.Cleared) { Go("RESULT_TEST"); return; }')
    src = replace(src,'                    QaPhoto("returned");', '''                    CheckArrival("return");
                    if (age<40) return;
                    Require(game.P.gold==gateWallet+60,"wrong reward after returning");
                    QaPhoto("returned");''')
    return src


def new_dir(preview):
    check(OUT.resolve()==OUT,OUT)
    OUT.mkdir(parents=True,exist_ok=True)
    run=Path(tempfile.mkdtemp(dir=OUT,prefix='preview-' if preview else 'trial-'))
    print('OUTPUT',run,flush=True)
    return run


def compile_inputs(run,case,preview):
    project=case/'Project'
    check(case.resolve(strict=True)==case and not (project/'Temp/UnityLockfile').exists(),case)
    if preview:
        check(preview.parent==qa.TMP/'polish-join06' and preview.name.startswith(('preview-','freeze-')),preview)
        manifest=preview/'runtime.sha256'
        copy=run/'Project'
        shutil.copytree(preview/'Project/Assets/Campaign/Runtime',copy/'Assets/Campaign/Runtime')
        rsp,=(project/'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp')
        args=[line.replace('"Library/',f'"{project.as_posix()}/Library/') for line in rsp.read_text(encoding='utf-8-sig').splitlines() if not line.startswith('"Assets/')]
        args.extend('"'+p.relative_to(copy).as_posix()+'"' for p in sorted((copy/'Assets').rglob('*.cs')))
        test_rsp=copy/rsp.relative_to(project)
        test_rsp.parent.mkdir(parents=True)
        test_rsp.write_text('\n'.join(args)+'\n',encoding='utf8')
        project=copy
    else:
        manifest=case/'inputs.sha256'
    pinned={n:s for s,n in (row.split('  ',1) for row in manifest.read_text(encoding='utf-8-sig').splitlines()) if n.startswith('Assets/Campaign/Runtime/') and n.endswith('.cs')}
    check(len(pinned)>=270 and 'Assets/Campaign/Runtime/Progression/GoldText.cs' in pinned,'wrong inputs')
    previous=base.add_town
    saved=base.old.HERE
    custom=run/'custom'
    custom.mkdir()
    probe=old.patch_probe((saved/'BattleProbe.cs').read_text(encoding='utf-8-sig'))
    (custom/'BattleProbe.cs').write_text(probe,encoding='utf8')
    try:
        base.old.HERE=custom
        base.add_town=lambda src:driver(previous(src))
        hashes=base.compiler(project,run)
    finally:
        base.old.HERE=saved
        base.add_town=previous
    check(json.loads((run/'sources.json').read_bytes())==pinned,'source mismatch')
    hashes.update(source=case.name,inputs=digest(manifest),runner=digest(Path(__file__)),gate=digest(PROBE),preview=preview.name if preview else None)
    return hashes


def slots(path):
    # Check bright coverage of all three disjoint regions of each of the 8 cards.
    code=replace(inspect.getsource(old_slots), '402 + (i % 4) * 166, 250 + (i // 4) * 73','438 + (i % 4) * 159, 267 + (i // 4) * 82')
    code=replace(code,"[('icon', 6, 16, 42, 52), ('tag', 47, 5, 157, 30), ('caption', 47, 30, 157, 63)]", "[('icon', 7, 20, 43, 56), ('tag', 47, 6, 149, 32), ('caption', 47, 32, 149, 72)]")
    namespace={'check':check,'Image':Image}
    exec(code,namespace)
    return namespace['slots'](path)


def verify_task(run,task,baseline):
    log=(run/(task+'.log')).read_text(encoding='utf-8-sig',errors='replace')
    check('QA_DONE' in log and not re.search('QA_FAIL|Shader error|Shader.*not supported|MissingReferenceException',log,re.I),task)
    expected=dict(baseline[task])
    expected['gold']*=2
    profile=qa.payload(run/('profile-'+task))
    changed=[key for key in expected if profile[key]!=expected[key]]
    check(not changed,('progress changed',task,changed))
    check('QA_ARRIVE spawn' in log,task)
    frames=dict(re.findall(r'QA_FRAME (\S+) (.+)',log))
    for name in frames:
        with Image.open(run/(name+'.png')) as image:
            check(image.size==(1280,720) and image.getcolors(64) is None,name)
    expected_wins={'fresh':1,'reopen':0,'extend':3}[task]
    payments=re.findall(r'QA_GOLD room=(\S+) before=(\d+) after=(\d+) amount=(\S+)',log)
    check(len(payments)==expected_wins and all(int(b)+60==int(a) and amount=='6,000' for _,b,a,amount in payments),payments)
    enter=re.findall(r'QA_ENTER trip=(\d+) x=(\S+) y=(\S+) rows=(\d+)',log)
    if task=='fresh':
        check(len(enter)==2 and 'QA_LEAVE' in log and 'noRetrigger=true' in log and 'QA_ARRIVE return' in log,enter)
        check(all('fresh-'+n in frames for n in 'pause sound key-tab bindings town approach cancel-before cancel-after gate clear returned'.split()),frames.keys())
    elif task=='extend':
        check(len(enter)>=3 and all('extend-C1-0'+str(i)+'-clear' in frames for i in [2,3,4]),enter)
    else:
        check(not enter and 'reopen-reloaded' in frames and snapshot(run/'profile-fresh')==snapshot(run/'profile-reopen'),'profile changed on restart')
    return dict(gates=enter,payments=payments,balance=profile['gold'],frames=list(frames))


def copy_preview(trial,run,hashes):
    check(trial.resolve(strict=True)==trial and trial.parent==OUT and trial.name.startswith('preview-'),trial)
    original=json.loads((trial/'inputs.json').read_bytes())
    check(original['source']==PREVIEW.name and original['raw']==PREVIEW_RAW,'different preview resources')
    dll=run/'DnfPixel.Campaign.dll'
    compiled=run/'compiled.dll'
    dll.rename(compiled)
    shutil.copyfile(trial/dll.name,dll)
    fast.ROOT=OUT
    exe=fast.from_trial(trial,run,hashes)
    shutil.copyfile(compiled,dll)
    shutil.copyfile(compiled,run/'Player'/fast.DLL)
    check(digest(run/'Player'/fast.DLL)==hashes['driver'],'preview driver mismatch')
    files={p.relative_to(run/'Player').as_posix():hashes['texture_source'] if p.name=='resources.assets.resS' else digest(p) for p in (run/'Player').rglob('*') if p.is_file()}
    hashes['copy']=fingerprint(files)
    return exe


def main(args):
    preview=args.preview.resolve(strict=True) if args.preview else None
    case,raw=(PREVIEW,PREVIEW_RAW) if preview else (OFFICIAL,args.raw)
    validated=json.loads((case/'validated.json').read_bytes())
    check(validated['raw.sha256']==raw==digest(case/'raw.sha256') and validated['inputs.sha256']==digest(case/'inputs.sha256'),case)
    run=new_dir(preview)
    hashes=compile_inputs(run,case,preview)
    if args.compile_only: return
    player=case/'Project/Builds/Campaign'
    check(preview or not args.reuse,'reuse is only for rehearsals')
    exe=copy_preview(args.reuse.absolute(),run,hashes) if args.reuse else qa.prepare_player(player,run,hashes)
    check(hashes['raw']==raw,'wrong player')
    hashes.update(case=str(case.relative_to(qa.TMP)),probes={p.name:digest(p) for p in run.glob('*.cs')})
    (run/'inputs.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
    baseline=base.old.baseline()
    result={}
    for task in ['fresh','reopen','extend']:
        qa.play(run,exe,task,gui=True)
        result[task]=verify_task(run,task,baseline)
        print('PASS',task,'balance',result[task]['balance'],'gates',len(result[task]['gates']),flush=True)
        (run/'record.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    result['slots']=slots(run/'extend-C1-04-clear.png')
    check(fingerprint(snapshot(player))==hashes['package'] and fingerprint(snapshot(run/'Player'))==hashes['copy'],'changed player')
    (run/'record.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    manifest=run/'evidence.sha256'
    manifest.write_text(''.join(f'{digest(p)}  {p.name}\n' for p in sorted(run.iterdir()) if p.is_file()),encoding='utf8')
    print('PASS 8 reward slots',run,digest(manifest),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preview',type=Path)
    mode.add_argument('--raw')
    parser.add_argument('--reuse',type=Path)
    parser.add_argument('--compile-only',action='store_true')
    main(parser.parse_args())
