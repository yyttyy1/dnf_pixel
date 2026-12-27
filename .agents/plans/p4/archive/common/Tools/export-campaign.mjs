#!/usr/bin/env node
// Four-chapter campaign only. The older scenes still use Tools/export-config.mjs.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

const root = fileURLToPath(new URL('../', import.meta.url));
const source = path.join(root, 'Config/Campaign');
function check(ok, why) { if (!ok) throw new Error(why); }
const split = value => value === '' ? [] : value.split('|');

// Column order is also the serialization order. No type inference from the first row.
const schemas = {
  animations: 'id frames:list frameMs:float loop:bool',
  skills: 'id name class kind mp:float cooldown:float charges:int target facing moveAllowed:bool interruptible:bool guard:bool overrideSlots:list',
  enemies: 'id name kind maxHp:float moveSpeed:float depthWeight:float radius:float depthRadius:float phaseThreshold:float attacks:list',
  enemyAttacks: 'id enemyId name shape warningMs:float activeMs:float recoveryMs:float damage:float rangeX:float rangeDepth:float speed:float interruptible:bool phase:int wallStun:bool',
  progression: 'id level:int expToNext:int baseHp:float baseMp:float baseAttack:float unlocks:list',
  equipmentSlots: 'slot name group level:int unlock:? legacySlot:?',
  firstClears: 'nodeId rewardId grants:costs blueprints:list optionalPool:int',
  ascensions: 'id item fromRank:int toRank:int name materialCosts:costs requiredLevel:int unlockFlag attackDelta:int',
  items: 'id name kind slot:? rarity requiredLevel:int baseStats:stats effectIds:list recipeId:?',
  recipes: 'id outputItem materialCosts:costs goldCost:int unlockFlag:? repeatable:bool',
  modifiers: 'id trigger condition:? operation value:float cap:float',
  dropTable: 'id room:int entryKind entry weight:float quantity:int guarantee:bool firstClearOnly:bool',
  dungeons: 'id layer:int name requiredLevel:int requiredFlag:? seedSalt:int',
  enhancements: 'fromLevel:int toLevel:int attackBonus:float materialCosts:costs goldCost:int successChance:float failureLoss',
  worldAreas: 'id name palette description backdrop boundsMinX:int boundsMinY:int boundsMaxX:int boundsMaxY:int entryX:int entryY:int',
  worldInteractables: 'id area kind name x:int y:int prompt requirementKind requirementValue:? requirementAmount:int requirementFlag:? outcomeKind outcomeValue outcomeFlag description confirmText:? successText',
  worldRoutes: 'id area name layer:int requiredChoice:? requiredFlag:? entryFlag:? mode description successText',
  chapterRooms: 'nodeId name areaId legacyDungeonId:? roomIndex:int',
  riftRules: 'nodeId instanceId mainAttackId openingMs:int drainMp:int',
};
const childTables = {
  skillSegments: 'skillId id anim durationScale:float carrier chain cancelWindow:float',
  skillEvents: 'skillId segmentId at:float type active:bool shape size:vec offset:vec damage:float hitstopMs:float',
  chapterSpawns: 'nodeId enemyId instanceId x:float y:float',
  chapterEntrances: 'nodeId route worldRouteId priorClaims:list priorClears:list',
};
const campaignTables = {
  Ledger: ['RewardRow', 'RewardId Trigger Kind XP:int Required:int RepeatPolicy'],
  Routes: ['RouteRow', 'Route WorldRouteId Step:int Trigger RewardId GrantMode'],
  Regions: ['RegionLink', 'Chapter AreaId EntryId EntryLevel:int ExitLevel:int'],
  Nodes: ['NodeLink', 'NodeId AreaId EncounterKind Next:? Side:? RewardIds Name VisibleReturn RequiredLevel:int'],
  Rules: ['TrialRules', 'Node RequiredLevel:int Clear ClearReward CloseReward MaxHp:float MaxMp:float AttackScale:float Defense:float BossHp:float SpawnX:int CenterY:int TargetRadius:int PulseDamage:float'],
  Cues: ['Cue', 'Kind Name OpenTick:int LastTick:int PulseEvery:int TargetX:int FarX:int DepthOffset:int'],
};

function parse(value, type, at) {
  const problem = `${at} 值无效：${value}`;
  check(value.trim() === value && !/[\u0000-\u001f\u0085\u2028\u2029]/.test(value), problem);
  if (type === '?') return value;
  if (!type) { check(value, problem); return value; }
  if (type === 'bool') { check(['true', 'false'].includes(value), problem); return value === 'true'; }
  if (type === 'float' || type === 'int') {
    const num = Number(value);
    check(/^-?\d+(?:\.\d+)?$/.test(value) && Number.isFinite(Math.fround(num)), problem);
    if (type === 'int') check(Number.isInteger(num) && num >= -2147483648 && num <= 2147483647, problem);
    return num;
  }
  const parts = split(value);
  check(parts.every(v => v && v === v.trim()), problem);
  if (type === 'list') return parts;
  if (type === 'vec') { check(parts.length === 2, problem); return parts.map(v => parse(v, 'float', at)); }
  const keys = new Set();
  return parts.map(pair => {
    const [key, v, extra] = pair.split(':');
    check(key && !keys.has(key) && extra === undefined && v, problem);
    keys.add(key);
    if (type === 'stats') return {stat: key, value: parse(v, 'float', at)};
    const quantity = parse(v, 'int', at);
    check(type === 'costs' && quantity > 0, problem);
    return {itemId: key, quantity};
  });
}

function read(name, schema) {
  const filename = name[0].toUpperCase() + name.slice(1) + '.csv';
  const columns = schema.split(' ').map(s => s.split(':'));
  const lines = new TextDecoder('utf8', {fatal:true}).decode(fs.readFileSync(path.join(source, filename))).split(/\r?\n/);
  const header = columns.map(([k]) => k).join(',');
  check(lines.shift() === header, `${filename} 表头应为 ${header}`);
  if (lines.at(-1) === '') lines.pop();
  check(lines.length, `${filename} 无数据`);
  return lines.map((line, i) => {
    // One record per line. Double quotes and commas in dialogue must be escaped as CSV.
    const at = `${filename}:${i + 2}`;
    const cell = /(?:"((?:[^"]|"")*)"|([^",]*)),/y;
    const row = {};
    for (const [key, type] of columns) {
      const match = cell.exec(line + ',');
      check(match, `${at} ${key} 缺列或引号错误`);
      row[key] = parse(match[1]?.replaceAll('""', '"') ?? match[2], type, `${at} ${key}`);
    }
    check(cell.lastIndex === line.length + 1, `${at} 多余列`);
    return row;
  });
}

function index(rows, field, table) {
  const byKey = new Map();
  for (const row of rows) {
    const key = typeof field === 'function' ? field(row) : row[field];
    check(!byKey.has(key), `${table} 重复：${key}`);
    byKey.set(key, row);
  }
  return byKey;
}

function assemble(data, children) {
  const skills = index(data.skills, 'id', 'Skills');
  const rooms = index(data.chapterRooms, 'nodeId', 'ChapterRooms');
  const segments = new Map();
  for (const skill of data.skills) {
    const {overrideSlots} = skill;
    delete skill.overrideSlots;
    Object.assign(skill, {segments: [], overrideSlots});
  }
  for (const {skillId, id, anim, durationScale, carrier, chain, cancelWindow} of children.skillSegments) {
    const key = `${skillId}/${id}`;
    check(skills.has(skillId) && !segments.has(key), `SkillSegments 不存在的技能或段重复：${key}`);
    const segment = {id, anim, durationScale, carrier, events: [], chain, cancelWindow};
    skills.get(skillId).segments.push(segment);
    segments.set(key, segment);
  }
  for (const {skillId, segmentId, ...event} of children.skillEvents) {
    const segment = segments.get(`${skillId}/${segmentId}`);
    check(segment, `SkillEvents 段不存在：${skillId}/${segmentId}`);
    segment.events.push(event);
  }
  for (const room of data.chapterRooms) Object.assign(room, {spawns: [], entrances: []});
  for (const [field, rows] of [['spawns', children.chapterSpawns], ['entrances', children.chapterEntrances]]) {
    for (const {nodeId, ...entry} of rows) {
      check(rooms.has(nodeId), `${field} 关卡不存在：${nodeId}`);
      rooms.get(nodeId)[field].push(entry);
    }
  }
}

function validate(data, tables) {
  const ids = {};
  for (const [table, rows] of Object.entries(data)) {
    if ('id' in rows[0]) ids[table] = index(rows, 'id', table);
  }
  for (const a of data.animations) check(a.frameMs > 0 && a.frames.length, `动画缺帧：${a.id}`);
  for (const s of data.skills) {
    check(s.charges > 0 && s.mp >= 0 && s.cooldown >= 0 && s.segments.length, `技能参数：${s.id}`);
    for (const [i, seg] of s.segments.entries()) {
      const key = `${s.id}/${seg.id}`;
      check(ids.animations.has(seg.anim) && seg.durationScale > 0 && seg.cancelWindow >= 0 && seg.cancelWindow <= 1 &&
        seg.chain === (i === s.segments.length - 1 ? 'end' : 'next'), `技能段错误：${key}`);
      let last = 0;
      for (const evt of seg.events) {
        check(evt.at >= last && evt.at <= 1 && evt.type === 'hitbox' && evt.shape === 'rect' &&
          evt.size.every(n => n > 0) && evt.damage >= 0 && evt.hitstopMs >= 0, `命中事件错误：${key} @${evt.at}`);
        last = evt.at;
      }
    }
  }
  for (const enemy of data.enemies) {
    check(enemy.maxHp > 0 && enemy.moveSpeed >= 0 && enemy.radius > 0 && enemy.depthRadius > 0 &&
      enemy.phaseThreshold >= 0 && enemy.phaseThreshold < 1 && enemy.attacks.length &&
      new Set(enemy.attacks).size === enemy.attacks.length, `怪物参数：${enemy.id}`);
    for (const id of enemy.attacks) check(ids.enemyAttacks.get(id)?.enemyId === enemy.id, `招式归属：${enemy.id}/${id}`);
  }
  for (const a of data.enemyAttacks) {
    check(ids.enemies.get(a.enemyId)?.attacks.includes(a.id) && [1, 2].includes(a.phase) &&
      [a.warningMs, a.activeMs, a.recoveryMs, a.rangeX, a.rangeDepth].every(n => n > 0) &&
      a.damage >= 0 && a.speed >= 0, `招式参数或归属：${a.id}`);
  }

  const slots = index(data.equipmentSlots, 'slot', 'EquipmentSlots');
  const expected = 'weapon top shoulder bottom belt boots bracelet necklace ring sub_equipment magic_stone earring'.split(' ');
  check(expected.length === slots.size && expected.every(k => slots.has(k)), '装备槽与 EquipmentPreset 不符');
  const cap = 50;
  check(data.progression.length === cap, `需要连续 ${cap} 级成长`);
  const unlocks = new Set();
  const xp = [0, 0];
  for (const [i, row] of data.progression.entries()) {
    check(row.level === i + 1 && (i === cap - 1 ? row.expToNext === 0 : row.expToNext > 0) &&
      row.baseHp > 0 && row.baseMp > 0 && row.baseAttack > 0, `成长参数：Lv.${i + 1}`);
    xp.push(xp.at(-1) + row.expToNext);
    for (const flag of row.unlocks) {
      check(!unlocks.has(flag) && (!flag.startsWith('skill.') || ids.skills.has(flag.slice(6))), `解锁重复或技能不存在：${flag}`);
      unlocks.add(flag);
    }
  }
  check(xp.at(-1) <= 2147483647, '累计经验超出 Int32');
  for (const s of data.skills) check(unlocks.has(`skill.${s.id}`), `技能没有可用解锁等级：${s.id}`);
  for (const s of data.equipmentSlots) check(s.unlock ? data.progression[s.level - 1]?.unlocks.includes(s.unlock) : s.level === 1, `槽位解锁：${s.slot}`);
  for (const i of data.items) {
    check(i.requiredLevel >= 1 && i.requiredLevel <= cap && (i.kind === 'equipment' ? slots.has(i.slot) : i.kind === 'material' && !i.slot), `物品参数：${i.id}`);
    check(!i.recipeId || ids.recipes.get(i.recipeId)?.outputItem === i.id, `物品配方：${i.id}`);
    for (const effect of i.effectIds) check(ids.modifiers.has(effect), `物品效果：${i.id}/${effect}`);
  }
  const layers = index(data.dungeons, 'layer', 'Dungeons');
  for (const d of data.dropTable) check(layers.has(d.room) && d.quantity > 0 && d.weight > 0 &&
    (d.entryKind === 'xp' ? d.entry === 'xp' : d.entryKind === 'item' && ids.items.has(d.entry)), `掉落表：${d.id}`);
  const clears = index(data.firstClears, 'nodeId', 'FirstClears');
  const ledger = index(tables.Ledger, 'RewardId', 'Ledger');
  index(tables.Ledger, 'Trigger', 'Ledger');
  for (const c of data.firstClears) {
    check(ledger.get(c.rewardId)?.Trigger === `clear:${c.nodeId}` && (c.optionalPool === 0 || layers.has(c.optionalPool)), `首通权益：${c.nodeId}`);
    for (const g of c.grants) check(ids.items.has(g.itemId), `首通物品：${c.nodeId}/${g.itemId}`);
    for (const flag of c.blueprints) { check(!unlocks.has(flag), `图纸重复：${flag}`); unlocks.add(flag); }
  }
  for (const row of [...data.recipes, ...data.ascensions, ...data.enhancements]) {
    const key = row.id ?? `+${row.toLevel}`;
    check(!row.unlockFlag || unlocks.has(row.unlockFlag), `解锁条件不存在：${key}`);
    check(row.materialCosts.length && row.materialCosts.every(c => ids.items.get(c.itemId)?.kind === 'material') &&
      (row.goldCost ?? 0) >= 0, `材料或金币：${key}`);
  }
  for (const r of data.recipes) check(ids.items.get(r.outputItem)?.recipeId === r.id, `配方产物：${r.id}`);
  index(data.ascensions, a => `${a.item}/${a.fromRank}`, 'Ascensions');
  for (const a of data.ascensions) check(ids.items.get(a.item)?.kind === 'equipment' && a.requiredLevel >= 1 && a.requiredLevel <= cap && a.fromRank >= 0 && a.toRank === a.fromRank + 1, `升阶：${a.id}`);
  for (const [i, e] of data.enhancements.entries()) check(e.fromLevel === i && e.toLevel === i + 1 && e.successChance > 0 && e.successChance <= 1 && e.failureLoss === 'materials_only', `强化：+${i + 1}`);
  for (const r of data.worldRoutes) check(ids.worldAreas.has(r.area) && layers.has(r.layer), `世界路线：${r.id}`);
  for (const t of data.worldInteractables) {
    const a = ids.worldAreas.get(t.area);
    check(a && t.x >= a.boundsMinX && t.x <= a.boundsMaxX && t.y >= a.boundsMinY && t.y <= a.boundsMaxY, `地标越界：${t.id}`);
    if (t.requirementKind === 'item') check(ids.items.has(t.requirementValue) && t.requirementAmount > 0, `地标物品：${t.id}`);
  }

  const rooms = index(data.chapterRooms, 'nodeId', 'ChapterRooms');
  const rifts = index(data.riftRules, r => `${r.nodeId}/${r.instanceId}`, 'RiftRules');
  index(data.chapterRooms, 'roomIndex', 'ChapterRooms');
  check(rooms.size === 16 && clears.size === rooms.size, '四章共需 16 场战斗及对应首通奖励');
  for (const room of data.chapterRooms) {
    const id = room.nodeId;
    check(/^C[1-4]-0[1-4]$/.test(id) && clears.has(id) && room.spawns.length && room.roomIndex >= 0 && room.roomIndex < 16 &&
      (!room.legacyDungeonId || ids.dungeons.has(room.legacyDungeonId)), `关卡参数：${id}`);
    index(room.spawns, 'instanceId', id);
    for (const spawn of room.spawns) {
      const key = `${id}/${spawn.instanceId}`;
      const enemy = ids.enemies.get(spawn.enemyId);
      check(enemy && spawn.x >= 68 && spawn.x <= 1126 && spawn.y >= 424 && spawn.y <= 582, `出生点或怪物：${key}`);
      if (id.startsWith('C3')) {
        const r = rifts.get(key);
        check(r && enemy.attacks.includes(r.mainAttackId) && r.openingMs >= 0 && r.drainMp >= 0, `潮汐规则：${key}`);
        rifts.delete(key);
      }
    }
    if (id.startsWith('C1')) {
      const entrances = index(room.entrances, 'route', id);
      const required = id === 'C1-04' ? ['standard', 'bridge', 'clock'] : ['standard'];
      check(ids.worldAreas.has(room.areaId) && required.every(r => entrances.has(r)) && entrances.size === required.length, `首章入口：${id}`);
    }
    for (const e of room.entrances) check(ids.worldRoutes.has(e.worldRouteId) && e.priorClaims.every(k => ledger.has(k)) &&
      e.priorClears.every(k => k.startsWith('clear:') && rooms.has(k.slice(6)) && k.slice(6) < id), `前置条件：${id}/${e.route}`);
  }
  check(rifts.size === 0, `多余潮汐规则：${[...rifts.keys()]}`);
  validateJourney(tables, rooms, ledger, xp, ids, cap);
}

function validateJourney(t, rooms, ledger, xp, ids, cap) {
  const nodes = index(t.Nodes, 'NodeId', 'Nodes');
  const areas = index(t.Regions, 'AreaId', 'Regions');
  const hints = index(t.Hints, 'NodeId', 'Hints');
  const rule = t.Rules[0];
  check(t.Rules.length === 1 && rule.Node === 'ENDGAME_TRIAL' && rule.RequiredLevel === cap && rule.Clear === 'C4-04' &&
    ledger.get(rule.ClearReward)?.Trigger === `clear:${rule.Clear}` && rule.MaxHp > 0 && rule.MaxMp >= ids.skills.get('swordsman_break').mp &&
    rule.AttackScale > 0 && rule.Defense >= 0 && rule.Defense <= 75 && rule.BossHp > 0 && rule.TargetRadius > 0 && rule.PulseDamage > 0, '终局规则不符合 TrialRoom');
  check(t.Cues.map(c => c.Kind).join(' ') === 'Beat Beat Drain Fold Fold Core', '试炼节拍顺序错误');
  for (const c of t.Cues) check(c.OpenTick >= 1 && c.OpenTick <= c.LastTick && (c.Kind === 'Drain' ? c.PulseEvery > 0 : c.PulseEvery === 0) &&
    (c.Kind !== 'Fold' || (c.TargetX !== c.FarX && c.DepthOffset !== 0)) && [c.TargetX, c.FarX].every(x => x >= 68 && x <= 1126) &&
    rule.CenterY - Math.abs(c.DepthOffset) >= 424 && rule.CenterY + Math.abs(c.DepthOffset) <= 582, `终局节拍：${c.Name}`);

  for (const row of ledger.values()) check(row.XP > 0 && row.RepeatPolicy === 'once' && row.Required === (row.Kind === 'hidden' ? 0 : 1), `奖励策略：${row.RewardId}`);
  check(t.Regions.find(r => r.Chapter === 'C4')?.ExitLevel === cap &&
    t.Nodes.every(n => n.RequiredLevel >= 1 && n.RequiredLevel <= cap), '地区等级越界');
  const reached = new Set();
  const entry = t.Regions.find(r => r.Chapter === 'C2')?.EntryId;
  for (const region of t.Regions) check(nodes.get(region.EntryId)?.AreaId === region.AreaId && nodes.get(region.EntryId).RequiredLevel === region.EntryLevel, `地区入口：${region.Chapter}`);
  // Traverse every route without side rewards, and require all mandatory grants exactly once.
  function visit(id, seen, claims, earned) {
    if (id === rule.Node) {
      check(earned >= xp[cap] && claims.has(rule.ClearReward) && claims.has(rule.CloseReward), '终局等级或前置奖励不足');
      for (const r of ledger.values()) check(!r.Required || claims.has(r.RewardId), `缺少必得奖励：${r.RewardId}`);
      return;
    }
    const n = nodes.get(id);
    check(n && !seen.has(id) && hints.has(id) && n.RequiredLevel > 0 && earned >= xp[n.RequiredLevel], `路线断裂、循环、缺少提示或等级不足：${id}`);
    reached.add(id);
    const region = areas.get(n.AreaId);
    const rewards = split(n.RewardIds);
    const branch = n.EncounterKind === 'branch';
    check(region && id.startsWith(region.Chapter + '-') && rewards.length === (branch ? 1 : 2) &&
      (branch || (rooms.get(id)?.areaId === n.AreaId && ledger.get(rewards[0])?.Trigger === `clear:${id}`)) &&
      ledger.get(rewards.at(-1))?.Trigger.startsWith('claim:'), `节点奖励或地区：${id}`);
    for (const k of rewards) {
      check(!claims.has(k) && ledger.get(k)?.Required, `重复奖励或依赖支线：${k}`);
      claims.add(k);
      earned += ledger.get(k).XP;
    }
    if (n.Side) {
      const side = nodes.get(n.Side);
      check(side?.EncounterKind === 'hidden' && !side.Next && !side.Side && side.AreaId === n.AreaId &&
        ledger.get(side.RewardIds)?.Trigger === `resolve:${side.NodeId}`, `隐藏路线：${id}`);
      reached.add(side.NodeId);
    }
    const next = split(n.Next);
    if (next.length === 2) {
      const [a, b] = next.map(k => nodes.get(k));
      check(a?.EncounterKind === 'branch' && b?.EncounterKind === 'branch' && a !== b && a.Next === b.Next &&
        a.RewardIds === b.RewardIds && a.AreaId === n.AreaId && b.AreaId === n.AreaId, `支路必须汇合并共享权益：${id}`);
    } else {
      const target = nodes.get(n.Next);
      check(next.length === 1 && (n.EncounterKind === 'boss'
        ? (id === rule.Clear ? n.Next === rule.Node : target && target.RequiredLevel === region.ExitLevel && areas.get(target.AreaId)?.EntryId === n.Next)
        : target?.AreaId === n.AreaId), `主线出口：${id}`);
    }
    for (const to of next) visit(to, new Set(seen).add(id), new Set(claims), earned);
  }
  check(t.Routes.length === 27, '首章三条路线各需 9 步');
  for (const route of ['standard', 'bridge', 'clock']) {
    const claims = new Set(), cleared = new Set();
    let earned = 0;
    const steps = t.Routes.filter(r => r.Route === route);
    check(steps.length === 9, `首章路线长度：${route}`);
    for (const [i, step] of steps.entries()) {
      const reward = ledger.get(step.RewardId);
      const backfill = route !== 'standard' && i >= 2 && i <= 5;
      check(reward?.Required && !claims.has(step.RewardId) && step.Step === i + 1 &&
        (ids.worldRoutes.get(step.WorldRouteId)?.requiredChoice ?? null) === (route === 'standard' ? '' : route) &&
        step.GrantMode === (backfill ? 'backfill' : 'direct') && step.Trigger === (backfill ? 'claim:route_survey' : reward.Trigger), `首章路线：${route}/${i + 1}`);
      if (step.Trigger.startsWith('clear:')) {
        const room = rooms.get(step.Trigger.slice(6));
        const entrance = room?.entrances.find(e => e.route === (step.Step === 1 ? 'standard' : route));
        check(entrance && (step.Step === 1 || entrance.worldRouteId === step.WorldRouteId) &&
          entrance.priorClaims.every(k => claims.has(k)) && entrance.priorClears.every(k => cleared.has(k)), `首章入口不可达：${route}/${step.Trigger}`);
        cleared.add(step.Trigger);
      }
      claims.add(step.RewardId);
      earned += reward.XP;
    }
    visit(entry, new Set(), claims, earned);
  }
  check(reached.size === nodes.size, '地区存在不可达节点');
}

function renderTables(tables) {
  const lines = ['using DnfPixel.World; using M4.SoloTrial; using M4.ClaimPrototype;',
    'namespace DnfPixel.Adventure { internal static class CampaignTables {'];
  for (const [name, [type, schema]] of Object.entries(campaignTables)) {
    const floats = new Set(schema.split(' ').filter(k => k.endsWith(':float')).map(k => k.split(':')[0]));
    lines.push(`internal static readonly ${type}[] ${name} = {`);
    for (const row of tables[name]) {
      const values = Object.entries(row).map(([key, value]) => {
        let literal = JSON.stringify(value);
        if (name === 'Cues' && key === 'Kind') literal = 'Mechanic.' + value;
        if (floats.has(key)) literal = (Number.isInteger(value) ? value.toFixed(1) : value.toString()) + 'f';
        return `${key} = ${literal}`;
      });
      lines.push(`new ${type} { ${values.join(', ')} },`);
    }
    lines.push('};');
  }
  lines.push('internal static string Hint(string node) { switch (node) {');
  for (const {NodeId, Hint} of tables.Hints) lines.push(`case ${JSON.stringify(NodeId)}: return ${JSON.stringify(Hint)};`);
  lines.push('default: return ""; } } } }', '');
  return lines.join('\n');
}

function main() {
  const {values: opt} = parseArgs({options: {
    check: {type:'boolean'}, verify: {type:'boolean'}, tables: {type:'boolean'}, out: {type:'string'},
  }});
  check(!(opt.check && opt.verify), '--check 与 --verify 互斥');
  const load = definitions => Object.fromEntries(Object.entries(definitions).map(([name, schema]) => [name, read(name, schema)]));
  const data = load(schemas);
  assemble(data, load(childTables));
  const tables = Object.fromEntries(Object.entries(campaignTables).map(([name, [, schema]]) => [name, read(name, schema)]));
  tables.Hints = read('Hints', 'NodeId Hint');
  validate(data, tables);
  const text = opt.tables ? renderTables(tables) : JSON.stringify(data, null, 2) + '\n';
  const output = opt.out ? path.resolve(opt.out) : path.join(root, opt.tables ? 'Assets/Campaign/Runtime/Adventure/CampaignTables.cs' : 'Assets/Data/Campaign.json');
  console.log(`校验通过：等级 ${data.progression.length}，技能 ${data.skills.length}，怪物 ${data.enemies.length}，招式 ${data.enemyAttacks.length}，关卡 ${data.chapterRooms.length}，装备槽 ${data.equipmentSlots.length}，奖励 ${tables.Ledger.length}，试炼节拍 ${tables.Cues.length}`);
  if (opt.check) return;
  if (opt.verify) {
    check(fs.readFileSync(output, 'utf8').replaceAll('\r\n', '\n') === text, `导出物与表源不符：${output}`);
    console.log(`一致：${output}`);
    return;
  }
  check(path.extname(output).toLowerCase() === (opt.tables ? '.cs' : '.json') && !['combatconfig.json', 'config.json'].includes(path.basename(output).toLowerCase()), '导出目标应为独立的 .json 或 .cs，不能覆盖旧配置');
  fs.mkdirSync(path.dirname(output), {recursive:true});
  const temp = `${output}.${process.pid}.tmp`;
  const fd = fs.openSync(temp, 'wx');
  try {
    try { fs.writeFileSync(fd, text); } finally { fs.closeSync(fd); }
    fs.renameSync(temp, output);
  } finally {
    fs.rmSync(temp, {force:true});
  }
  console.log(`导出：${output} (${Buffer.byteLength(text)} bytes)`);
}

try { main(); } catch (error) {
  console.error(`四章配置失败：${error.message}`);
  process.exitCode = 1;
}
