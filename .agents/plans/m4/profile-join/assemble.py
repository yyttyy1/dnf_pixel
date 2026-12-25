"""Compose the review tree; never apply a patch to the worktree or an input package."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
ROOT = HERE.parents[3]
DATA = M4 / 'data-bridge/candidate'
SCRIPTS = Path('Assets/Scripts')
PROG = SCRIPTS / 'Progression'


def private(tree):
    tree = Path(tree).resolve(strict=True)
    if tree.parent.parent != M4 or not tree.name.startswith('run-') or not tree.is_dir():
        raise ValueError('Expected .agents/plans/m4/<caller>/run-*')
    return tree


def read(path):
    return path.read_text(encoding='utf-8-sig')


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Review anchor: ' + old)
    return text.replace(old, new)


def apply(tree, source, *, text=None, include='Assets/Scripts/**'):
    tree = private(tree)
    if text is None:
        text = read(M4 / source)
    # Standalone git apply; the real repository is outside the ceiling. No index, config or CSV hunks.
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(tree.parent), TMP=str(tree), TEMP=str(tree))
    recount = ['--recount'] if source in ('entry', 'skill-loadout') else []
    subprocess.run(['git', 'apply', *recount, '--whitespace=error', '--include=' + include, '-'],
                   cwd=tree, env=env, input=text.encode('utf-8'), check=True)


def stage(tree):
    tree = private(tree)
    if any(tree.iterdir()):
        raise ValueError('Expected an empty run directory')
    for folder in ('Config', 'Planning', 'Tools', 'Assets/Data'):
        shutil.copytree(DATA / folder, tree / folder)
    for group in ('Combat', 'Progression', 'World', 'Input', 'Adventure'):
        target = tree / SCRIPTS / group
        target.mkdir(parents=True)
        for src in (ROOT / SCRIPTS / group).glob('*.cs'):
            if group == 'Input' and src.stem not in ('InputKey', 'InputProfile', 'InputActionCatalog', 'ActionInputBuffer'):
                continue
            (target / src.name).write_text(read(src), encoding='utf-8', newline='\n')
    for name in ('claim/ChapterClaims.cs', 'integration/LegacyBridge.cs', 'skill-loadout/SkillLoadout.cs',
                 'settlement/ChapterRoomAdapter.cs'):
        (tree / PROG / Path(name).name).write_text(read(M4 / name), encoding='utf-8', newline='\n')
    for name in ('level-cap', 'skill-unlock', 'slot-adapter'):
        apply(tree, f'{name}/{name}.patch')
    # SaveCandidate, supplied by the slot adapter, validates non-file stores as well.
    patch = read(M4 / 'settlement/settlement.patch')
    for arg in ('Profile.Clone()', 'candidate', 'fresh'):
        patch = patch.replace('\n                 store.Save(' + arg, '\n                 SaveCandidate(' + arg)
    apply(tree, 'settlement', text=patch)
    apply(tree, 'save-v3/save-v3.patch')
    apply(tree, 'workshop/schema.patch')
    # The batch count fix is already present in settlement; take the HUD separately.
    for name in ('capacity/candidate.diff', 'save-v3/capacity-bridge.patch'):
        apply(tree, name, include='Assets/Scripts/Adventure/**')
    path = tree / PROG / 'ProgressionService.cs'
    service = read(path)
    bridge = read(M4 / 'save-v3/capacity-bridge.patch')
    for old, new in [('const int InventoryCapacity = 20;', 'const int InventoryCapacity = GameProfile.DefaultCapacity;'),
                     ('candidate.inventory.Count >= InventoryCapacity', 'candidate.inventory.Count >= candidate.inventoryCapacity'),
                     ('newEquipment > InventoryCapacity -', 'newEquipment > candidate.inventoryCapacity -')]:
        if new not in bridge:
            raise ValueError('Changed capacity bridge: ' + new)
        service = replace(service, old, new)
    path.write_text(service, encoding='utf-8', newline='\n')
    apply(tree, 'workshop/workshop.patch')
    apply(tree, 'regional-claims/regional-claims.patch')
    apply(tree, 'regional-claims/v3-capacity.patch')
    # Compose skill checks after XP, rank and every saved equipment preset.
    patch = read(M4 / 'skill-loadout/skill-loadout.patch')
    anchor = '+            if (profile.skillLoadout != SkillLoadout.Empty)'
    patch = replace(patch, anchor, '             foreach (var preset in profile.presets) ValidatePreset(profile, preset);\n' + anchor)
    patch = replace(patch, '         public ItemDefinition Item(string id)\n', '')
    apply(tree, 'skill-loadout', text=patch)
    apply(tree, 'skill-runtime/skill-runtime.patch')
    # Preserve the chapter guards and its specialised retry branch in the skill entry patch.
    entry = read(M4 / 'skill-combined/entry.patch')
    session = read(tree / PROG / 'AdventureSession.cs')
    for start, end in [('            if (progression.ChapterActive || chapter != null)', '            if (!progression.CanEnterLayer(layer, out message)) return false;'),
                       ('            if (chapter != null)\n            {\n                if (RewardBlocked', '            Battle.RetryRoom();\n            roomRewardHandled')]:
        context = session[session.index(start):session.index(end)]
        next_line = ' ' + end.split('\n')[0]
        entry = replace(entry, '\n' + next_line + '\n', '\n' + ''.join(' ' + s for s in context.splitlines(True)) + next_line + '\n')
    apply(tree, 'entry', text=entry)


def install(tree):
    stage(tree)
    apply(tree, 'profile-join/profile.patch')
    apply(tree, 'c1-grants/grants.patch')


def lock_route(tree):
    # Called once by battle-join *after* the original chapter-route patch.
    apply(tree, 'profile-join/route-lock.patch')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    install(parser.parse_args().tree)
