"""Exercise the suggested CSV deltas in an ephemeral project, including stale-output controls."""
import csv
import sys
import tempfile
from pathlib import Path

import check


def preview(root):
    files = check.stage(root, None)
    legacy = 'Assets/Data/CombatConfig.json'
    check.run(root, 'node', 'Tools/export-config.mjs')
    check.require(check.digest((root / legacy).read_bytes()) == files[legacy], 'old JSON replay')
    print('PASS legacy export byte-for-byte')
    edits = list(csv.DictReader(check.read(check.HERE / 'copy.csv').splitlines()))
    for row in edits:
        name = 'Config/Campaign/' + row['table'] + '.csv'
        path = root / name
        old = path.read_bytes().decode('utf8')
        rows = list(csv.DictReader(old.splitlines()))
        key = 'NodeId' if row['table'] == 'Hints' else 'id'
        target = [r for r in rows if r[key] == row['id']]
        check.require(len(target) == 1 and target[0][row['column']] == row['before'], row)
        check.require(old.count(row['before']) == 1, row)
        target[0][row['column']] = row['after']
        new = old.replace(row['before'], row['after'])
        check.require(rows == list(csv.DictReader(new.splitlines())), row)
        path.write_bytes(new.encode())
    print('PASS copy-only fields:', len(edits))
    for options in [[], ['--tables']]:
        command = ['node', 'Tools/export-campaign.mjs', *options]
        try:
            check.run(root, *command, '--verify')
        except ValueError as exc:
            check.require('导出物与表源不符' in str(exc), str(exc))
            print('PASS stale', 'tables' if options else 'json', 'rejected before regeneration')
        else:
            raise ValueError('stale file passed verification')
        check.run(root, *command)
    changed = {name: check.digest((root / name).read_bytes()) for name in files if (root / name).is_file()}
    check.require(files[legacy] == changed[legacy], 'old JSON changed')
    diff = sorted(n for n in changed if changed[n] != files[n])
    check.require(len(diff) == 5, diff)
    print('copy delta only (not J07):')
    for name in diff:
        print(changed[name], name)
    check.verify(root, changed)
    check.require(not check.tables(root), 'stale copy')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    (check.HERE / '.tmp').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=check.HERE / '.tmp') as scratch:
        preview(Path(scratch))
