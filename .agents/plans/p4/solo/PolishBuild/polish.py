"""Build and verify the isolated Win64 sword polish preview; never run the Player."""
import argparse
import hashlib
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / 'BattleBuild'))
import battle
from battle import build, check, digest, inputs, output, package, rows, scan, smoke, town, walk

BASE = build.TMP / 'p4-battlebuild/run-battle01'
PIN = '36b62f7ea68ec0cd3cc7ab41ba2989b2940e45fb23a24c6acdef6eac2b55e37f'
RAW = '39e43e19d7d0dcf6b67717db529184fb005e994e2591b7e35822e554afdc5732'
OUT = build.TMP / 'polish-build'
JOIN = HERE.parent / 'PolishJoin'
FILM = build.TMP / 'polish-film'
LABEL = '画面精修'
SHADER = 'Assets/Campaign/Resources/CombatSilhouette.shader'
FOLDER = 'Assets/Campaign/Resources.meta'
DLL = battle.DLL
GAME = 'Assets/Campaign/Runtime/Adventure/M4Game.cs'
DIGITS = 'Assets/Campaign/Runtime/Features/report/ArtDigits.cs'


def prepare(case):
    editor = build.worker.UNITY
    version = (BASE/'Project/ProjectSettings/ProjectVersion.txt').read_text(encoding='utf8').splitlines()[0]
    check(sys.version_info >= (3, 12) and editor.is_file() and
          version == 'm_EditorVersion: ' + editor.parents[1].name, version)
    for item in ['PlaybackEngines/WindowsStandaloneSupport', 'MonoBleedingEdge/bin/mono.exe',
                 'MonoBleedingEdge/lib/mono/4.5/ikdasm.exe', 'DotNetSdkRoslyn/csc.dll']:
        check((editor.parent/'Data'/item).exists(), item)
    check(shutil.disk_usage(BASE).free > 12 * 1024**3, 'Insufficient room for player and QA')
    print('Offline Win64 Editor and compiler ready:', version, flush=True)
    # Reuse BattleBuild's source, dependency and isolated import-cache checks against this parent.
    battle.BASE, battle.PIN, battle.RAW = BASE, PIN, RAW
    battle.prepare(case)


def snapshot(case):
    # Keep the package paths relative to Project/Packages; no caches or local settings in the ZIP.
    archive = case/'source.zip'
    files = {'Project/'+n:h for n,h in rows(case/'inputs.sha256').items()}
    files.update({'pkgs/'+n:h for n,h in rows(case/'pkgs.sha256').items()})
    for name in ('inputs.sha256','packages.json','pkgs.sha256','parent.sha256','polish.sha256','hub-candidate.sha256'):
        files[name] = digest(case/name)
    if not archive.exists():
        check(digest(case/'deps.zip')==battle.DEPS,'Dependency snapshot drift')
        shutil.copyfile(case/'deps.zip',archive)
        with zipfile.ZipFile(archive,'a',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
            for n in sorted(files.keys()-set(z.namelist())):
                z.write(case/n,n)
    with zipfile.ZipFile(archive,'r') as z:
        check(sorted(z.namelist())==sorted(files),archive)
        for n,h in files.items():
            with z.open(n) as f:
                check(hashlib.file_digest(f,'sha256').hexdigest()==h,n)
    print('Verified standalone source ZIP:',len(files),digest(archive),flush=True)


def restore(case):
    snapshot(case)
    dest = Path(tempfile.mkdtemp(dir=OUT,prefix='restore-'))
    check(dest.resolve()==dest,dest)
    with zipfile.ZipFile(case/'source.zip','r') as z:
        z.extractall(dest)
    check(inputs(dest)==rows(case/'inputs.sha256'),'Restored project mismatch')
    battle.verify_deps(dest)
    build.full.source(dest/'Project')
    report = dict(archive=digest(case/'source.zip'),project=digest(case/'inputs.sha256'),
                  pkgs=digest(case/'pkgs.sha256'),restored=dest.name,packages=19)
    (case/'restored.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('Restored source and package lock verified',report,flush=True)


def inspect(approved):
    listing = JOIN/'SHA256SUMS'
    check(listing.resolve(strict=True)==listing and digest(listing)==approved,'Unapproved polish revision')
    changes = {}
    for path in (JOIN/'overlay').rglob('*'):
        check(path.resolve()==path and not path.is_junction() and not path.is_symlink(),path)
        if path.is_file():
            n = path.relative_to(JOIN/'overlay').as_posix()
            check(n in (SHADER, SHADER+'.meta', FOLDER) or
                  re.fullmatch(r'Assets/Campaign/Runtime/(?:[\w-]+/)*[\w.-]+\.cs(?:\.meta)?',n),n)
            changes[n] = digest(path)
    check({SHADER, SHADER+'.meta', FOLDER} <= changes.keys(), 'Missing silhouette shader or meta')
    check({GAME, DIGITS, DIGITS+'.meta'} <= changes.keys(), 'Missing damage digit changes')
    game = (BASE/'Project'/GAME).read_text('utf-8-sig')
    marker = '            DisposeFightIcons();\n'
    expected_game = game.replace(marker, marker + '            damageDigits.Dispose();\n')
    check(game.count(marker)==1 and expected_game==(JOIN/'overlay'/GAME).read_text('utf-8-sig'),
          'Unexpected M4Game change beyond digit cleanup')
    expected = {'overlay/'+n:sha for n,sha in changes.items()}
    check(changes and rows(listing)==expected and len(listing.read_text('utf8').splitlines())==len(changes),listing)
    check(digest(BASE/'inputs.sha256')==PIN and town.ENTRY not in changes,'Parent or admission drift')
    parent = rows(BASE/'inputs.sha256')
    check(rows(JOIN/'base.sha256')=={n:parent[n] for n in changes if n in parent},'PolishJoin parent differs')
    print('Polish overlay verified:',len(changes),approved,flush=True)
    return changes


def assemble(case,approved):
    project = case/'Project'
    changes = inspect(approved)
    check(digest(case/'parent.sha256')==PIN and digest(case/'packages.json')==town.PKGS,'Parent drift')
    check((project/'Library').is_dir() and not any((case/name).exists() for name in
          ('inputs.sha256','Project/Builds','Project/Temp/UnityLockfile','offline.log')),case)
    files = rows(case/'parent.sha256')
    battle.verify_deps(case)
    resource_dir = (project/SHADER).parent
    check(resource_dir.resolve()==resource_dir and FOLDER not in files, resource_dir)
    resource_dir.mkdir(exist_ok=True)
    for n in changes:
        dest = project/n
        check(dest.resolve()==dest and dest.parent.is_dir(),dest)
        if n == FOLDER:
            check('folderAsset: yes' in (JOIN/'overlay'/n).read_text('utf8'), n)
        elif n.endswith('.meta'):
            check(n not in files and n[:-5] in changes and n[:-5] not in files,n)
        else:
            check(n in files or n+'.meta' in changes,n)
        shutil.copyfile(JOIN/'overlay'/n,dest)
    files.update(changes)
    check(inputs(case)==files,'Assembled source differs outside approved changes')
    build.full.source(project)
    (case/'inputs.sha256').write_bytes(package.RELEASE.manifest(files))
    shutil.copyfile(JOIN/'SHA256SUMS',case/'polish.sha256')
    check(digest(case/'polish.sha256')==approved,'Changed overlay manifest')
    print('Inputs:',len(files),digest(case/'inputs.sha256'),flush=True)


def validate(case,approved):
    build.ready(case)
    check(digest(case/'polish.sha256')==approved and digest(case/'parent.sha256')==PIN and
          digest(case/'hub-candidate.sha256')==walk.PIN and digest(BASE/'raw.sha256')==RAW,'Locked manifest drift')
    changes = {n.removeprefix('overlay/'):v for n,v in rows(case/'polish.sha256').items()}
    check(town.ENTRY not in changes and digest(case/'Project'/town.ENTRY)==town.ENTRY_NEW,'Admission drift')
    check(inputs(case)==rows(case/'inputs.sha256')==rows(case/'parent.sha256')|changes,'Post-build input drift')
    build.full.player(case,scan)
    smoke.textures(case)
    walk.verify_atlas(case)
    # Reuse the three town UI labels, RaidBuildWire.Read IL and unchanged non-campaign checks.
    town.BASE = BASE
    town.validate_code(case)
    code = (output(case)/DLL).read_bytes()
    check(b'fightTheme\0' in code,'Missing battle selector')
    for label in battle.THEMES:
        check(label.encode('utf-16le') in code,'Missing battle UI: '+label)
    import shadercheck
    check(b'CombatSilhouette\0' in code, 'Missing character silhouette renderer')
    il = walk.il(output(case)/DLL)[0]
    digit_calls = {name:len(re.findall(rb'call(?:virt)?\s+instance void\s+\S+ArtDigits::'+name.encode()+rb'\(',il))
                   for name in ('Draw', 'Dispose')}
    check(all(digit_calls.values()), ('Missing ArtDigits calls',digit_calls))
    record = json.loads((case/'code.json').read_bytes())
    record['DnfPixel.Campaign.dll']['ArtDigits_calls'] = digit_calls
    (case/'code.json').write_text(json.dumps(record,indent=2),encoding='utf8')
    shader = shadercheck.verify(output(case)/'Campaign_Data')
    check('Shader error' not in (case/'offline.log').read_text('utf8', errors='replace'), 'Shader compiler error')
    (case/'shader.json').write_text(json.dumps(shader,indent=2), encoding='utf8')
    snapshot(case)
    evidence = {n:digest(case/n) for n in ('parent.sha256','polish.sha256','inputs.sha256','pkgs.sha256',
        'source.zip','raw.sha256','hub-candidate.sha256','offline.log','code.json','shader.json')}
    (case/'validated.json').write_text(json.dumps(evidence,indent=2),encoding='utf8')
    print('Validated',case,evidence['raw.sha256'],flush=True)


def handout(folder,label):
    battle.handout(folder,label)
    path = folder/'开始游戏.txt'
    text = path.read_text(encoding='utf-8-sig')
    text = text.replace('练习、终局与结算沿用原界面。', '练习和终局使用各自的界面。')
    text = text.replace('在南门按 Z 看路牌，用 ↑ ↓ 选「山道入口」，按 Z 出发。',
                        '在南门按 Z 看路牌。只有一条推荐路线时直接按 Z；有多条时用 ↑ ↓ 选「山道入口」，按 Z 出发。')
    text = text.replace('冒险册 → 远行指南','冒险册 → 远行与见闻 → 远行指南')
    text = text.replace('点右侧「技能 · 装配」','点「技能装配」或右侧的「技能 · 装配」')
    text = text.replace('在街上点「冒险册」查看各页。',
                        '在街上点「冒险册」，点左栏分组展开各页。任务手记可从左下角直接打开。')
    path.write_text(text,encoding='utf-8-sig')


def qa_check(case,native):
    check(native.resolve(strict=True)==native and native.parent==FILM and
          native.name.startswith('take-'),native)
    required = {'inputs.json','report.json','frames.tsv','game.log'}
    evidence = rows(native/'evidence.sha256')
    check(required<=evidence.keys(),'Missing capture evidence')
    for n,h in evidence.items():
        p = native/n
        check(p.resolve(strict=True)==p and p.is_relative_to(native) and digest(p)==h,n)
    info = json.loads((native/'inputs.json').read_bytes())
    report = json.loads((native/'report.json').read_bytes())
    raw = rows(case/'raw.sha256')
    check(info['source']==case.name and info['raw']==digest(case/'raw.sha256') and info['dll']==raw[DLL],
          'Wrong capture source')
    check(report['exit']==0 and report['themes']==[0,1,2],'Missing a battle theme or bad exit')
    identity = info['identity'].encode()
    original = build.PRODUCT.encode()
    check(len(identity)==len(original) and identity!=original,'QA product was not isolated')
    player = native/'Player'
    files = {n:h for n,h in raw.items() if 'DoNotShip' not in n}
    check({p.relative_to(player).as_posix() for p in player.rglob('*') if p.is_file()}==files.keys(),player)
    for n,h in files.items():
        p = player/n
        check(p.resolve()==p,p)
        if n in ('Campaign_Data/globalgamemanagers','Campaign_Data/app.info'):
            data = (output(case)/n).read_bytes()
            check(data.count(original)==1 and p.read_bytes()==data.replace(original,identity),n)
        elif n==DLL:
            check(digest(p)==info['qa_dll']!=h,'Untracked capture driver')
        else:
            check(digest(p)==h,n)
    log = (native/'game.log').read_text(encoding='utf8',errors='replace')
    check(all(s in log for s in ('Direct3D 11','M4 campaign ready:')) and
          'Exception' not in log and 'ERROR' not in log,'Capture log')
    check('CombatSilhouette shader unavailable' not in log and 'Shader error' not in log, 'Player shader fallback')
    for n in (*required,'evidence.sha256'):
        shutil.copyfile(native/n,case/('qa-'+n))
    record = dict(log='qa-game.log',sha=evidence['game.log'],raw=info['raw'],capture=native.name,
                  evidence=digest(native/'evidence.sha256'),themes=report['themes'],dll=raw[DLL],qa_dll=info['qa_dll'])
    (case/'smoke.json').write_text(json.dumps(record,indent=2),encoding='utf8')
    print('D3D11 QA files matched except isolated name and capture driver:',native,len(files),flush=True)


def publish(case,approved,qa):
    proof = HERE/'proof'/case.name
    check(not proof.exists(),'Already published')
    evidence = json.loads((case/'validated.json').read_bytes())
    check(all(digest(case/n)==h for n,h in evidence.items()),'Validation changed')
    restored = json.loads((case/'restored.json').read_bytes())
    check(restored['archive']==evidence['source.zip'] and restored['project']==evidence['inputs.sha256'] and
          restored['pkgs']==town.PACKAGE_FILES and restored['packages']==19,'Source restoration mismatch')
    check(digest(case/'polish.sha256')==approved and digest(case/'parent.sha256')==PIN,'Wrong revision')
    check(inputs(case)==rows(case/'inputs.sha256'),'Inputs changed since verification')
    qa_check(case,qa.resolve())
    before = set(case.glob('pack-*'))
    package.handout = handout
    package.pack(case,LABEL,True)
    stage, = set(case.glob('pack-*'))-before
    proof.mkdir(parents=True)
    for name in ('release.json','Player.sha256','verification.json'):
        shutil.copyfile(stage/name,proof/name)
    for name in ('validated.json','code.json','shader.json','smoke.json','polish.sha256','inputs.sha256','raw.sha256',
                 'restored.json','qa-evidence.sha256'):
        shutil.copyfile(case/name,proof/name)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('prepare','inspect','build','verify','restore','publish'))
    cli.add_argument('run')
    cli.add_argument('--approved',help='SHA-256 of frozen PolishJoin/SHA256SUMS')
    cli.add_argument('--qa',type=Path,help='Accepted real capture directory')
    args = cli.parse_args()
    check(re.fullmatch(r'run-polish[0-9]+',args.run),args.run)
    case = OUT/args.run
    check(case.resolve()==case,case)
    if args.action=='prepare':
        prepare(case)
    elif args.action=='inspect':
        inspect(args.approved)
    elif args.action=='build':
        assemble(case,args.approved)
        walk.compile_player(case)
        print('raw.sha256', digest(case/'raw.sha256'), flush=True)
        validate(case,args.approved)
    elif args.action=='verify':
        validate(case,args.approved)
    elif args.action=='restore':
        restore(case)
    elif args.action=='publish':
        check(args.qa,'Accepted capture directory required')
        publish(case,args.approved,args.qa)


if __name__=='__main__':
    main()
