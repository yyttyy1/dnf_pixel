"""Validated rebuild. All temporary writes are inside this package."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

sys.dont_write_bytecode = True
from assemble import assemble
from merge import HERE, M4, ROOT, index, put, read, require, rows


def module(name):
    spec = spec_from_file_location(name, M4 / name / 'verify.py')
    source = module_from_spec(spec)
    spec.loader.exec_module(source)
    return source


def audit_data(out):
    def config(name):
        return rows(out / f'Config/{name}.csv')

    def plan(name):
        return rows(out / f'Planning/{name}.csv')

    t = {name: index(config(name), key) for name, key in {
        'Slot': 'Slot', 'FirstClear': 'NodeId', 'Ascension': 'Id', 'Item': 'Id', 'Recipe': 'Id',
        'Modifier': 'Id', 'Preset': 'Id', 'WorldInteractable': 'Id'}.items()}
    equipment = module('equipment')
    regions = module('regions')
    t.update(Levels=config('CharacterProgression'), Routes=plan('RouteC1'),
             World=t.pop('WorldInteractable'), Nodes=index(plan('Node'), 'NodeId'),
             Rewards=index(plan('ExperienceLedger'), 'RewardId'), Regions=index(plan('Region'), 'Chapter'),
             Random=[r for r in config('DropTable') if r['Guarantee'] == '0'],
             Enhance=config('Enhancement'), Comparison=index(plan('Comparison'), 'Before'),
             Capacity=equipment.load()['Capacity'])
    economy = equipment.audit(t)
    # Use the actual merged thresholds. Check the upstream graph and XP directly;
    # the milestone check is tracked separately because Lv90 features are pending.
    thresholds = list(accumulate((int(r['ExpToNext']) for r in t['Levels'][:-1]), initial=0))
    regions.check_graph(t['Regions'], t['Nodes'], index(plan('EnemyPlan'), 'Id'), t['Rewards'], thresholds)
    replay = regions.replay(t['Routes'], t['Nodes'], t['Rewards'], thresholds, None)
    summary = {k: replay[k] for k in ('routes', 'noHidden', 'requiredXP', 'optionalXP', 'preC3BossXP', 'skyfallThreshold')}
    summary['emptyMilestones'] = [i for i in range(10, 91, 10) if not t['Levels'][i-1]['Unlocks']]
    summary['chapters'] = {f'C{i}': sum(int(r['XP']) for k, r in t['Rewards'].items()
                                       if k.startswith(f'c{i}_') and r['Required'] == '1') for i in range(1, 5)}
    # Sample both with and without optional rewards. Never use the reference key as an unlock condition.
    crossings = {}
    for p in plan('SkillPlan'):
        threshold = thresholds[int(p['Level']) - 1]
        counts = Counter()
        for mask in range(16):
            xp = 0
            keys = [r['RewardId'] for r in sorted(t['Routes'], key=lambda r: int(r['Step'])) if r['Route'] == 'standard']
            if mask & 1:
                keys.insert(7, 'c1_h01_lamplighter')
            for chapter in range(2, 5):
                for node in ('01', '02', 'A', '03', '04'):
                    row = t['Nodes'][f'C{chapter}-{node}']
                    keys.extend(row['RewardIds'].split('|'))
                    if row['Side'] and mask & (1 << (chapter - 1)):
                        keys.append(t['Nodes'][row['Side']]['RewardIds'])
            for key in keys:
                xp += int(t['Rewards'][key]['XP'])
                if xp >= threshold:
                    require(mask or key == p['NoHiddenRewardId'], 'SkillPlan no-hidden key mismatch')
                    counts[key] += 1
                    break
        require(sum(counts.values()) == 16, 'Skill threshold unreachable')
        crossings[p['SkillId']] = dict(level=int(p['Level']), xp=threshold, standardAAA_16HiddenMasks=counts)
    milestones = economy['examples']['standard']['milestones']
    bag = max(r['maxBag'] for r in economy['examples'].values())
    return dict(xp=summary, skillCrossings=crossings,
                unlockActions=Counter(r['Action'] for r in plan('UnlockReview')),
                economy=dict(routes=economy['routes'], presets=len(t['Preset']), guaranteedInstances=economy['examples']['standard']['instances'],
                             capacityCurrent=economy['capacityCurrent'], capacityTest=economy['capacityDraft'],
                             peakBag=bag, crafted=economy['craftedOnStandard'], firstBoss=milestones[0]))


def run(*args, expect=(0,)):
    proc = subprocess.run(['node', *args], encoding='utf8', capture_output=True, cwd=HERE)
    require(proc.returncode in expect, f'Expected exit {expect}, got {proc.returncode}: {proc.stderr or proc.stdout[:500]}')
    return proc


def reject(out):
    cases = [
        ('Config/CharacterProgression', '10,500,', '10,0,', 'ExpToNext'),
        ('Config/CharacterProgression', 'equipment.bracelet|', 'equipment.necklace|equipment.bracelet|', 'equipment.necklace'),
        ('Config/CharacterProgression', 'equipment.belt', 'equipment.missing', 'equipment.belt'),
        ('Config/CharacterProgression', 'equipment.earring', 'feature.endgame_trial', 'equipment.earring'),
        ('Config/CharacterProgression', 'skill.swordsman_parry', 'skill.unknown', 'swordsman_parry'),
        ('Config/CharacterProgression', 'recipe.forge_steel', 'recipe.forge_steel|feature.typo', 'feature.typo'),
        ('Config/Recipe', 'forge_steel,rail_shoulders,', 'forge_steel,gatebreaker_edge,', 'forge_steel'),
        ('Config/Recipe', 'rail_copper:3,0,recipe.forge_steel', 'rail_copper:2,0,recipe.forge_steel', 'forge_steel'),
        ('Config/Recipe', 'gate_shard:1', 'gate_shard:2', 'gatebreaker_edge'),
        ('Config/FirstClear', 'gate_shard:1|tower_seal', 'gate_shard:2|tower_seal', 'C1-04'),
        ('Config/FirstClear', 'recipe.signal_belt', 'recipe.forge_steel', 'recipe.forge_steel'),
        ('Config/FirstClear', 'recipe.signal_belt', '', 'signal_belt'),
        ('Config/FirstClear', 'c1_c04_boss', 'c1_q04_tower_briefing', 'C1-04'),
        ('Config/Preset', 'chase,追斩游击,tempered_blade', 'chase,追斩游击,watch_charm', 'chase/weapon'),
        ('Planning/Node', 'C2-02,,c2_c01_clear', 'C2-99,,c2_c01_clear', 'C2-99'),
        ('Planning/RouteC1', 'bridge,sentry_route,3,claim:route_survey,c1_c02_clear,backfill', 'bridge,sentry_route,3,claim:route_survey,c1_c02_clear,direct', 'bridge/3'),
    ]
    products = [out / p for p in ('prototype/data/config.json', 'prototype/data/config.js', 'Assets/Data/CombatConfig.json')]
    original = [p.read_bytes() for p in products]
    passed = []
    for table, old, new, reason in cases:
        path = out / f'{table}.csv'
        text = read(path)
        require(text.count(old) == 1, f'Fixture drift: {old}')
        try:
            put(path, text.replace(old, new))
            result = run(out / 'Tools/export-config.mjs', expect=(1,))
            require(reason in result.stderr, f'{table} wanted {reason}: {result.stderr}')
            require(original == [p.read_bytes() for p in products], 'Outputs changed on invalid data')
            passed.append(dict(table=table, before=old, after=new, error=result.stderr.strip()))
        finally:
            put(path, text)
    return passed


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--write', action='store_true', help='publish verified candidate locally')
    args = cli.parse_args()
    with TemporaryDirectory(dir=HERE, prefix='stage-') as temp:
        stage = Path(temp)
        out = stage / 'candidate'
        assemble(out)
        exporter = out / 'Tools/export-config.mjs'
        base = run(ROOT / 'Tools/export-config.mjs', '--check')
        checked = run(exporter, '--check')
        exported = run(exporter)
        data = audit_data(out)
        strict = run(HERE / 'audit.mjs', out, '--strict', expect=(0, 1))
        content = json.loads(strict.stdout)
        require(strict.returncode == int(bool(content['candidate']['errors'])), 'Strict audit returned unexpected exit')
        put(stage / 'content-report.json', strict.stdout)
        tests = reject(out)
        report = dict(baseCheck=base.stdout.strip(), candidateCheck=checked.stdout.strip(),
                      export=exported.stdout.strip(), exportsEqual=content['exportsEqual'], **data,
                      content={key: content[key]['codes'] for key in ('originalM3', 'originalCheckerOnM4', 'candidate')},
                      strictExit=strict.returncode, negativeTests=tests,
                      hashes={p.relative_to(out).as_posix(): sha256(p.read_bytes()).hexdigest()
                              for p in sorted(out.rglob('*')) if p.is_file()})
        put(stage / 'report.json', json.dumps(report, ensure_ascii=False, indent=2) + '\n')
        stale = [p for p in (HERE / 'candidate').rglob('*') if p.is_file() and not (stage / p.relative_to(HERE)).is_file()]
        require(not stale, f'Unreviewed extra outputs: {stale}')
        for src in sorted(stage.rglob('*')):
            if src.is_file():
                dest = HERE / src.relative_to(stage)
                if args.write:
                    put(dest, read(src))
                require(dest.is_file() and read(src) == read(dest), f'Stale candidate: {dest}')
        print(checked.stdout.strip())
        print(f"XP: {data['xp']['routes']} routes, economy: {data['economy']['routes']}, rejected: {len(tests)}")
        print('Strict content:', 'BLOCKED' if strict.returncode else 'PASS', content['candidate']['codes'],
              'Milestones pending:', data['xp']['emptyMilestones'])


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()
