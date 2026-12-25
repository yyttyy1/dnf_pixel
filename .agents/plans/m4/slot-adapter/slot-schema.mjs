// Schema only. Slot levels, labels, and unlock timing come from the actual CSVs.
const GROUPS = {
  weapon: ['weapon'], armor: ['top', 'shoulder', 'bottom', 'belt', 'boots'],
  jewelry: ['bracelet', 'necklace', 'ring'], special: ['sub_equipment', 'magic_stone', 'earring'],
};
const LEGACY = new Map([['weapon', 'weapon'], ['top', 'top'], ['boots', 'boots'], ['necklace', 'accessory']]);
export const EQUIPMENT_SLOTS = Object.freeze(Object.values(GROUPS).flat());

export function buildEquipmentSlots(loadTable, progression, fail) {
  const rows = loadTable('Slot.csv', ['Slot', 'Name', 'Group', 'Level', 'Unlock', 'LegacySlot']);
  const seen = new Map();
  for (const r of rows) {
    const ctx = `Config/Slot.csv 第 ${r.__line} 行`;
    const slot = r.Slot;
    const group = Object.keys(GROUPS).find(key => GROUPS[key].includes(slot));
    if (!group || seen.has(slot)) fail(`${ctx}：未知或重复槽位 ${slot}`);
    if (!r.Name || r.Group !== group) fail(`${ctx}：${slot} 名称为空或分组错误`);
    const legacySlot = LEGACY.get(slot) || '';
    if (r.LegacySlot !== legacySlot) fail(`${ctx}：${slot} LegacySlot 错误`);
    const level = Number(r.Level);
    if (!/^[1-9]\d*$/.test(r.Level) || !progression.some(row => row.level === level)) {
      fail(`${ctx}：${slot} 等级不存在`);
    }
    const unlock = !legacySlot ? `equipment.${slot === 'shoulder' ? 'head' : slot}` :
      (slot === 'necklace' ? 'equipment.accessory' : '');
    if (r.Unlock !== unlock || (!unlock && level !== 1)) fail(`${ctx}：${slot} 解锁词错误`);
    if (unlock) {
      const sources = progression.flatMap(row => row.unlocks.filter(key => key === unlock).map(() => row.level));
      if (sources.length !== 1 || sources[0] !== level) fail(`${ctx}：${unlock} 缺失、重复或等级错误`);
    }
    seen.set(slot, { slot, name: r.Name, group, level, unlock, legacySlot });
  }
  for (const slot of EQUIPMENT_SLOTS) if (!seen.has(slot)) fail(`Config/Slot.csv：缺少槽位 ${slot}`);
  return EQUIPMENT_SLOTS.map(slot => seen.get(slot));
}

// Template cells are definition IDs. They must never be stored as player instance IDs.
export function validatePresets(loadTable, items, fail) {
  const templates = loadTable('Preset.csv', ['Id', 'Name', ...EQUIPMENT_SLOTS]);
  const byId = new Map(items.map(item => [item.id, item]));
  const ids = new Set();
  if (!templates.length) fail('Config/Preset.csv：预设表为空');
  for (const r of templates) {
    const ctx = `Config/Preset.csv 第 ${r.__line} 行`;
    if (!r.Id || !r.Name || ids.has(r.Id)) fail(`${ctx}：预设 ID 重复或名称、ID 为空`);
    ids.add(r.Id);
    for (const slot of EQUIPMENT_SLOTS) {
      const item = byId.get(r[slot]);
      if (!item || item.kind !== 'equipment' || item.slot !== slot) {
        fail(`${ctx}：${r.Id}/${slot} 必须引用该槽位的装备定义，实际 ${r[slot]}`);
      }
    }
  }
}
