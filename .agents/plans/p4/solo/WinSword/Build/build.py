"""Assemble the standalone sword build from a frozen five-directory candidate. Python 3.12+."""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor

import full

HERE = Path(__file__).resolve().parent
SWORD = HERE.parent
PLAYER = SWORD.parent / 'Player'
TMP = HERE.parents[4] / 'tmp'
OUT = TMP / 'p4-win-sword'
PIN = 'a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78'
COMPANY = 'DuskBell'
PRODUCT = 'SwordJourney'


def load(script):
    spec = importlib.util.spec_from_file_location(script.stem, script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


worker = load(PLAYER / 'run.py')
check, digest = worker.check, worker.digest


def preload(case, lock):
    deps = json.loads(lock.read_bytes())['dependencies']
    pins = {}
    for name, entry in deps.items():
        if name.startswith('com.unity.2d.') or name in {'com.unity.feature.2d', 'com.unity.collections',
                'com.unity.burst', 'com.unity.mathematics', 'com.unity.modules.tilemap'}:
            continue
        version = entry['version']
        if entry['source'] == 'builtin':
            pins[name] = version
            continue
        check(entry['source'] == 'registry' and name.startswith('com.unity.'), name)
        cache = worker.CACHE / (name+'@'+version)
        check(cache.resolve() == cache and cache.parent == worker.CACHE and cache.is_dir(), cache)
        files = []
        dest = case/'pkgs'/cache.name
        dest.mkdir(parents=True)
        for p in cache.rglob('*'):
            check(not p.is_symlink() and not p.is_junction(), p)
            target = dest/p.relative_to(cache)
            if p.is_dir():
                target.mkdir(parents=True,exist_ok=True)
            else:
                files.append((p,target))
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(lambda pair: shutil.copyfile(*pair), files))
        pkg = json.loads((dest/'package.json').read_bytes())
        check((pkg['name'],pkg['version']) == (name,version), cache)
        pins[name] = 'file:../../pkgs/'+cache.name
    for name in pins:
        missing = set(deps[name]['dependencies']) - pins.keys()
        check(not missing, (name,missing))
    (case/'packages.json').write_text(json.dumps({'lock':digest(lock),'dependencies':pins},indent=2),encoding='utf8')
    print('Offline dependencies:',len(pins),flush=True)


def new_case():
    check(OUT.resolve() == OUT, OUT)
    OUT.mkdir(exist_ok=True,parents=True)
    case = Path(tempfile.mkdtemp(prefix='run-',dir=OUT))
    print(case,flush=True)
    return case


def prepare(source, pin, warmed=None):
    check(OUT.resolve() == OUT and source.resolve() == source and source.is_relative_to(TMP), source)
    check(pin != PIN and source.parent == TMP/'p4-ui-hub' and source.name.startswith('sword-'),
          'The base build is internal only. Supply the full Hub + TownSwitch candidate.')
    report = json.loads((source/'report.json').read_bytes())
    check(report['source'] == PIN and report['candidate'] == pin and report['complete'] is True and
          report['missing'] == [] and report['offline'] and report['rollback'], 'Full candidate evidence missing')
    check(set(report['styles']) == {'Spring','Harbor','Snow','Lantern'} and
          set(report['packages']) == {'Route','Journal','Result','Items','Character','Economy','Ledger',
                                     'Mail','Auction','Shop','Salvage','AuctionView','Trade','Hub'}, 'Incomplete Hub')
    check(digest(source/'entry.sha256') == report['entry'] == digest(source/report['rollback']/'candidate.sha256'),
          'Entry rollback differs')
    input_files = {name:sha for sha,name in (line.split('  ',1) for line in
                   (source/'inputs.sha256').read_text(encoding='utf8').splitlines())}
    for name,sha in input_files.items():
        path = HERE.parents[2]/name
        check(path.resolve() == path and path.is_relative_to(HERE.parents[2]) and digest(path) == sha, name)
    print('Hub inputs verified:',len(input_files),flush=True)
    full.source(source/'Project')
    case = OUT/warmed if warmed else new_case()
    check(case.resolve(strict=True) == case and case.parent == OUT and case.name.startswith('run-'),case)
    project = case / 'Project'
    check(not project.exists(),project)
    lock = source/'Project/Packages/packages-lock.json'
    if not warmed:
        preload(case,lock)
    cached = json.loads((case/'packages.json').read_bytes())
    check(cached['lock'] == digest(lock) and len(cached['dependencies']) == 19, 'Wrong offline cache')
    worker.SRC, worker.PIN = source / 'Project', pin
    original = worker.verify(worker.SRC)
    check(len(original) == report['files'], 'Unexpected candidate size')
    def copy_source(name):
        dest = project / name
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(worker.SRC/name,dest)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(copy_source,original))
    worker.verify(project)
    entry = load(SWORD / 'Entry/entry.py')
    check(input_files['solo/WinSword/Entry/Entry.patch'] == entry.PIN,'Sword entry pin')
    for name in ('spring','harbor','snow','lantern'):
        actual = digest(project/f'Assets/Resources/TownV02/town_style_{name}.bytes')
        check(actual == input_files[f'ui/Town{name.title()}/town_base.png'], name)
    for name in ('report.json','inputs.sha256','candidate.sha256','guide.txt'):
        shutil.copyfile(source/name,case/('hub-'+name))
    full.source(project)
    (project/'Packages/manifest.json').write_text(json.dumps({'dependencies':cached['dependencies']},indent=2),encoding='utf8')
    settings = project/'ProjectSettings/ProjectSettings.asset'
    data = settings.read_bytes()
    for field,old,new in [('companyName','DefaultCompany',COMPANY), ('productName','Dusk Dojo',PRODUCT)]:
        before = f'{field}: {old}'.encode()
        check(data.count(before) == 1, settings)
        data = data.replace(before, f'{field}: {new}'.encode())
    settings.write_bytes(data)
    (case/'input.json').write_text(json.dumps({'source':source.relative_to(TMP).as_posix(),
        'pin':pin, 'entry':entry.PIN, 'company':COMPANY, 'product':PRODUCT},indent=2),encoding='utf8')
    return case


def manifest(base, path):
    with path.open('x',encoding='utf8',newline='\n') as f:
        for file in sorted(base.rglob('*')):
            if file.is_file():
                print(digest(file),file.relative_to(base).as_posix(),sep='  ',file=f)
    print(path.name, digest(path),flush=True)


def output(case):
    return case/'Project/Builds/Campaign'


def ready(case):
    log = (case/'offline.log').read_text(encoding='utf8',errors='replace')
    check('Build Finished, Result: Success.' in log and 'M4 player ready:' in log, case)
    check(log.count('M4 imported:') == 47, 'Sound validation not complete')
    check(not (case/'Project/Temp/UnityLockfile').exists(), 'Build still running')
    for file in ['Campaign.exe','UnityPlayer.dll','Campaign_Data/Managed/DnfPixel.Campaign.dll']:
        print(file, digest(output(case)/file),flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--source',type=Path,help='Full Hub + TownSwitch directory holding candidate.sha256 and Project')
    cli.add_argument('--pin',help='Expected SHA256 for the combined candidate manifest')
    cli.add_argument('--preload',action='store_true',help='Copy offline dependencies only into a fresh private run')
    cli.add_argument('--warmed',help='Reuse that run for a full candidate with exactly the same lockfile')
    cli.add_argument('--retry-start',help='Retry a prepared run after the editor failed before opening the project')
    args = cli.parse_args()
    if args.preload:
        preload(new_case(),TMP/'p4-j34/Project/Packages/packages-lock.json')
        raise SystemExit(0)
    if args.retry_start:
        case = OUT/args.retry_start
        check(case.resolve(strict=True) == case and case.parent == OUT and case.name.startswith('run-'),case)
        full.source(case/'Project')
        check(not (case/'Project/Library').exists() and not (case/'Project/Builds').exists(),case)
        log = case/'offline.log'
        check('IPC channel to LicensingClient doesn\'t exist; aborting' in log.read_text(encoding='utf8'),log)
        log.rename(case/('licensing-'+str(len(list(case.glob('licensing-*.log'))))+'.log'))
    else:
        if not args.source or not args.pin:
            cli.error('Full --source and --pin required')
        case = prepare(args.source.resolve(),args.pin,args.warmed)
        manifest(case/'Project', case/'inputs.sha256')
    worker.build(case,'offline')
    ready(case)
    manifest(output(case),case/'raw.sha256')
    full.player(case,load(PLAYER/'Atlas/scan.py'))
