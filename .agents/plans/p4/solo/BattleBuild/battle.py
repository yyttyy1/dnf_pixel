"""Isolated Win64 sword battle preview. Python 3.12+, Pillow; never starts the Player."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent/'TownBuild'))
import town
from town import build, check, digest, inputs, output, package, rows, scan, smoke, walk

BASE = build.TMP/'p4-townbuild/run-town02'
PIN = 'db7db0a47041fa2423bd307900cb2d959c6d806bf1f60e4bc58d07e7b57ba052'
RAW = '7ebfe8b5ccc3dce3808b92912c799cba1cf41ed261ae5e4c35b1244d4ea8d742'
DEPS = '3966d9c37c97b6305cc338d31fd51af40cec21ff45915bd8440b1ac81606dfbf'
OUT = build.TMP/'p4-battlebuild'
JOIN = HERE.parent/'BattleJoin'
LABEL = '战斗三案'
DLL = 'Campaign_Data/Managed/DnfPixel.Campaign.dll'
THEMES = ('熔金双仪','苔灯旅团','霓虹断层')


def prepare(case):
    check(not case.exists() and BASE.resolve(strict=True)==BASE,case)
    check(not (BASE/'Project/Temp/UnityLockfile').exists(),BASE)
    pins = {'inputs.sha256':PIN, 'packages.json':town.PKGS, 'raw.sha256':RAW,
            'pkgs.sha256':town.PACKAGE_FILES, 'hub-candidate.sha256':walk.PIN, 'deps.zip':DEPS}
    for name,h in pins.items():
        check(digest(BASE/name)==h,name)
    check(inputs(BASE)==rows(BASE/'inputs.sha256'),'Source differs from run-town02')
    print('Parent source verified:',PIN,flush=True)
    case.mkdir(parents=True)
    for name,h in pins.items():
        if name=='raw.sha256':
            continue
        dest = case/('parent.sha256' if name=='inputs.sha256' else name)
        shutil.copyfile(BASE/name,dest)
        check(digest(dest)==h,dest)
    project = case/'Project'
    for d in ('Assets','ProjectSettings','Config','Tools','Packages'):
        shutil.copytree(BASE/'Project'/d,project/d)
    check(inputs(case)==rows(case/'parent.sha256'),'Source copy mismatch')
    build.full.source(project)
    dependencies(case)
    shutil.copytree(BASE/'Project/Library',project/'Library',ignore=shutil.ignore_patterns(
        'Bee','TempArtifacts','ilpp.pid','ArtifactDB-lock','SourceAssetDB-lock','LastBuild.buildreport',
        'PackageManager','ScriptAssemblies'))
    print('Ready for overlay:',case,flush=True)


def dependencies(case):
    check(digest(case/'pkgs.sha256')==town.PACKAGE_FILES and digest(case/'deps.zip')==DEPS,case)
    deps = rows(case/'pkgs.sha256')
    check(len(deps)==6443 and not (case/'pkgs').exists(),case)
    with zipfile.ZipFile(case/'deps.zip','r') as z:
        check(sorted(z.namelist())==sorted('pkgs/'+n for n in deps),'Dependency snapshot mismatch')
        z.extractall(case)
    verify_deps(case)


def verify_deps(case):
    check(digest(case/'pkgs.sha256')==town.PACKAGE_FILES,'Package manifest drift')
    deps = rows(case/'pkgs.sha256')
    root = case/'pkgs'
    check({p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}==deps.keys(),root)
    with ThreadPoolExecutor(max_workers=6) as pool:
        def verify(n):
            check(digest(root/n)==deps[n],n)
        list(pool.map(verify,deps))
    pkgdir = case/'Project/Packages'
    manifest = json.loads((pkgdir/'manifest.json').read_bytes())['dependencies']
    locked = json.loads((pkgdir/'packages-lock.json').read_bytes())['dependencies']
    check(len(manifest)==19 and manifest=={n:i['version'] for n,i in locked.items()},'Invalid package lock')
    for name,entry in locked.items():
        if entry['source']=='builtin':
            continue
        version = entry['version']
        check(entry['source']=='local' and version.startswith('file:../../pkgs/'),name)
        folder = (pkgdir/version[5:]).resolve(strict=True)
        check(folder.parent==root,folder)
        details = json.loads((folder/'package.json').read_bytes())
        check(name==details['name'] and folder.name==name+'@'+details['version'],name)
    print('Offline dependencies verified:',len(manifest),'packages,',len(deps),'files',flush=True)


def snapshot(case):
    # Keep the package paths relative to Project/Packages; no caches or local settings in the ZIP.
    archive = case/'source.zip'
    files = {'Project/'+n:h for n,h in rows(case/'inputs.sha256').items()}
    files.update({'pkgs/'+n:h for n,h in rows(case/'pkgs.sha256').items()})
    for name in ('inputs.sha256','packages.json','pkgs.sha256','parent.sha256','battle.sha256','hub-candidate.sha256'):
        files[name] = digest(case/name)
    if not archive.exists():
        check(digest(case/'deps.zip')==DEPS,'Dependency snapshot drift')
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
    verify_deps(dest)
    build.full.source(dest/'Project')
    report = dict(archive=digest(case/'source.zip'),project=digest(case/'inputs.sha256'),
                  pkgs=digest(case/'pkgs.sha256'),restored=dest.name,packages=19)
    (case/'restored.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('Restored source and package lock verified',report,flush=True)


def inspect(approved):
    listing = JOIN/'SHA256SUMS'
    check(listing.resolve(strict=True)==listing and digest(listing)==approved,'Unapproved battle revision')
    changes = {}
    for path in (JOIN/'overlay').rglob('*'):
        check(path.resolve()==path and not path.is_junction() and not path.is_symlink(),path)
        if path.is_file():
            n = path.relative_to(JOIN/'overlay').as_posix()
            check(re.fullmatch(r'Assets/Campaign/Runtime/(?:[\w-]+/)*[\w.-]+\.cs(?:\.meta)?',n),n)
            changes[n] = digest(path)
    expected = {'overlay/'+n:sha for n,sha in changes.items()}
    check(changes and rows(listing)==expected and len(listing.read_text('utf8').splitlines())==len(changes),listing)
    check(digest(BASE/'inputs.sha256')==PIN and town.ENTRY not in changes,'Parent or admission drift')
    parent = rows(BASE/'inputs.sha256')
    check(rows(JOIN/'base.sha256')=={n:parent[n] for n in changes if n in parent},'BattleJoin parent differs')
    print('Battle overlay verified:',len(changes),approved,flush=True)
    return changes


def assemble(case,approved):
    project = case/'Project'
    changes = inspect(approved)
    check(digest(case/'parent.sha256')==PIN and digest(case/'packages.json')==town.PKGS,'Parent drift')
    check((project/'Library').is_dir() and not any((case/name).exists() for name in
          ('inputs.sha256','Project/Builds','Project/Temp/UnityLockfile','offline.log')),case)
    files = rows(case/'parent.sha256')
    verify_deps(case)
    for n in changes:
        dest = project/n
        check(dest.resolve()==dest and dest.parent.is_dir(),dest)
        if n.endswith('.meta'):
            check(n not in files and n[:-5] in changes and n[:-5] not in files,n)
        else:
            check(n in files or n+'.meta' in changes,n)
        shutil.copyfile(JOIN/'overlay'/n,dest)
    files.update(changes)
    check(inputs(case)==files,'Assembled source differs outside approved changes')
    build.full.source(project)
    (case/'inputs.sha256').write_bytes(package.RELEASE.manifest(files))
    shutil.copyfile(JOIN/'SHA256SUMS',case/'battle.sha256')
    check(digest(case/'battle.sha256')==approved,'Changed overlay manifest')
    print('Inputs:',len(files),digest(case/'inputs.sha256'),flush=True)


def validate(case,approved):
    build.ready(case)
    check(digest(case/'battle.sha256')==approved and digest(case/'parent.sha256')==PIN and
          digest(case/'hub-candidate.sha256')==walk.PIN and digest(BASE/'raw.sha256')==RAW,'Locked manifest drift')
    changes = {n.removeprefix('overlay/'):v for n,v in rows(case/'battle.sha256').items()}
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
    for label in THEMES:
        check(label.encode('utf-16le') in code,'Missing battle UI: '+label)
    snapshot(case)
    evidence = {n:digest(case/n) for n in ('parent.sha256','battle.sha256','inputs.sha256','pkgs.sha256',
        'source.zip','raw.sha256','hub-candidate.sha256','offline.log','code.json')}
    (case/'validated.json').write_text(json.dumps(evidence,indent=2),encoding='utf8')
    print('Validated',case,evidence['raw.sha256'],flush=True)


def handout(folder,label):
    town.handout(folder,label)
    path = folder/'开始游戏.txt'
    text = path.read_text(encoding='utf-8-sig')
    check(text.count('试试三套界面')==1,path)
    intro = '''切换战斗界面
  在剑士章节战斗或回响关中，点右上角的 A、B、C 即可切换：
  A「熔金双仪」是默认界面，B「苔灯旅团」，C「霓虹断层」。
  鼠标移到技能上查看说明。点右上角「暂停」或按暂停键可暂停战斗。
  选择只在本次游戏中保留，与城镇界面互不影响。练习、终局与结算沿用原界面。
  新档可按下文「第一次出门」进入首战。

切换城镇界面'''
    path.write_text(text.replace('试试三套界面',intro),encoding='utf-8-sig')
    with (folder/'玩法说明.txt').open('a',encoding='utf8') as f:
        f.write('进入剑士章节战斗或回响关后，点右上角 A、B、C 切换三套战斗界面。\n')


def qa_check(case,native):
    check(native.resolve(strict=True)==native and native.parent==build.TMP/'p4-battlefilm' and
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
    check(digest(case/'battle.sha256')==approved and digest(case/'parent.sha256')==PIN,'Wrong revision')
    check(inputs(case)==rows(case/'inputs.sha256'),'Inputs changed since verification')
    qa_check(case,qa.resolve())
    before = set(case.glob('pack-*'))
    package.handout = handout
    package.pack(case,LABEL,True)
    stage, = set(case.glob('pack-*'))-before
    proof.mkdir(parents=True)
    for name in ('release.json','Player.sha256','verification.json'):
        shutil.copyfile(stage/name,proof/name)
    for name in ('validated.json','code.json','smoke.json','battle.sha256','inputs.sha256','raw.sha256',
                 'restored.json','qa-evidence.sha256'):
        shutil.copyfile(case/name,proof/name)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('prepare','inspect','build','verify','restore','publish'))
    cli.add_argument('run')
    cli.add_argument('--approved',help='SHA-256 of frozen BattleJoin/SHA256SUMS')
    cli.add_argument('--qa',type=Path,help='Accepted real capture directory')
    args = cli.parse_args()
    check(re.fullmatch(r'run-battle[0-9]+',args.run),args.run)
    case = OUT/args.run
    check(case.resolve()==case,case)
    if args.action=='prepare':
        prepare(case)
    elif args.action=='inspect':
        inspect(args.approved)
    elif args.action=='build':
        assemble(case,args.approved)
        walk.compile_player(case)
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
