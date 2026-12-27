"""Apply the level-50 campaign to a separate copy of the pinned J16 project."""
import argparse
import csv
from bisect import bisect_right
from hashlib import sha256
from itertools import accumulate
from pathlib import Path
from runpy import run_path
import subprocess

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3] / 'tmp'
J16 = TEMP / 'p4-j16/Project'
WORK = TEMP / 'p4-g50'
PIN = 'f58242db671f78e800ac3b39820eecd4011eda057e1132f5eb126e78b20c4d60'
fingerprint = run_path(str(HERE.parent / 'J16/Checks/run.py'))['fingerprint']
CFG = 'Config/Campaign'
RT = 'Assets/Campaign/Runtime'
# Retain the original XP at every unlock, battle entry and chapter closure. The
# two edges of the optional practice window (51 inclusive, 61 exclusive) matter too.
ANCHORS = (*range(1, 11), 13, 15, 17, 20, 23, 26, 28, 30, 33, 35,
           38, 40, 42, 43, 46, 48, 50, 51, 54, 56, 58, 60, 61, 63, 65,
           67, 69, 70, 72, 74, 76, 78, 79, 80, 82, 84, 85, 87, 88, 90)


def require(ok, error):
    if not ok:
        raise ValueError(error)


def verify(project, copy_to=None):
    actual = fingerprint(project, copy_to)
    require(len(actual.splitlines()) == 1924 and sha256(actual).hexdigest() == PIN, 'Expected exact J16')
    return actual


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf8', newline='') as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator='\n')
        out.writeheader()
        out.writerows(rows)


def thresholds(rows):
    return [0, *accumulate(int(r['expToNext']) for r in rows[:-1])]


def tables(source, dest):
    old = read(source / CFG / 'Progression.csv')
    raw = thresholds(old)
    require(len(ANCHORS) == 50 and all(not r['unlocks'] or int(r['level']) in ANCHORS for r in old), 'unlock lost')
    xp = [raw[i-1] for i in ANCHORS]
    levels = []
    for i, anchor in enumerate(ANCHORS):
        levels.append(dict(old[anchor-1], level=i+1, id=f'swordsman_lv_{i+1}',
                           expToNext=xp[i+1]-xp[i] if i+1 < len(xp) else 0))
    write(dest / CFG / 'Progression.csv', levels)
    for table, fields in {'EquipmentSlots': ['level'], 'Items': ['requiredLevel'], 'Ascensions': ['requiredLevel'],
                          'Regions': ['EntryLevel', 'ExitLevel'], 'Nodes': ['RequiredLevel'], 'Rules': ['RequiredLevel']}.items():
        name = CFG + '/' + table + '.csv'
        rows = read(source / name)
        for r in rows:
            for field in fields:
                r[field] = ANCHORS.index(int(r[field])) + 1
        write(dest / name, rows)
    return [dict(oldLevel=n, oldTotalXP=x, newLevel=bisect_right(xp, x),
                 newRemainder=x-xp[bisect_right(xp,x)-1]) for n, x in enumerate(raw, 1)]


def edit(path, changes):
    text = path.read_bytes().decode('utf8')
    for before, after in changes.items():
        require(text.count(before) == 1, (path, before))
        text = text.replace(before, after)
    path.write_bytes(text.encode('utf8'))


def apply(project):
    project = project.resolve(strict=True)
    require(project.is_relative_to(TEMP) and project != J16 and project.parent != J16.parent,
            'Use an isolated J16 copy under .agents/tmp only')
    before = verify(project)
    tables(project, project)
    for rel, changes in {
            'Progression/ProgressionCatalog.cs': {'MaxLevel = 90': 'MaxLevel = 50'},
            'Progression/EchoLedger.cs': {'p.level == 90': 'p.level == ProgressionCatalog.MaxLevel'},
            'Adventure/Campaign.cs': {'P.level >= 51 && P.level <= 60': 'P.level >= 28 && P.level <= 32'},
            'Adventure/EchoHuntHud.cs': {'达到 90 级': '达到 50 级'},
            'Features/guide/GuideHud.cs': {'90 级且': '50 级且'},
            'Adventure/EchoEncounter.cs': {'a level-90 sword': 'a level-50 sword'},
    }.items():
        edit(project / RT / rel, changes)
    edit(project / CFG / 'README.md', {'1–90': '1–50', '固定 90 级': '固定 50 级'})
    edit(project / 'Tools/export-campaign.mjs', {
        'check(data.progression.length === 90, \'需要连续 90 级成长\');':
        'const cap = 50;\n  check(data.progression.length === cap, `需要连续 ${cap} 级成长`);',
        'i === 89': 'i === cap - 1', 'i.requiredLevel <= 90': 'i.requiredLevel <= cap',
        'a.fromRank >= 0': 'a.requiredLevel >= 1 && a.requiredLevel <= cap && a.fromRank >= 0',
        'validateJourney(tables, rooms, ledger, xp, ids);': 'validateJourney(tables, rooms, ledger, xp, ids, cap);',
        'function validateJourney(t, rooms, ledger, xp, ids)': 'function validateJourney(t, rooms, ledger, xp, ids, cap)',
        'rule.RequiredLevel === 90': 'rule.RequiredLevel === cap', 'earned >= xp[90]': 'earned >= xp[cap]',
        'const reached = new Set();': "check(t.Regions.find(r => r.Chapter === 'C4')?.ExitLevel === cap &&\n"
        "    t.Nodes.every(n => n.RequiredLevel >= 1 && n.RequiredLevel <= cap), '地区等级越界');\n  const reached = new Set();",
    })
    for flags in (['--check'], [], ['--tables'], ['--verify'], ['--tables', '--verify']):
        subprocess.run(['node', 'Tools/export-campaign.mjs', *flags], cwd=project, check=True)
    after = fingerprint(project)
    baseline = set(before.splitlines(keepends=True))
    changed = b''.join(line for line in after.splitlines(keepends=True) if line not in baseline)
    print('G50', len(changed.splitlines()), 'changes, project', sha256(after).hexdigest(), flush=True)
    return changed, after


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    changes, _ = apply(parser.parse_args().project)
    require(changes == (HERE / 'changes.sha256').read_bytes(), 'Different outputs')
