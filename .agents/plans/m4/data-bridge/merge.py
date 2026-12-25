"""Compile only the reviewed parts of the M4 data proposals; never edit a source."""

import csv
import io
from pathlib import Path

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
ROOT = M4.parents[2]
CONFIG = ROOT / 'Config'
FEATURES = {
    10: ['feature.chapter_2'], 20: ['feature.mountain_pass'], 40: ['feature.elite_rooms'],
    50: ['feature.set_effects'], 60: ['feature.boss_phase_2'], 80: ['feature.final_route'],
    90: ['feature.endgame_trial', 'feature.new_game_plus'],
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    return path.read_text(encoding='utf-8-sig')


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file() or path.read_bytes() != text.encode('utf8'):
        path.write_text(text, encoding='utf8', newline='\n')


def rows(path, headers=None):
    table = csv.DictReader(io.StringIO(read(path)), strict=True)
    keys = table.fieldnames
    require(keys and len(set(keys)) == len(keys) and all(keys), f'{path}: header')
    require(headers is None or keys == list(headers), f'{path}: unexpected columns {keys}')
    data = []
    for row in table:
        require(None not in row and None not in row.values(), f'{path}:{table.line_num} width')
        data.append({key: value.strip() for key, value in row.items()})
    require(data, f'{path}: empty')
    return data


def emit(path, data):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(data[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(data)
    put(path, buf.getvalue())


def index(data, field):
    result = {r[field]: r for r in data}
    require('' not in result and len(result) == len(data), f'Empty or repeated {field}')
    return result


def parts(value):
    return value.split('|') if value else []


def growth(out):
    old = rows(CONFIG / 'CharacterProgression.csv')
    draft_path = M4 / 'progression/CharacterProgression.draft.csv'
    draft = rows(draft_path, old[0])
    deferred = index(rows(M4 / 'level-cap/deferred-unlocks.csv'), 'Level')
    slots = rows(M4 / 'equipment/Slot.csv')
    plans = rows(M4 / 'skill-drafts/SkillPlan.csv')
    require(len(old) == 10 and len(draft) == 90, 'Unexpected source level range')
    require(set(deferred) == {str(i) for i in range(10, 91, 10)}, 'Deferred level list changed')
    index(draft, 'Id')
    changes, merged = [], []
    for i, row in enumerate(draft, 1):
        level = row['Level']
        require(str(i) == level, f'Non-contiguous level {i}')
        before = old[i-1] if i <= len(old) else None
        if before:
            expected = before if i < 10 else {**before, 'ExpToNext': '500'}
            require({**row, 'Unlocks': before['Unlocks']} == expected, f'M3 level {i} changed')
        unlocks = parts(before['Unlocks']) if before else []
        requested = parts(deferred.get(level, {}).get('DeferredUnlocks', ''))
        require(parts(row['Unlocks']) == unlocks + requested, f'Lv.{i} draft/deferred mismatch')
        pending = FEATURES.get(i, [])
        supported = [f"skill.{s['SkillId']}" for s in plans if s['Level'] == level]
        supported += [s['Unlock'] for s in slots if s['Level'] == level and s['Unlock'] and s['Unlock'] not in unlocks]
        if i == 30:
            supported.append('recipe.forge_steel')
            pending = pending + ['equipment.necklace']
        additions = {20: ['equipment.belt'], 80: ['equipment.earring']}.get(i, [])
        require(sorted(requested + additions) == sorted(supported + pending), f'Lv.{i} unsupported change')
        for term in requested + additions:
            if term == 'equipment.necklace':
                action = 'legacy_alias_only'
            elif term in pending:
                action = 'pending_feature'
            else:
                unlocks.append(term)
                action = 'add_from_slot' if term in additions else 'enable'
            changes.append(dict(Level=level, Unlock=term, Action=action))
        merged.append({**row, 'Unlocks': '|'.join(unlocks)})
    emit(out / 'Config/CharacterProgression.csv', merged)
    emit(out / 'Planning/UnlockReview.csv', changes)
    put(out / 'Planning/CharacterProgression.draft.csv', read(draft_path))


def merge(out):
    growth(out)
    config, planning = out / 'Config', out / 'Planning'
    changes = []
    for src in sorted(CONFIG.glob('*.csv')):
        table = src.stem
        if table == 'CharacterProgression':
            continue
        original = rows(src)
        if table in {'Animation', 'Skill', 'SkillSegment', 'SkillEvent'}:
            delta = rows(M4 / f'skill-drafts/{table}.draft.csv', original[0])
            combined = original + delta
        elif table in {'Item', 'Recipe', 'Modifier'}:
            delta = rows(M4 / f'equipment/{table}.delta.csv', original[0])
            keyed = index(original, 'Id')
            overrides = index(delta, 'Id')
            for key in sorted(keyed.keys() & overrides.keys()):
                for field, before in keyed[key].items():
                    after = overrides[key][field]
                    if before != after:
                        recipe = key in {'gatebreaker_edge', 'duelist_charm', 'echo_charm'} and (
                            field, before, after) == ('RecipeId', '', key)
                        charm = key in {'watch_charm', 'duelist_charm', 'echo_charm'} and (
                            field, before, after) == ('Slot', 'accessory', 'necklace')
                        require(table == 'Item' and (recipe or charm), f'Unapproved override {table}/{key}/{field}')
                        changes.append(dict(Table=table, Id=key, Field=field, Before=before, After=after))
            combined = list((keyed | overrides).values())
        else:
            combined = original
        emit(config / src.name, combined)
    require(len(changes) == 6, 'Expected 3 slot and 3 recipe changes')
    emit(planning / 'Overrides.csv', changes)
    for table in ('Slot', 'Preset', 'FirstClear', 'Ascension', 'Comparison'):
        emit((planning if table == 'Comparison' else config) / f'{table}.csv',
             rows(M4 / f'equipment/{table}.csv'))
    for target, source in {
        'Region': 'regions/regions', 'Node': 'regions/nodes', 'EnemyPlan': 'regions/enemies',
        'EncounterC1': 'chapter-encounters/chapter1-encounters',
        'RouteC1': 'chapter-encounters/chapter1-route-rewards', 'SkillPlan': 'skill-drafts/SkillPlan',
    }.items():
        emit(planning / f'{target}.csv', rows(M4 / f'{source}.csv'))
    first = rows(M4 / 'chapter-encounters/chapter1-experience-ledger.csv')
    emit(planning / 'ExperienceLedger.csv', first + rows(M4 / 'regions/experience-ledger.csv', first[0]))
