"""Build a private copy of the exporter; fail if source anchors have moved."""
import re

from merge import HERE, M4, ROOT, merge, put, read, require


def edit(text, old, new):
    require(text.count(old) == 1, f'Unexpected upstream version around: {old}')
    return text.replace(old, new)


def level_cap(text):
    # Only read the one Node diff. No Git operations, CSV overlays or runtime changes.
    patch = read(M4 / 'level-cap/level-cap.patch').split('+++ b/Tools/export-config.mjs\n')[1]
    hunks = re.split(r'^@@ .*? @@.*?\n', patch.split('diff --git ')[0], flags=re.M)[1:]
    require(len(hunks) == 7, 'Level cap patch changed')
    for hunk in hunks:
        lines = hunk.splitlines(keepends=True)
        text = edit(text, ''.join(s[1:] for s in lines if s.startswith((' ', '-'))),
                    ''.join(s[1:] for s in lines if s.startswith((' ', '+'))))
    return text


def exporter(text):
    text = edit(text, "const EQUIPMENT_SLOTS = ['weapon', 'top', 'boots', 'accessory'];", """import { EQUIPMENT_SLOTS, buildEquipmentSlots, validatePresets } from './slot-schema.mjs';
import { buildCampaign } from './campaign.mjs';""")
    text = edit(text, "['common', 'rare', 'epic']", "['common', 'rare', 'artifact', 'legendary', 'epic']")
    text = edit(text, 'equipment.length < 8 || equipment.length > 12', 'equipment.length < 15 || equipment.length > 20')
    text = edit(text, 'M2 装备应为 8~12 件', 'M4 候选装备应为 15~20 件')
    text = edit(text, '  const worldRoutes = buildWorldRoutes(worldAreas, worldInteractables);', '''  const worldRoutes = buildWorldRoutes(worldAreas, worldInteractables);
  const equipmentSlots = buildEquipmentSlots(loadTable, progression, fail);
  validatePresets(loadTable, items, fail);
  const { firstClears, ascensions } = buildCampaign({ loadTable, parseCost, splitList, fail,
      progression, items, recipes, equipmentSlots, dropTable, worldAreas, worldRoutes, enemies, skills });
  const blueprints = new Set(firstClears.flatMap(r => r.blueprints));''')
    text = edit(text, "unlock !== 'equipment.accessory'", '!equipmentSlots.some(slot => slot.unlock === unlock)')
    text = edit(text, 'recipe.unlockFlag && !progressionUnlocks.has(recipe.unlockFlag)',
                'recipe.unlockFlag && !progressionUnlocks.has(recipe.unlockFlag) && !blueprints.has(recipe.unlockFlag)')
    text = edit(text, '没有等级解锁来源', '没有等级或首胜解锁来源')
    text = edit(text, '    progression, items, recipes, modifiers, dropTable, dungeons, enhancements,',
                '    progression, items, recipes, modifiers, dropTable, dungeons, enhancements, equipmentSlots, firstClears, ascensions,')
    return edit(text, '    progression: config.progression,', '''    progression: config.progression,
    equipmentSlots: config.equipmentSlots,
    firstClears: config.firstClears,
    ascensions: config.ascensions,''')


def checker(text):
    # Treat only validated slot and chapter sources as alternative providers. Keep
    # quest checks, frame checks and all other source/reachability rules intact.
    text = edit(text, 'validate({ csv, frames }', 'validate({ csv, frames, campaign }')
    text = edit(text, "token !== 'equipment.accessory'", '!campaign.equipmentSlots.some(s => s.unlock === token)')
    text = edit(text, "if (row.UnlockFlag) ref(row, 'UnlockFlag'", "if (row.UnlockFlag && !campaign.firstClears.some(r => r.blueprints.includes(row.UnlockFlag))) ref(row, 'UnlockFlag'")
    text = edit(text, '  for (const pool of drops.values()) {', '''  // M4: chapter grants replace legacy guarantees, including for optional pools.
  for (const clear of campaign.firstClears) {
    for (const {itemId, quantity} of clear.grants) grant(itemId, quantity, `firstClear:${clear.nodeId}`);
    if (!clear.optionalPool) continue;
    const pool = drops.get(String(clear.optionalPool)).filter(row => row.Guarantee === '0' && row.FirstClearOnly === '1');''')
    text = edit(text, '`roll:${row.Id}`', '`roll:${clear.nodeId}:${row.Id}`')
    # There is no CLI contract for this variant; only the bridge invokes it.
    return text.split('\nfunction main(args) {')[0]


def assemble(out):
    merge(out)
    tools = out / 'Tools'
    put(tools / 'export-config.mjs', exporter(level_cap(read(ROOT / 'Tools/export-config.mjs'))))
    put(tools / 'slot-schema.mjs', read(M4 / 'slot-adapter/slot-schema.mjs'))
    put(tools / 'campaign.mjs', read(HERE / 'campaign.mjs'))
    put(tools / 'tables.mjs', read(M4 / 'content-node/tables.mjs'))
    put(tools / 'content.mjs', checker(read(M4 / 'content-node/validate.mjs')))
