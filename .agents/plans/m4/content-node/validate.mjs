#!/usr/bin/env node
import { basename, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadTables, readProject } from './tables.mjs';

const integer = text => /^\d+$/.test(text) && Number.isSafeInteger(+text) && +text > 0;
const list = value => value ? value.split('|').map(part => part.trim()) : [];
const group = (rows, key) => Map.groupBy(rows, row => row[key]);
const referenceWarnings = new Set(['FRAME_MISSING', 'PLACEHOLDER', 'NO_SOURCE', 'INSUFFICIENT_SOURCE']);

export function validate({ csv, frames }, { referencesOnly = false, requireQuests = false } = {}) {
  const issues = [], invalid = new Set();
  function report(code, row, field, message, severity = 'error') {
    if (referencesOnly && referenceWarnings.has(code)) severity = 'warning';
    if (severity === 'error') invalid.add(row);
    issues.push({ severity, code, file: `${row.table}.csv`, line: row.line, field, message });
  }
  const { tables: t, status } = loadTables(csv, report, requireQuests);
  const summary = { tables: status, referencesChecked: false, frames: [], sources: {}, issues };
  // A missing table should not turn every one of its consumers into a fictitious broken reference.
  if (invalid.size && (t.Quest || t.Reward || issues.some(issue => issue.severity === 'error' &&
      !['Quest.csv', 'Reward.csv'].includes(issue.file)))) return summary;
  summary.referencesChecked = true;

  function index(rows, ...keys) {
    const result = new Map();
    for (const row of rows) {
      const id = keys.map(key => row[key]).join('#');
      const blank = keys.find(key => !row[key]);
      if (blank) report('REQUIRED', row, blank, '标识不能为空');
      else if (result.has(id)) report('DUPLICATE', row, keys.join('+'), `${id} 与第 ${result.get(id).line} 行重复`);
      else result.set(id, row);
    }
    return result;
  }
  const byId = {};
  for (const [name, rows] of Object.entries(t)) {
    if (!['SkillEvent', 'SkillSegment', 'Enhancement'].includes(name)) byId[name] = index(rows, 'Id');
  }
  function ref(row, key, target, value = row[key], ids = byId[target]) {
    if (!value || !ids.has(value)) report('UNKNOWN', row, key, `“${value}” 未定义于 ${target}.csv`);
    else return ids instanceof Set ? value : ids.get(value);
  }
  function positive(row, key) {
    if (!integer(row[key])) report('POSITIVE', row, key, `“${row[key]}” 应为正整数`);
  }

  const png = Map.groupBy(frames, path => basename(path).slice(0, -4));
  for (const row of t.Animation) {
    for (const raw of row.Frames.split('|')) {
      const name = raw.trim();
      if (!/^[A-Za-z_][A-Za-z0-9_-]*$/.test(name)) {
        report('FRAME_NAME', row, 'Frames', `非法逻辑帧名 “${name}”`);
        continue;
      }
      const paths = png.get(name) ?? [];
      const placeholder = /占位|placeholder/i.test(row.Note) || paths.some(path => /placeholder|占位/i.test(path));
      summary.frames.push({ animation: row.Id, name, placeholder, paths });
      if (!paths.length) report('FRAME_MISSING', row, 'Frames', `${name}.png 缺失${placeholder ? '（显式占位）' : ''}`);
      else if (paths.length > 1) report('FRAME_AMBIGUOUS', row, 'Frames', `${name} 同名冲突：${paths.join(', ')}`);
      else if (placeholder) report('PLACEHOLDER', row, 'Frames', `${name} 仍标为占位`);
    }
  }

  const segments = index(t.SkillSegment, 'SkillId', 'Index');
  index(t.SkillSegment, 'SkillId', 'Id');
  index(t.SkillEvent, 'SkillId', 'SegmentIndex', 'Index');
  const chains = group(t.SkillSegment, 'SkillId');
  for (const row of t.SkillSegment) {
    ref(row, 'SkillId', 'Skill');
    ref(row, 'Anim', 'Animation');
  }
  for (const skill of t.Skill) {
    const chain = chains.get(skill.Id) ?? [];
    if (!chain.length) report('NO_SEGMENT', skill, 'Id', `${skill.Id} 无技能段`);
    chain.sort((a, b) => a.Index - b.Index).forEach((row, i) => {
      if (row.Index !== String(i + 1)) report('SEGMENT_INDEX', row, 'Index', `${skill.Id} 此段应为 ${i + 1}`);
      const expected = i === chain.length - 1 ? 'end' : 'next';
      if (row.Chain !== expected) report('CHAIN', row, 'Chain', `${skill.Id} 第 ${row.Index} 段应为 ${expected}`);
    });
  }
  for (const row of t.SkillEvent) {
    positive(row, 'Index');
    if (ref(row, 'SkillId', 'Skill')) ref(row, 'SegmentIndex', 'SkillSegment', `${row.SkillId}#${row.SegmentIndex}`, segments);
  }
  for (const row of t.EnemyAttack) ref(row, 'EnemyId', 'Enemy');
  for (const row of t.Enemy) {
    for (const id of list(row.Attacks)) {
      const attack = ref(row, 'Attacks', 'EnemyAttack', id);
      if (attack && attack.EnemyId !== row.Id) report('OWNER', row, 'Attacks', `${id} 属于 ${attack.EnemyId}`);
    }
  }

  const levels = index(t.CharacterProgression, 'Level');
  const unlocks = new Set();
  for (const row of t.CharacterProgression) {
    for (const token of list(row.Unlocks)) {
      if (token.startsWith('skill.')) ref(row, 'Unlocks', 'Skill', token.slice(6));
      else if (token.startsWith('recipe.')) ref(row, 'Unlocks', 'Recipe', token.slice(7));
      else if (token !== 'equipment.accessory') report('UNLOCK', row, 'Unlocks', `未知解锁词 ${token}`);
      unlocks.add(token);
    }
  }
  for (const row of t.Item) {
    ref(row, 'RequiredLevel', 'CharacterProgression', row.RequiredLevel, levels);
    if (!['material', 'equipment'].includes(row.Kind)) report('KIND', row, 'Kind', `未知物品类别 ${row.Kind}`);
    for (const effect of list(row.EffectIds)) ref(row, 'EffectIds', 'Modifier', effect);
    if (row.RecipeId) {
      const recipe = ref(row, 'RecipeId', 'Recipe');
      if (recipe && recipe.OutputItem !== row.Id) report('OUTPUT', row, 'RecipeId', `${recipe.Id} 未产出 ${row.Id}`);
    }
  }
  function material(row, field, id) {
    const item = ref(row, field, 'Item', id);
    if (item && item.Kind !== 'material') report('MATERIAL', row, field, `${id} 不是材料`);
  }
  const costs = new Map();
  for (const row of [...t.Recipe, ...t.Enhancement]) {
    const amounts = new Map();
    for (const part of row.MaterialCosts.split('|')) {
      const [id, count, extra] = part.split(':').map(s => s.trim());
      if (!id || !integer(count) || extra !== undefined || amounts.has(id)) {
        report('COST', row, 'MaterialCosts', `成本格式错误或材料重复：${part}`);
        continue;
      }
      material(row, 'MaterialCosts', id);
      amounts.set(id, +count);
    }
    costs.set(row, amounts);
  }
  for (const row of t.Recipe) {
    const output = ref(row, 'OutputItem', 'Item');
    if (output && output.Kind !== 'equipment') report('OUTPUT', row, 'OutputItem', `${output.Id} 不是装备`);
    if (row.UnlockFlag) ref(row, 'UnlockFlag', 'CharacterProgression', row.UnlockFlag, unlocks);
  }
  index(t.Enhancement, 'ToLevel');
  const features = new Set([...unlocks].filter(id => !id.startsWith('skill.')));
  for (const row of t.Enhancement) features.add(`weapon.enhancement.${row.ToLevel}`);
  const rooms = index(t.DungeonRoom, 'Layer');
  for (const row of t.DungeonRoom) {
    positive(row, 'Layer');
    ref(row, 'RequiredLevel', 'CharacterProgression', row.RequiredLevel, levels);
    if (row.RequiredFlag && !features.has(row.RequiredFlag)) report('FLAG', row, 'RequiredFlag', `无解锁来源 ${row.RequiredFlag}`);
  }
  function checkEntry(row) {
    positive(row, 'Quantity');
    if (row.EntryKind === 'item') ref(row, 'Entry', 'Item');
    else if (row.EntryKind !== 'xp' || row.Entry !== 'xp') report('ENTRY', row, 'Entry', `无效奖励 ${row.EntryKind}:${row.Entry}`);
  }
  const drops = group(t.DropTable, 'Room');
  for (const row of t.DropTable) {
    ref(row, 'Room', 'DungeonRoom', row.Room, rooms);
    checkEntry(row);
    if (!/^\d+(\.\d+)?$/.test(row.Weight) || !(+row.Weight > 0) || !Number.isFinite(+row.Weight)) {
      report('WEIGHT', row, 'Weight', `无效掉落权重 ${row.Weight}`);
    }
    for (const key of ['Guarantee', 'FirstClearOnly']) {
      if (!['0', '1'].includes(row[key])) report('BOOLEAN', row, key, '应为 0 或 1');
    }
  }
  for (const row of t.DungeonRoom) {
    if (!drops.get(row.Layer)?.some(drop => !invalid.has(drop))) report('NO_DROP', row, 'Layer', `第 ${row.Layer} 层无有效掉落`);
  }
  const interactions = t.WorldInteractable;
  const flags = new Set(interactions.map(row => row.OutcomeFlag).filter(Boolean));
  for (const row of interactions) {
    ref(row, 'Area', 'WorldArea');
    if (row.RequirementKind === 'item') {
      material(row, 'RequirementValue', row.RequirementValue);
      positive(row, 'RequirementAmount');
    } else if (row.RequirementKind === 'flag') ref(row, 'RequirementFlag', 'WorldInteractable', row.RequirementFlag, flags);
    else if (row.RequirementKind === 'level') ref(row, 'RequirementAmount', 'CharacterProgression', row.RequirementAmount, levels);
    else if (row.RequirementKind !== 'none') report('REQUIREMENT', row, 'RequirementKind', `未知条件 ${row.RequirementKind}`);
  }
  for (const row of t.WorldRoute) {
    ref(row, 'Area', 'WorldArea');
    ref(row, 'Layer', 'DungeonRoom', row.Layer, rooms);
    for (const key of ['RequiredFlag', 'EntryFlag']) if (row[key]) ref(row, key, 'WorldInteractable', row[key], flags);
  }

  const quests = t.Quest ?? [], rewards = t.Reward ?? [];
  const claimants = index(quests, 'RewardId');
  const bundles = group(rewards, 'RewardId');
  index(quests, 'ResultFlag');
  for (const row of rewards) {
    ref(row, 'RewardId', 'Quest', row.RewardId, claimants);
    checkEntry(row);
  }
  for (const row of quests) {
    ref(row, 'EntryId', 'WorldInteractable');
    const bundle = bundles.get(row.RewardId);
    if (!bundle || bundle.some(item => invalid.has(item))) {
      report('NO_REWARD', row, 'RewardId', `${row.Id} 无完整有效的奖励包 “${row.RewardId}”`);
    }
  }

  // Upper bounds per item, not one jointly attainable inventory. A single random pool
  // can yield at most one row on first clear; never add mutually exclusive rolls.
  const supply = new Map(), sources = new Map();
  function grant(id, quantity, origin) {
    supply.set(id, (supply.get(id) ?? 0) + quantity);
    if (!sources.has(id)) sources.set(id, []);
    sources.get(id).push(origin);
  }
  // ProgressionService.NewProfile creates this specific sword outside the CSVs.
  const starter = byId.Item.get('worn_sword');
  if (starter?.Kind === 'equipment') grant(starter.Id, 1, 'NewProfile');
  else report('STARTER', starter ?? { table: 'Item', line: 0 }, 'Id', '新档装备 worn_sword 缺失或类型错误');
  for (const pool of drops.values()) {
    const random = new Map();
    for (const row of pool) {
      if (invalid.has(row) || row.EntryKind !== 'item' || invalid.has(rooms.get(row.Room))) continue;
      const limit = row.FirstClearOnly === '1' ? +row.Quantity : Infinity;
      if (row.Guarantee === '1') grant(row.Entry, limit, `drop:${row.Id}`);
      else if (limit > (random.get(row.Entry)?.limit ?? 0)) random.set(row.Entry, { limit, row });
    }
    for (const { limit, row } of random.values()) grant(row.Entry, limit, `roll:${row.Id}`);
  }

  // Unlock interactions and claim complete bundles once. A quest cannot be the only
  // source of its own entry fee; a different reachable quest may grant that fee.
  const opened = new Set(), activeFlags = new Set(), claimed = new Set();
  let changed;
  do {
    changed = false;
    for (const row of interactions) {
      if (invalid.has(row) || opened.has(row.Id)) continue;
      if (row.RequirementKind === 'item' && (supply.get(row.RequirementValue) ?? 0) < +row.RequirementAmount) continue;
      if (row.RequirementKind === 'flag' && !activeFlags.has(row.RequirementFlag)) continue;
      opened.add(row.Id);
      activeFlags.add(row.OutcomeFlag);
      changed = true;
    }
    for (const row of quests) {
      if (invalid.has(row) || !opened.has(row.EntryId) || claimed.has(row.RewardId)) continue;
      for (const item of bundles.get(row.RewardId)) {
        if (item.EntryKind === 'item') grant(item.Entry, +item.Quantity, `quest:${row.RewardId}`);
      }
      claimed.add(row.RewardId);
      changed = true;
    }
  } while (changed);
  for (const row of quests) {
    if (!invalid.has(row) && !opened.has(row.EntryId)) report('LOCKED_QUEST', row, 'EntryId', `${row.EntryId} 入口条件无来源或循环依赖`);
  }
  for (const [row, amounts] of costs) {
    if (invalid.has(row)) continue;
    let possible = true;
    for (const [id, needed] of amounts) {
      const available = supply.get(id) ?? 0;
      if (available < needed) {
        possible = false;
        report('INSUFFICIENT_SOURCE', row, 'MaterialCosts', `${id} 需求 ${needed}，最多 ${available}`);
      }
    }
    if (possible && row.table === 'Recipe') grant(row.OutputItem, 1, `recipe:${row.Id}`);
  }
  for (const row of t.Item) {
    if (!sources.has(row.Id)) report('NO_SOURCE', row, 'Id', `${row.Id} 无新档、有效掉落、可用配方或任务来源`);
  }
  summary.sources = Object.fromEntries(sources);
  return summary;
}

function main(args) {
  const root = fileURLToPath(new URL('../../../../', import.meta.url));
  const options = { referencesOnly: args.includes('--references-only'), requireQuests: args.includes('--require-quests') };
  if (args.some(arg => !['--references-only', '--require-quests', '--json'].includes(arg))) {
    console.error('用法：node validate.mjs [--references-only] [--require-quests] [--json]');
    return 2;
  }
  const result = validate(readProject(root), options);
  const errors = result.issues.filter(row => row.severity === 'error').length;
  const warnings = result.issues.filter(row => row.severity === 'warning').length;
  if (args.includes('--json')) console.log(JSON.stringify({ options, errors, warnings, ...result }, null, 2));
  else {
    console.log(Object.entries(result.tables).map(([name, count]) => `${name}:${count}`).join(' '));
    for (const { severity, code, file, line, field, message } of result.issues) {
      console.log(`[${severity}:${code}] ${file}${line ? ':' + line : ''} ${field} ${message}`);
    }
    const names = new Map(result.frames.map(frame => [frame.name, frame]));
    const frames = [...names.values()];
    if (result.referencesChecked) console.log(`逻辑帧 ${names.size}，唯一同名 PNG ${frames.filter(f => f.paths.length === 1).length}，缺图 ${frames.filter(f => !f.paths.length).length}，显式占位 ${frames.filter(f => f.placeholder).length}；不代表正式帧验收。`);
    else console.log('输入表不完整，未执行跨表和资源检查。');
    console.log(`${options.referencesOnly ? '仅引用诊断' : '内容检查'}：${errors} 错误，${warnings} 警告。`);
  }
  return errors ? 1 : 0;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === resolve(process.argv[1])) process.exitCode = main(process.argv.slice(2));
