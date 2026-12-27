"""Run the P96 offline balance lab. A new, disposable copy is created for every profile."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import tempfile

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
TMP = HERE.parents[3]/'tmp'
LAB = TMP/'p4-prep-p96'
BASE = TMP/'p4-j30'
J30 = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
P80 = 'db4641b2562f607413f7087ec723f81aa2d5ea8fb36f5a9462fdc80d6fcd24f0'
RUNTIME = Path('Assets/Campaign/Runtime')
BUILD = PREP.parent/'next/G08/check.py'
inputs = {}


def capture(file, expected=None, alias=None):
    data = file.read_bytes()
    code = sha256(data).hexdigest()
    if expected and expected != code:
        raise ValueError('Input changed: '+str(file))
    key = alias or file.relative_to(TMP.parent).as_posix()
    if inputs.setdefault(key, code) != code:
        raise ValueError('Input changed during run: '+key)
    return data


def stage(case, base, joined):
    alias = 'p80/' if joined else 'j30/'
    manifest = capture(base/'candidate.sha256', P80 if joined else J30,alias+'candidate.sha256')
    for line in manifest.decode().splitlines():
        fingerprint, rel = line.split('  ', 1)
        if rel == 'Assets/Data/Campaign.json' or rel.endswith('.cs') and rel.startswith((RUNTIME.as_posix()+'/', 'Assets/Scripts/Characters/')):
            dst = case/rel
            if not dst.resolve().is_relative_to(case):
                raise ValueError(rel)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(capture(base/'Project'/rel, fingerprint,alias+'Project/'+rel))
    for pack in (('P94','P99','P95') if joined else ('P39','P94','P99','P95')):
        root = PREP/pack
        for path in sorted((root/'Runtime').glob('*.cs*')):
            capture(path)
        # HUD glue in the same scripts may advance independently; pin the wired C# below.
        with (case/'wires.sha256').open('a', encoding='utf8') as log:
            log.write(sha256((root/'wire.py').read_bytes()).hexdigest()+f'  {pack}/wire.py\n')
        run_path(str(root/'wire.py'))['apply'](case, **({'with_hud':False} if pack=='P94' else {}))
    if not joined:
        observe(case)
    for source in sorted((case/'Assets').rglob('*.cs')):
        capture(source, alias='compiled/'+source.relative_to(case).as_posix())
    for name in ('Check.cs', 'skills.json'):
        (case/name).write_bytes((HERE/name).read_bytes())


def observe(case):
    # P41's drill has no P38/P40 HUD dependency. Reuse its one damage observer verbatim.
    hook = case/RUNTIME/'Combat/BattleSimulation.cs'
    source = hook.read_text('utf8')
    anchor = 'enemy.FlashMs = 320;'
    insert = 'rangeContact?.Invoke(enemy, damage, detail);'
    if source.count(anchor) != 1 or insert in source or insert not in capture(PREP/'P41/wire.py').decode():
        raise ValueError('P41 observer conflict')
    hook.write_bytes(source.replace(anchor, anchor+'\n            '+insert).encode())
    (case/'Assets/RangeDrill.cs').write_bytes(capture(PREP/'P41/Runtime/RangeDrill.cs'))


def audit(reports):
    def rows(name):
        return list(csv.DictReader(reports[name].decode().splitlines()))
    drill, timed, coverage = rows('ranges.csv'), rows('sustain.csv'), rows('coverage.csv')
    if (len(drill),len(timed),len(coverage)) != (240,80,32):
        raise ValueError('Incomplete matrix')
    summary = []
    for profile in ('original','light'):
        for mode in ('Relay','Cross','Escort'):
            group = [r for r in drill if r['mana']==profile and r['mode']==mode]
            totals = []
            for plan in ('none','threeThenStop','mash','respond'):
                sample = [r for r in group if r['plan']==plan]
                passes = sum(r['passed']=='True' for r in sample)
                if len(sample)!=10 or (plan=='respond' and passes!=10) or (plan!='respond' and mode!='Relay' and passes):
                    raise ValueError(f'Unexpected drill {profile} {mode} {plan}')
                totals.append(f'{plan}={passes}/{len(sample)}')
            summary.append(f'{profile} {mode} '+', '.join(totals))
    for r in timed:
        if r['mana']!='light':
            continue
        if int(r['slotLowMp']) or (r['seconds']=='60' and int(r['renewals'])!=15):
            raise ValueError('Missed slot or renewal in the light rotation')
        if r['deer']!='True':
            continue
        pair, = (p for p in timed if p['deer']=='False' and all(p[k]==r[k] for k in ('mana','gear','set','seconds')))
        n = 1 if r['seconds']=='10' else 3
        if (any(r[k]!=pair[k] for k in ('gearPetHits','combos','rally','renewals','rail','latch','gap'))
                or float(r['damage'])-float(pair['damage'])!=64*n or int(r['spent'])-int(pair['spent'])!=16*n):
            raise ValueError('Deer changed unrelated procs: '+str(r))
    summary.append('PASS 20 light policy pairs: deer adds 64 damage / 16 MP per completed cast; unchanged pet triggers and rally')
    return ('\n'.join(summary)+'\n').encode()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, default=BASE, help='Pinned J30 or P80 directory with manifest and Project/')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    LAB.mkdir(exist_ok=True)
    if LAB.resolve() != LAB:
        raise ValueError('Unexpected lab path')
    run = Path(tempfile.mkdtemp(prefix='run-',dir=LAB))
    print(run, flush=True)
    capture(BUILD)
    joined = sha256((args.source/'candidate.sha256').read_bytes()).hexdigest()==P80
    if joined and args.record:
        raise ValueError('The integrated P80 run only compares to the J30 baseline')
    reports = {}
    for policy in ('original','light'):
        case = run/policy/'Project'
        case.mkdir(parents=True)
        stage(case, args.source.resolve(),joined)
        if policy == 'light':
            # Only ManaRules uses the policy symbol. Compile this copy only, preserving the product default.
            rules = case/RUNTIME/'Combat/ManaRules.cs'
            if any(p != rules and b'P94_LIGHT' in p.read_bytes() for p in (case/'Assets').rglob('*.cs')):
                raise ValueError('Expected P94 policy in one file')
            rules.write_bytes(b'#define P94_LIGHT\n'+rules.read_bytes())
        run_path(str(BUILD))['compile_and_run'](case)
        for key in ('run.log','ranges.csv','sustain.csv','coverage.csv'):
            data = (case/key).read_bytes().replace(b'\r\n',b'\n')
            if key in reports and key.endswith('.csv'):
                heading, data = data.split(b'\n',1)
                if not reports[key].startswith(heading+b'\n'):
                    raise ValueError('Headers differ')
            reports[key] = reports.get(key,b'') + data
    reports['checks.txt'] = reports.pop('run.log') + audit(reports)
    reports['inputs.sha256'] = ''.join(f'{h}  {name}\n' for name,h in sorted(inputs.items())).encode()
    if joined:
        (run/'inputs.sha256').write_bytes(reports['inputs.sha256'])
        for name,data in reports.items():
            if name!='inputs.sha256' and (HERE/name).read_bytes()!=data:
                raise ValueError('P80 vs J30 mismatch: '+name)
        print('P96 on P80 PASS',sha256(reports['inputs.sha256']).hexdigest())
        return
    ours = {name:(HERE/name).read_bytes() for name in ('skills.json','check.py','Check.cs')}
    reports['evidence.sha256'] = ''.join(f'{sha256(data).hexdigest()}  {name}\n' for name,data in sorted((ours|reports).items())).encode()
    for name, data in reports.items():
        if args.record:
            (HERE/name).write_bytes(data)
        elif (HERE/name).read_bytes() != data:
            raise ValueError('Evidence changed: '+name)
    print('P96 PASS',sha256(reports['evidence.sha256']).hexdigest())


if __name__ == '__main__':
    main()
