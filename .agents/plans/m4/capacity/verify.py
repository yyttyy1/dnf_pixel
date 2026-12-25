"""Compile real M2 rules and both inventory draw fragments in fresh, private pwsh processes."""
import csv
import difflib
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
GEAR = HERE.parent / 'equipment'
SCRIPTS = ROOT / 'Assets/Scripts'


def read(path):
    return path.read_text(encoding='utf-8-sig')


def replace(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f'Check source drift at {before!r}')
    return text.replace(before, after)


def between(text, first, stop):
    start = text.index(first)
    return text[start:text.index(stop, start)]


def check_inputs():
    def rows(path):
        return list(csv.DictReader(read(path).splitlines()))

    items = {i['Id']: i['Kind'] for f in [ROOT/'Config/Item.csv', GEAR/'Item.delta.csv'] for i in rows(f)}
    recipes = rows(ROOT/'Config/Recipe.csv') + rows(GEAR/'Recipe.delta.csv')
    assert len(recipes) == 14
    for recipe in recipes:
        assert items[recipe['OutputItem']] == 'equipment'
        assert all(items[c.split(':')[0]] == 'material' for c in recipe['MaterialCosts'].split('|'))
    report = json.loads(read(GEAR/'report.json'))
    assert (report['capacityCurrent'], report['capacityDraft']) == (20, 24)
    assert "'c4_c02_clear', 21, 20" in json.dumps(report)
    print('PASS 14/14 recipes use separate material stacks; upstream C4-02 requires 21', flush=True)


def rules(source, limit):
    if limit == 20:
        return source
    result = replace(source, 'InventoryCapacity = 20;', f'InventoryCapacity = {limit};')
    check = between(result, '                if (candidate.inventory.Count >= InventoryCapacity)',
                    '                var definition = catalog.Item(recipe.outputItem);')
    debit = '                Consume(candidate, recipe.materialCosts, recipe.goldCost);\n'
    result = replace(replace(result, check, ''), debit, debit + check)
    result = replace(result, 'int newEquipment = 0;', 'long newEquipment = 0;')
    result = replace(result, 'newEquipment++;', 'newEquipment += row.quantity;')
    return replace(result, 'candidate.inventory.Count + newEquipment > InventoryCapacity',
                   'newEquipment > 0 && newEquipment > InventoryCapacity - candidate.inventory.Count')


def hud(source, m2, limit):
    if limit == 20:
        return source
    source = replace(source, '        private Vector2 inventoryScroll' + (', recipeScroll' if m2 else '') + ';\n', '')
    if m2:
        header = between(source, '            Label(new Rect(454, 100, 326, 36)', '            DrawInventory(profile);')
        source = replace(source, header, '')
        old = between(source, '            if (string.IsNullOrEmpty(selectedInstanceId)', '            var selected = Game.Find(')
        new = '''            selectedInstanceId = InventoryPager.Draw(profile, selectedInstanceId, true,
                448, 100, 142, 326, small, button, item => ItemName(item) +
                (item.enhancement > 0 ? " +" + item.enhancement : "") +
                (Game.IsEquipped(item.instanceId) ? "  [已装备]" : ""));
'''
    else:
        old = between(source, '            Label(new Rect(486, 212, 330, 30)', '            var selected = Game.Find(')
        new = '''            selectedInstanceId = InventoryPager.Draw(profile, selectedInstanceId, false,
                486, 212, 250, 334, small, button, item => ItemLabel(item.instanceId));
'''
    return replace(source, old, new)


def harness(m2, m3):
    # Extract the actual draw blocks. Stub only the GUI and item names, never page/selection logic.
    header = between(m2, '            Box(new Rect(434, 86, 366, 590)', '            DrawInventory(profile);').split('\n', 1)[1]
    body = between(m2, '        private void DrawInventory(GameProfile profile)', '            var selected = Game.Find(')
    town = between(m3, '            Box(new Rect(470, 202, 370, 382)', '            var selected = Game.Find(').split('\n', 1)[1]
    return '''using UnityEngine;
using DnfPixel.Progression;
namespace DnfPixel.Adventure {
internal partial class HudProbe {
    public void DrawM2(GameProfile profile) {
''' + header + '''        DrawInventory(profile);
    }
''' + body + '''    }
    public void DrawM3(GameProfile profile) {
''' + town + '''    }
} }
'''


def compose(tree, limit):
    for module in ['Combat', 'Progression', 'World']:
        for src in (SCRIPTS/module).glob('*.cs'):
            shutil.copyfile(src, tree/src.name)
    for name in ['ActionInputBuffer', 'InputActionCatalog', 'InputKey', 'InputProfile']:
        shutil.copyfile(SCRIPTS/'Input'/f'{name}.cs', tree/f'{name}.cs')
    for name in ['ProgressionM2Tests', 'WorldM3Tests']:
        shutil.copyfile(ROOT/'Tools/Tests'/f'{name}.cs', tree/f'{name}.cs')
    for name in ['CapacityTests', 'HudProbe']:
        shutil.copyfile(HERE/f'{name}.cs', tree/f'{name}.cs')
    shutil.copyfile(ROOT/'Assets/Data/CombatConfig.json', tree/'CombatConfig.json')
    service_file = SCRIPTS/'Progression/ProgressionService.cs'
    m2_file = SCRIPTS/'Adventure/M2AdventureHud.cs'
    m3_file = SCRIPTS/'Adventure/M3TownHud.cs'
    pager_file = SCRIPTS/'Adventure/InventoryPager.cs'
    service = rules(read(service_file), limit)
    m2, m3 = hud(read(m2_file), True, limit), hud(read(m3_file), False, limit)
    if limit != 20:
        shutil.copyfile(HERE/pager_file.name, tree/pager_file.name)
    if limit == 24:
        patch = []
        for path, new in [(service_file, service), (m2_file, m2), (m3_file, m3), (pager_file, read(HERE/pager_file.name))]:
            key = path.relative_to(ROOT).as_posix()
            old = read(path) if path.is_file() else ''
            patch.extend(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                                             'a/'+key if old else '/dev/null', 'b/'+key))
        diff = ''.join(patch)
    else:
        diff = None
    # An isolated test hook, intentionally absent from the candidate diff: emulate one future
    # recipe consuming an unreferenced gear instance, not a material stack. Same hook in each arm.
    debit = '                Consume(candidate, recipe.materialCosts, recipe.goldCost);'
    service = replace(service, debit, debit + '\n                CapacityTests.AfterDebit?.Invoke(candidate);')
    (tree/service_file.name).write_text(service, encoding='utf-8')
    (tree/'HudFragments.cs').write_text(harness(m2, m3), encoding='utf-8')
    bridge = read(HERE.parent/'integration/LegacyBridge.cs')
    last = between(bridge, '        private static int LastItem(', '\n    }\n}')
    (tree/'Sequence.cs').write_text('using System; using System.Globalization; using DnfPixel.Progression;\n'
        'public static partial class CapacityTests {\n' + last + '\n}\n', encoding='utf-8')
    return diff


def main():
    check_inputs()
    candidate = None
    for limit in [20, 24, 48]:
        with TemporaryDirectory(prefix=f'case-{limit}-', dir=HERE) as folder:
            tree = Path(folder)
            diff = compose(tree, limit)
            env = dict(os.environ, TEMP=folder, TMP=folder, TMPDIR=folder)
            subprocess.run(['pwsh', '-NoProfile', '-File', str(HERE/'run.ps1'), '-Tree', folder],
                           check=True, cwd=tree, env=env)
            if diff:
                candidate = diff
    (HERE/'candidate.diff').write_text(candidate, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
