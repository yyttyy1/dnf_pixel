"""Isolated Win64 preview of three town interfaces. Python 3.12+ and Pillow."""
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
sys.path.insert(0, str(HERE.parent / 'WalkBuild'))
import walk
from walk import build, check, digest, inputs, output, package, rows, scan, smoke

BASE = build.TMP / 'p4-walkbuild/run-walk01'
PIN = '528de53f65196aecd46318cf73f6b0f2fa50f3e34e351ab2574b4df9f7cd5a84'
PKGS = 'bfb3846eb385af8a5799833e1ddf2950beb6da919d6c6cb0edfa42e0aa4d05e6'
PACKAGE_FILES = 'a4f67e8ff17a7c7940f5ab0819058b5f97aef6fb4d2d208e6921570a9bf5c4f1'
RAW = 'cd9acb9409789633d085efb58418549385c9259a6d6f034cb787879de3a32d56'
OUT = build.TMP / 'p4-townbuild'
JOIN = HERE.parent / 'TownJoin'
LABEL = '界面三案预览'
ENTRY = 'Assets/Campaign/Runtime/Adventure/RaidBuildWire.cs'
ENTRY_OLD = 'f13e6b485af8396f72f57ba9f96cffd98b5c982103266a510c81cf8b6e578539'
ENTRY_NEW = 'd56f71a0e21f050b2f08d1629ef17e9055de439011835113f23edf4e4e230a19'
ENTRY_SCRIPT = 'b63943bf235baba15ddde318bb70733530288f2ec043e089924c0d9d6ba1d5c1'
ENTRY_PATCH = '86024db9dcbe4a34cde3515988137e119a0aa4593806bc557d2061af90e22f76'
ENTRY_RECORDS = ('admission.py','admission.patch','admission.sha256')
INITIAL = '9385d39df57bffd2739bffe5d34d8e9c510636e1c277216c0f52431edd80f6a0'


def prepare(case):
    check(not case.exists() and BASE.resolve(strict=True)==BASE,case)
    check(digest(BASE/'inputs.sha256')==PIN and digest(BASE/'packages.json')==PKGS and
          digest(BASE/'raw.sha256')==RAW and digest(BASE/'hub-candidate.sha256')==walk.PIN, 'Wrong parent')
    check(not (BASE/'Project/Temp/UnityLockfile').exists(),BASE)
    check(inputs(BASE)==rows(BASE/'inputs.sha256'),'Parent source differs from walk01 release')
    print('Walk01 parent verified',PIN,flush=True)
    case.mkdir(parents=True)
    for name in ('packages.json','hub-candidate.sha256'):
        shutil.copyfile(BASE/name,case/name)
    shutil.copyfile(BASE/'inputs.sha256',case/'parent.sha256')
    project = case/'Project'
    for name in ('Assets','ProjectSettings','Config','Tools','Packages'):
        shutil.copytree(BASE/'Project'/name,project/name)
    check(inputs(case)==rows(case/'parent.sha256'),'Copy mismatch')
    build.full.source(project)
    shutil.copytree(BASE/'pkgs',case/'pkgs')
    build.manifest(case/'pkgs',case/'pkgs.sha256')
    deps = rows(case/'pkgs.sha256')
    check(len(deps)==6443 and all(digest(BASE/'pkgs'/n)==sha for n,sha in deps.items()),'Offline dependency drift')
    print('Offline packages verified:',len(deps),flush=True)
    shutil.copytree(BASE/'Project/Library',project/'Library',ignore=shutil.ignore_patterns(
        'Bee','TempArtifacts','ilpp.pid','ArtifactDB-lock','SourceAssetDB-lock','LastBuild.buildreport',
        'PackageManager','ScriptAssemblies'))
    print('Ready for overlay',case,flush=True)


def inspect(approved):
    listing = JOIN/'SHA256SUMS'
    check(listing.resolve(strict=True)==listing and digest(listing)==approved, 'Unapproved town revision')
    changes = {}
    for path in (JOIN/'overlay').rglob('*'):
        check(path.resolve()==path and not path.is_junction() and not path.is_symlink(),path)
        if path.is_file():
            n = path.relative_to(JOIN/'overlay').as_posix()
            check(re.fullmatch(r'Assets/Campaign/Runtime/(?:[\w-]+/)*[\w.-]+\.cs(?:\.meta)?',n),n)
            changes[n] = digest(path)
    expected = {'overlay/'+n:sha for n,sha in changes.items()}
    check(changes and rows(listing)==expected and len(listing.read_text('utf8').splitlines())==len(changes),listing)
    parent = rows(BASE/'inputs.sha256')
    check(rows(JOIN/'base.sha256')=={n:parent[n] for n in changes if n in parent},'TownJoin parent differs')
    print('Town overlay verified:',len(changes),approved,flush=True)
    return changes


def admission(case,apply=False):
    if case.name=='run-town01':
        return {}
    if apply:
        source = HERE.parent/'TwinSummon'
        for n in ENTRY_RECORDS:
            shutil.copyfile(source/('delta.sha256' if n=='admission.sha256' else n),case/n)
    check(digest(case/'admission.py')==ENTRY_SCRIPT and digest(case/'admission.patch')==ENTRY_PATCH and
          rows(case/'admission.sha256')=={ENTRY:ENTRY_NEW},'Unapproved admission edit')
    script = build.load(case/'admission.py')
    raw = (BASE/'Project'/ENTRY).read_bytes()
    check(hashlib.sha256(raw).hexdigest()==ENTRY_OLD==script.SOURCE and script.KEY==ENTRY,ENTRY)
    revised = script.adapt(raw)
    check(hashlib.sha256(revised).hexdigest()==ENTRY_NEW and script.patch(raw)==(case/'admission.patch').read_bytes()
          and revised.count(b'\n')==raw.count(b'\n')+1 and revised.replace(script.LINE,b'')==raw,ENTRY)
    p = case/'Project'/ENTRY
    if apply:
        check(digest(p)==ENTRY_OLD and p.resolve()==p,p)
        p.write_bytes(revised)
    check(digest(p)==ENTRY_NEW,p)
    print('Independent one-line admission fix verified:',ENTRY_NEW,flush=True)
    return {ENTRY:ENTRY_NEW}


def assemble(case, approved):
    project = case/'Project'
    changes = inspect(approved)
    check(digest(case/'parent.sha256')==PIN and digest(case/'packages.json')==PKGS and
          digest(case/'pkgs.sha256')==PACKAGE_FILES,'Parent drift')
    check((project/'Library').is_dir() and not any((case/name).exists() for name in
          ('inputs.sha256','Project/Builds','Project/Temp/UnityLockfile','offline.log')),case)
    files = rows(case/'parent.sha256')
    check(ENTRY not in changes and (case.name=='run-town01')==(approved==INITIAL),'Wrong UI revision')
    for n in changes:
        p = project/n
        check(p.resolve()==p and p.parent.is_dir(),p)
        if n.endswith('.meta'):
            check(n not in files and n[:-5] in changes and n[:-5] not in files, n)
        else:
            check(n in files or n+'.meta' in changes,n)
        shutil.copyfile(JOIN/'overlay'/n,p)
    files.update(changes)
    files.update(admission(case,apply=True))
    check(inputs(case)==files,'Assembled source differs outside approved changes')
    build.full.source(project)
    (case/'inputs.sha256').write_bytes(package.RELEASE.manifest(files))
    shutil.copyfile(JOIN/'SHA256SUMS',case/'town.sha256')
    check(digest(case/'town.sha256')==approved,'Changed overlay manifest')
    print('Inputs:',len(files),digest(case/'inputs.sha256'),flush=True)


def cache_dependencies(case):
    check(digest(case/'pkgs.sha256')==PACKAGE_FILES,'Offline package set changed')
    bundle = case/'deps.zip'
    with zipfile.ZipFile(bundle,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        files = rows(case/'pkgs.sha256')
        def read(n):
            data = (case/'pkgs'/n).read_bytes()
            check(hashlib.sha256(data).hexdigest()==files[n],n)
            return n,data
        with ThreadPoolExecutor(max_workers=6) as pool:
            for n,data in pool.map(read,sorted(files)):
                z.writestr('pkgs/'+n,data)
    print('Cached dependency snapshot',bundle,digest(bundle),flush=True)


def snapshot(case):
    """A standalone source snapshot. Keep the relative file:../../pkgs/ package layout."""
    archive = case/'source.zip'
    files = {'Project/'+n:h for n,h in rows(case/'inputs.sha256').items()}
    files.update({'pkgs/'+n:h for n,h in rows(case/'pkgs.sha256').items()})
    for name in ('inputs.sha256','packages.json','pkgs.sha256','parent.sha256','town.sha256','hub-candidate.sha256'):
        files[name] = digest(case/name)
    if case.name!='run-town01':
        for n in ENTRY_RECORDS:
            files[n] = digest(case/n)
    if not archive.exists():
        if not (case/'deps.zip').exists():
            cache_dependencies(case)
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
    if case.name!='run-town01':
        admission(dest)
    pkgdir = dest/'Project/Packages'
    deps = json.loads((pkgdir/'manifest.json').read_bytes())['dependencies']
    locked = json.loads((pkgdir/'packages-lock.json').read_bytes())['dependencies']
    check(len(deps)==19 and deps=={n:i['version'] for n,i in locked.items()},'Invalid package lock')
    for name,entry in locked.items():
        if entry['source']=='builtin':
            continue
        version = entry['version']
        check(entry['source']=='local' and version.startswith('file:../../pkgs/'),name)
        folder = (pkgdir/version[5:]).resolve(strict=True)
        details = json.loads((folder/'package.json').read_bytes())
        check(folder.parent==dest/'pkgs' and name==details['name'] and
              folder.name==name+'@'+details['version'],name)
    with ThreadPoolExecutor(max_workers=6) as pool:
        def verify_file(item):
            n,h = item
            check(digest(dest/'pkgs'/n)==h,n)
        list(pool.map(verify_file,rows(case/'pkgs.sha256').items()))
    build.full.source(dest/'Project')
    report = dict(archive=digest(case/'source.zip'),project=digest(case/'inputs.sha256'),
                  pkgs=digest(case/'pkgs.sha256'),restored=dest.name,packages=len(deps))
    (case/'restored.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('Restored source & package lock verified',report,flush=True)


def validate_code(case):
    report = {}
    for dll in ('DnfPixel.Campaign.dll','DnfPixel.Characters.dll','Assembly-CSharp.dll'):
        n = 'Campaign_Data/Managed/'+dll
        old,new = output(BASE)/n,output(case)/n
        before,after = digest(old),digest(new)
        check(before==rows(BASE/'raw.sha256')[n] and after==rows(case/'raw.sha256')[n],dll)
        record = {'before':before,'after':after}
        if dll=='DnfPixel.Campaign.dll':
            check(before!=after,'Town assembly unchanged')
            code = new.read_bytes()
            for label in ('铜铃青釉','纸墨游记','绯红战徽'):
                check(label.encode('utf-16le') in code,'Missing town UI: '+label)
            if case.name!='run-town01':
                il = walk.il(new)[0]
                end = il.index(b'end of method RaidBuildWire::Read',il.index(b'end of method RaidBuildWire::Pack'))
                method = il[:end].rsplit(b'.method ',1)[1]
                check(b'Read(string wire)' in method and method.count(b'MarketBook::Start(')==1 and
                      method.count(b'GameProfile::market')==1 and method.index(b'EchoLedger::Bought') <
                      method.index(b'MarketBook::Start(') < method.index(b'GameProfile::market'),
                      'Missing compiled market round restoration')
                record['raid_build_wire_read_il'] = hashlib.sha256(method).hexdigest()
        elif before!=after:
            (previous,original),(current,updated) = walk.il(old),walk.il(new)
            check(previous==current,'Non-town production code changed: '+dll)
            record.update(il_relative_data_excluding_mvid=hashlib.sha256(current).hexdigest(),
                          data_rva_delta=updated-original)
        report[dll] = record
    (case/'code.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('Town labels compiled; other game assemblies unchanged in IL',flush=True)


def validate(case,approved):
    build.ready(case)
    check(digest(case/'town.sha256')==approved and digest(case/'parent.sha256')==PIN and
          digest(case/'hub-candidate.sha256')==walk.PIN and digest(BASE/'raw.sha256')==RAW,'Locked manifest drift')
    update = {n.removeprefix('overlay/'):v for n,v in rows(case/'town.sha256').items()}
    check(ENTRY not in update,'UI cannot modify the admission path')
    update.update(admission(case))
    check(inputs(case)==rows(case/'inputs.sha256')==rows(case/'parent.sha256')|update,'Post-build input drift')
    build.full.player(case,scan)
    smoke.textures(case)
    walk.verify_atlas(case)
    validate_code(case)
    snapshot(case)
    evidence = {n:digest(case/n) for n in ('parent.sha256','town.sha256','inputs.sha256','pkgs.sha256',
        'source.zip','raw.sha256','hub-candidate.sha256','offline.log','code.json')}
    if case.name!='run-town01':
        evidence.update({n:digest(case/n) for n in ENTRY_RECORDS})
    (case/'validated.json').write_text(json.dumps(evidence,indent=2),encoding='utf8')
    print('Validated',case,evidence['raw.sha256'],flush=True)


def qa_smoke(case,native):
    check(native.resolve(strict=True)==native and native.parent==build.TMP/'p4-towncapture',native)
    expected = rows(case/'raw.sha256')
    info = json.loads((native/'inputs.json').read_bytes())
    record = json.loads((native/'record.json').read_bytes())
    check(info['source']==case.name and info['raw']==digest(case/'raw.sha256') and
          all(record[k]==v for k,v in info.items()) and len(record['times'])>30,'Wrong capture')
    report = json.loads((native/'report.json').read_bytes())
    check(report['raw']==info['raw'] and report['identity']==info['identity'] and record['exit']==0,report)
    check({light+'-'+theme for light in ('day','night') for theme in 'ABC'} <= record['frames'].keys(),native)
    for n,h in rows(native/'evidence.sha256').items():
        p = native/n
        check(p.parent==native and p.resolve(strict=True)==p and digest(p)==h,n)
    check(re.fullmatch(r'QA[0-9a-f]{10}',info['identity']),'Unexpected test product')
    check(info['count']==len(expected) and info['dll']==expected['Campaign_Data/Managed/DnfPixel.Campaign.dll'],native)
    player = native/'Player'
    files = {n:h for n,h in expected.items() if 'DoNotShip' not in n}
    check({p.relative_to(player).as_posix() for p in player.rglob('*') if p.is_file()}==files.keys(),player)
    for n,h in files.items():
        p = player/n
        check(p.resolve()==p,p)
        if n in ('Campaign_Data/globalgamemanagers','Campaign_Data/app.info'):
            data = (output(case)/n).read_bytes()
            check(data.count(build.PRODUCT.encode())==1 and p.read_bytes()==data.replace(
                build.PRODUCT.encode(),info['identity'].encode()),n)
        else:
            check(digest(p)==h,n)
    log = native/'native.log'
    text = log.read_text(encoding='utf8',errors='replace')
    check(all(s in text for s in ('Direct3D 11','M4 campaign ready:','Town v02 ready:')) and
          'Exception' not in text and 'ERROR' not in text,log)
    for name in ('inputs.json','record.json','native.log','report.json','evidence.sha256'):
        shutil.copyfile(native/name,case/('qa-'+name))
    evidence = dict(log='qa-native.log',sha=digest(log),raw=info['raw'],record=digest(native/'record.json'),
                    frames=len(record['times']),capture=native.name,evidence=digest(native/'evidence.sha256'))
    (case/'smoke.json').write_text(json.dumps(evidence,indent=2),encoding='utf8')
    print('D3D11 capture matched',native,len(files),flush=True)


def handout(folder,label):
    original_handout(folder,label)
    path = folder/'开始游戏.txt'
    text = path.read_text(encoding='utf-8-sig')
    old = text[text.index('挑一套镇景'):text.index('第一次出门')]
    check('城镇风格' in old and '使用并返回' in old,path)
    new = '''试试三套界面
  在暮铃镇主街关闭其他菜单，点右上角的「换景」，打开「城镇风格」。
  在预览图下方点「铜铃青釉」「纸墨游记」或「绯红战徽」，再点「返回街上」或按 Esc。
  换成纸墨游记后，入口是右侧竖栏的「风格」；绯红战徽的「换景」在底部工具栏左端。
  随时可以再换。界面只在本次游戏中生效，重新启动后回到「铜铃青釉」。

挑一套镇景
  在「城镇风格」里点城景名或用左右键，比较暮铃原貌、樱花春庭、雾港水城、雪松炉街、灯火夜市。
  按 Z 或点「应用城景并返回」记住城景，本机所有剑士共用。「还原原貌」恢复默认城景。
  返回街上或按 Esc 取消城景预览，保留刚选的界面。换景保留任务、路线和修复进度。

'''
    path.write_text(text.replace(old,new),encoding='utf-8-sig')


original_handout = package.handout


def publish(case,approved,qa):
    check(case.name!='run-town01' and approved!=INITIAL and admission(case)=={ENTRY:ENTRY_NEW},'Preview 1 is retired')
    evidence = json.loads((case/'validated.json').read_bytes())
    check(all(digest(case/n)==h for n,h in evidence.items()),'Validation changed')
    restored = json.loads((case/'restored.json').read_bytes())
    check(restored['archive']==evidence['source.zip'] and restored['project']==evidence['inputs.sha256'] and
          restored['pkgs']==PACKAGE_FILES and restored['packages']==19,'Source restoration mismatch')
    check(digest(case/'town.sha256')==approved and digest(case/'parent.sha256')==PIN,'Wrong revision')
    qa_smoke(case,qa.resolve())
    before = set(case.glob('pack-*'))
    package.handout = handout
    package.pack(case,LABEL,True)
    stage, = set(case.glob('pack-*'))-before
    proof = HERE/'proof'/case.name
    proof.mkdir(parents=True)
    for name in ('release.json','Player.sha256','verification.json'):
        shutil.copyfile(stage/name,proof/name)
    for name in ('validated.json','code.json','smoke.json','town.sha256','inputs.sha256','raw.sha256','restored.json',
                 'admission.patch','admission.sha256'):
        shutil.copyfile(case/name,proof/name)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('prepare','cache','inspect','build','verify','restore','publish'))
    cli.add_argument('run')
    cli.add_argument('--approved',help='SHA-256 of frozen TownJoin/SHA256SUMS')
    cli.add_argument('--qa',type=Path,help='Accepted real TownCapture run directory')
    args = cli.parse_args()
    check(re.fullmatch(r'run-town[0-9]+',args.run),args.run)
    case = OUT / args.run
    check(case.resolve()==case,case)
    if args.action=='prepare':
        prepare(case)
    elif args.action=='cache':
        cache_dependencies(case)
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
