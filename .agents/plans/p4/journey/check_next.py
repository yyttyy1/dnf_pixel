"""Read-only check of the version plans before handing tasks to parallel workers."""
import csv
from collections import Counter
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
HEADER = 'ID,版本,批次,负责人,独占写区,依赖,交付,验收'.split(',')
tasks, errors = {}, []
files = sorted(HERE.glob('next*.csv'))
if not files:
    raise SystemExit('Missing next.csv')
for source in files:
    with source.open(encoding='utf-8-sig', newline='') as f:
        rows = csv.DictReader(f)
        if rows.fieldnames != HEADER:
            raise SystemExit(f'{source.name}: unexpected header {rows.fieldnames}')
        for row in rows:
            loc = f'{source.name}:{rows.line_num}'
            if None in row or any(not (row[k] or '').strip() for k in HEADER if k != '依赖'):
                errors.append(f'{loc}: incomplete or extra columns')
                continue
            key = row['ID']
            if key in tasks or not re.fullmatch(r'[A-Z]+[0-9]+|J02B', key):
                errors.append(f'{loc}: bad or duplicate ID {key}')
            if row['独占写区'].rstrip('/') != f'.agents/plans/p4/next/{key}':
                errors.append(f'{loc}: unexpected write scope for {key}')
            if not re.fullmatch(r'[0-9]{2}', row['批次']):
                errors.append(f'{loc}: invalid wave {key}')
            tasks[key] = row

owners = set()
linked = set()
for key, row in tasks.items():
    wave = row['批次']
    owner = wave, row['负责人'].strip().casefold()
    if owner in owners:
        errors.append(f'{key}: owner already used in wave {wave}: {owner[1]}')
    owners.add(owner)
    for upstream in filter(None, row['依赖'].split('|')):
        linked.add(upstream)
        if upstream not in tasks or tasks[upstream]['批次'] >= wave:
            errors.append(f'{key}: missing or late dependency {upstream}')
waves = Counter(r['批次'] for r in tasks.values())
for key in set(tasks) - linked:
    if tasks[key]['批次'] != max(waves):
        errors.append(f'{key}: no downstream review or integration')
if errors or not tasks or max(waves.values()) > 40:
    raise SystemExit('\n'.join(errors) or 'Empty or over capacity')
print(f'{len(files)} plans, {len(tasks)} tasks, {len(waves)} waves, peak {max(waves.values())}')
print('First wave:', ', '.join(k for k, r in tasks.items() if r['批次'] == min(waves)))
