"""Compare room curves on exported, disposable copies; stop after the 16th room."""
import csv
from io import StringIO
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
journey = runpy.run_path(str(M4 / 'journey/verify.py'))
read, rows, expect = (journey[k] for k in ['read', 'rows', 'expect'])
adapt = runpy.run_path(str(M4 / 'mine-balance/verify.py'))['adapt']


def table(data):
    out = StringIO()
    writer = csv.DictWriter(out, fieldnames=list(data[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(data)
    return out.getvalue()


def drivers(tree):
    (tree / 'Measures.cs').write_bytes((HERE/'Measures.cs').read_bytes())
    adapt(tree, 'Run.ps1', ("-ne 'journey'", "-ne 'balance-encounters'"),
          ('    Get-Item -LiteralPath "$PSScriptRoot/Tests/TrialInputs.cs"',
           '    Get-Item -LiteralPath "$PSScriptRoot/Tests/TrialInputs.cs", "$PSScriptRoot/Measures.cs"'))
    adapt(tree, 'BattlePilot.cs',
          ('Next(BattleSimulation b, int tick)', 'Next(BattleSimulation b, int tick, string focus = null)'),
          ('var e = live.FirstOrDefault(x =>', 'var e = live.FirstOrDefault(x => x.InstanceId == focus)\n            ?? live.FirstOrDefault(x =>'))
    adapt(tree, 'Trace.cs', ('        internal void Observe(CombatEvent e)\n        {', '''        internal readonly Measures measure = new();
        internal void Observe(CombatEvent e)
        {
            measure.See(Tick, e);'''))
    adapt(tree, 'Journey.cs',
          ('                int level = P.level, startXp = XP;', '''                if (!lower && reference == null && id == "C2-03" && route.template == "chase")
                    File.WriteAllText(Path.Combine(data.root, "swap.json"), Tape.Encode(Measures.Swap(service)));
                var gear = EquipmentPreset.Slots.Where(s => Equipped(s) != null).ToDictionary(s => s,
                    s => Equipped(s).itemId + "@" + Equipped(s).rank);
                var skills = P.skillLoadout.Snapshot(service.CreateBuild());
                int level = P.level, startXp = XP;'''),
          ('                    result = battle.Phase.ToString(), won, trace = tape.Summary() });', '''                    result = battle.Phase.ToString(), won, trace = tape.Summary(), gear, skills, tape.measure.cues,
                    battle.DamageTakenPercent, battle.DamageReductionPercent });'''),
          ('                    Trial();', '                    cleared = true;'),
          ('                        ticks = comparison.Ticks, comparison.cleared } };',
           '                        ticks = comparison.Ticks, comparison.cleared, comparison.rooms } };'),
          ('                    if (comparison.Play()) lowerVerified++;', '''                    if (comparison.Play()) {
                        var lowReplay = new Campaign(data, route, "-low-replay", low: true, baseline: comparison);
                        Check(lowReplay.Play(), "Low replay failed: " + route.template);
                        lowerVerified++;
                    }'''))


def execute(case, edits, baseline):
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as tmp:
        tree = Path(tmp).resolve(strict=True)
        expect(tree.parent == HERE and tree.name.startswith('run-'), 'Private run only')
        stamp = journey['assemble'](tree)
        expect(stamp == baseline['inputsSha256'], 'Review upstream drift before using journey controls')
        env = dict(os.environ, TMP=tmp, TEMP=tmp, TMPDIR=tmp)
        for file, key, field, old, new in edits:
            path = tree / file
            items = rows(path)
            item, = [r for r in items if r['Id'] == key]
            expect(item[field] == str(old), 'Unexpected source ' + key)
            item[field] = str(new)
            path.write_text(table(items), encoding='utf-8', newline='\n')
        if edits:
            subprocess.run(['node','Tools/export-config.mjs'], cwd=tree, env=env, check=True)
        conf = read(tree / 'Assets/Data/CombatConfig.json')
        for file, key, field, _, new in edits:
            section = 'enemies' if file == 'Config/Enemy.csv' else 'enemyAttacks'
            obj = conf[section][key] if isinstance(conf[section], dict) else next(x for x in conf[section] if x['id'] == key)
            expect(obj[field[0].lower()+field[1:]] == new, 'Export drift: ' + key)
        data = {p:rows(tree / ('Config/' + p + '.csv')) for p in ['Enemy', 'EnemyAttack', 'ChapterRoom', 'RegionalRoom', 'RiftRule']}
        drivers(tree)
        subprocess.run(['pwsh', '-NoProfile', '-File', 'Run.ps1'], cwd=tree, env=env, check=True)
        out, swap = read(tree/'result.json'), read(tree/'swap.json')
        expect(out['ok'] and out['verified'] == out['lowerVerified'] == 3,
               str([(r['template'], r['node'], r['failure']) for r in out['runs']]))
        for run in out['runs']:
            expect(len(run['rooms']) == len(run['lowerRun']['rooms']) == 16 and run['identicalRepeat'], 'Room count')
            if case == 'base':
                ref = next(r for r in baseline['runs'] if r['template'] == run['template'])
                expect(run['balance'] == ref['balance'], 'Equipment control drift')
                for room, ctrl in zip(run['rooms'],ref['rooms']):
                    expect(all(room[k] == v for k,v in ctrl.items()), 'Replay drift ' + room['node'])
        print(case, 'swap',swap['ticks'],swap['Hp'],flush=True)
        return out, swap, data


def equipment(room):
    return ';'.join(f'{slot}={item}' for slot, item in room['gear'].items())


def seconds(ticks):
    return round(ticks / 120, 2)


def room_rows(out, data):
    enemies = {r['Id']:r for r in data['Enemy']}
    attacks = {r['Id']:r for r in data['EnemyAttack']}
    c1_enemies = {r['NodeId']:r['Enemies'] for r in rows(M4/'data-bridge/candidate/Planning/EncounterC1.csv')}
    regional_enemies = {r['NodeId']:r['Enemies'] for r in rows(M4/'data-bridge/candidate/Planning/Node.csv') if r.get('Enemies')}
    result=[]
    for run in out['runs']:
        for tier, rooms in [('recommended',run['rooms']),('one-tier-late',run['lowerRun']['rooms'])]:
            for room in rooms:
                layout = next((r for r in data['ChapterRoom'] if r['NodeId'] == room['node']), None)
                if layout is None: layout = next(r for r in data['RegionalRoom'] if r['NodeId'] == room['node'])
                enemy_ids = c1_enemies[room['node']].split('|') if room['node'].startswith('C1-') else regional_enemies[room['node']].split('|')
                budget=[]
                for enemy_id, instance in zip(enemy_ids, layout['InstanceIds'].split('|')):
                    enemy=enemies[enemy_id]
                    rule=next((r for r in data['RiftRule'] if r['NodeId']==room['node'] and r['InstanceId']==instance),None)
                    attack_ids=([rule['MainAttackId']] if rule else enemy['Attacks'].split('|'))
                    atext=[]
                    for aid in attack_ids:
                        a=attacks[aid]
                        atext.append(f"{aid} {a['Damage']} / {a['WarningMs']}/{a['ActiveMs']}/{a['RecoveryMs']}ms")
                    budget.append(f"{enemy_id}×{enemy['MaxHp']} ["+', '.join(atext)+']')
                cues=room['cues']
                hurts=[float(c.split(':')[-1]) for c in cues if ':H:' in c]
                result.append(dict(build=run['template'],tier=tier,node=room['node'],branch=room['branch'],level=room['level'],
                    seconds=seconds(room['ticks']),ticks=room['ticks'],endHp=round(room['Hp'],2),
                    hpPercent=round(100*room['Hp']/room['MaxHp'],1),hurtEvents=len(hurts),
                    maxNominalHurt=max(hurts,default=0),warnings=sum(':W:' in c for c in cues),
                    bossPhase2=sum(':P:' in c for c in cues),interrupts=sum(':I:' in c for c in cues),
                    gear=equipment(room),skills='|'.join(str(s or '-') for s in room['skills']),enemyBudget='; '.join(budget)))
    return result


def compare(out):
    result=[]
    for run in out['runs']:
        low={r['node']:r for r in run['lowerRun']['rooms']}
        for high in run['rooms']:
            if high['node'] not in low: continue
            l=low[high['node']]
            result.append(dict(build=run['template'],node=high['node'],recommendedSeconds=seconds(high['ticks']),
                lowerSeconds=seconds(l['ticks']),recommendedEndHP=round(high['Hp'],2),lowerEndHP=round(l['Hp'],2),
                recommendedHitCount=sum(':H:' in c for c in high['cues']),
                lowerHitCount=sum(':H:' in c for c in l['cues']),
                recommendedMaxNominalHit=max([float(c.split(':')[-1]) for c in high['cues'] if ':H:' in c] or [0]),
                lowerMaxNominalHit=max([float(c.split(':')[-1]) for c in l['cues'] if ':H:' in c] or [0])))
    return result


def save(out, swap, data):
    rr=room_rows(out,data)
    cmp=compare(out)
    (HERE/'rooms.csv').write_text(table(rr),encoding='utf-8',newline='\n')
    (HERE/'low-gear.csv').write_text(table(cmp),encoding='utf-8',newline='\n')
    report={"scope":"isolated rule replay; no formal Config or profile writes; trial deliberately excluded",
        "sourceJourneySha256":read(M4/'journey/report.json').get('inputsSha256'),"seed":out['seed'],"ticksPerSecond":out['ticksPerSecond'],
        "verifiedBuilds":out['verified'],"baselineAndLowControlsReplay":out['ok'],"rooms":rr,
        "sameConditionLowGear":cmp,"mineWrongTargetSentinel":swap}
    (HERE/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('ROOM_CURVE seconds=',{name:round(sum(x['seconds'] for x in rr if x['build']==name and x['tier']=='recommended'),2)
        for name in ['chase','guard','flow']})


def highlights(out):
    result=[]
    for run in out['runs']:
        for tier, rooms in [('recommended',run['rooms']),('one-tier-late',run['lowerRun']['rooms'])]:
            for room in rooms:
                if room['node'] not in ['C1-04','C2-03','C3-04','C4-04']: continue
                hits=[float(c.split(':')[-1]) for c in room['cues'] if ':H:' in c]
                result.append(dict(build=run['template'],tier=tier,node=room['node'],branch=room['branch'],
                    seconds=seconds(room['ticks']),endHp=round(room['Hp'],3),hpMax=room['MaxHp'],
                    hitCount=len(hits),nominalDamage=hits,phase2=sum(':P:' in c for c in room['cues']),
                    warningCount=sum(':W:' in c for c in room['cues']),
                    warningIds=[c.split(':')[4] for c in room['cues'] if ':W:' in c],gear=equipment(room)))
    return result


if __name__ == '__main__':
    baseline=read(M4/'journey/report.json')
    variants=[]
    for name, edits in [
        ('baseline',[]),
        ('mine-cart-45',[('Config/EnemyAttack.csv','mine_cart','Damage',46,45)]),
        ('mine-cart-44',[('Config/EnemyAttack.csv','mine_cart','Damage',46,44)]),
        ('gatekeeper-360',[('Config/Enemy.csv','gatekeeper','MaxHp',240,360)]),
        ('gatekeeper-600',[('Config/Enemy.csv','gatekeeper','MaxHp',240,600)]),
    ]:
        out,swap,data=execute(name,edits,baseline)
        if name == 'baseline': save(out,swap,data)
        variants.append(dict(name=name,edits=edits,sourceJourneySha256=baseline['inputsSha256'],
            allThreeBuildsAndLowerRoutesReplayed=True,equipmentControlsPreserved=True,
            roomHighlights=highlights(out),swapSentinel=swap))
    (HERE/'candidates.json').write_text(json.dumps(variants,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
