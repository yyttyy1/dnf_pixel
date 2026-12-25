#!/usr/bin/env node
/**
 * Tools/export-config.mjs
 * 配置表导出：Config/*.csv → prototype/data/config.json + config.js、Assets/Data/CombatConfig.json
 *
 * 用法：
 *   node Tools/export-config.mjs            导出
 *   node Tools/export-config.mjs --check    只校验，不写文件
 *
 * 规则（沿用 CollectionSand 导表惯例）：
 *   - 表头必须按顺序匹配
 *   - Id 唯一、枚举/数值范围/引用完整性全部校验
 *   - 任何校验失败 → 打印原因、exit 1、不覆盖已有导出结果
 *   - 校验全部通过后一次性写出
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const CONFIG_DIR = path.join(ROOT, 'Config');
const OUT_DIR = path.join(ROOT, 'prototype', 'data');
const UNITY_DIR = path.join(ROOT, 'Assets', 'Data');
const CHECK_ONLY = process.argv.includes('--check');
const MAX_LEVEL = 90;
const INT_MAX = 2147483647;

class TableError extends Error {}
function fail(message) { throw new TableError(message); }

/* ============================ CSV 解析 ============================ */

function parseCsv(text) {
  if (text.charCodeAt(0) === 0xfeff) text = text.slice(1);
  const rows = [];
  let row = [];
  let field = '';
  let inQuotes = false;
  let line = 1;
  let rowStartLine = 1;

  const pushRow = () => {
    row.push(field);
    field = '';
    // 过滤纯空行
    if (!(row.length === 1 && row[0].trim() === '')) {
      rows.push({ fields: row, line: rowStartLine });
    }
    row = [];
  };

  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') { field += '"'; i += 1; }
        else inQuotes = false;
      } else {
        field += ch;
        if (ch === '\n') line += 1;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ',') {
      row.push(field);
      field = '';
    } else if (ch === '\r') {
      // 忽略 CR，按 LF 换行
    } else if (ch === '\n') {
      pushRow();
      line += 1;
      rowStartLine = line;
    } else {
      field += ch;
    }
  }
  if (field !== '' || row.length > 0) pushRow();
  return rows;
}

/* ============================ 表加载与取值 ============================ */

function loadTable(file, headers) {
  const full = path.join(CONFIG_DIR, file);
  if (!fs.existsSync(full)) fail(`找不到配置表: Config/${file}`);
  const raw = fs.readFileSync(full, 'utf8');
  const rows = parseCsv(raw);
  if (rows.length === 0) fail(`Config/${file} 是空表（至少需要表头）`);

  const head = rows[0].fields.map((s) => s.trim());
  if (head.length !== headers.length || head.some((h, i) => h !== headers[i])) {
    fail(
      `Config/${file} 表头必须按顺序为：\n    期望：${headers.join(',')}\n    实际：${head.join(',')}`
    );
  }

  const out = [];
  for (let i = 1; i < rows.length; i++) {
    const r = rows[i];
    const ctx = `Config/${file} 第 ${r.line} 行`;
    if (r.fields.length !== headers.length) {
      fail(`${ctx}：列数 ${r.fields.length}，应为 ${headers.length}（缺列或多列）`);
    }
    const obj = { __line: r.line };
    headers.forEach((h, j) => { obj[h] = r.fields[j].trim(); });
    out.push(obj);
  }
  return out;
}

function toNumber(value, ctx) {
  if (!/^-?\d+(\.\d+)?$/.test(value)) fail(`${ctx}：应为数字，实际为 "${value}"`);
  return Number(value);
}

function toInt(value, ctx) {
  if (!/^-?\d+$/.test(value)) fail(`${ctx}：应为整数，实际为 "${value}"`);
  return Number(value);
}

function toBool01(value, ctx) {
  if (value === '1') return true;
  if (value === '0') return false;
  fail(`${ctx}：只能填 0 或 1，实际为 "${value}"`);
}

function toEnum(value, allowed, ctx) {
  if (!allowed.includes(value)) fail(`${ctx}：只能填 ${allowed.join(' / ')}，实际为 "${value}"`);
  return value;
}

function splitList(value) {
  return value.split('|').map((s) => s.trim()).filter(Boolean);
}

/* ============================ 各表定义 ============================ */

const ANIM_HEAD = ['Id', 'Frames', 'FrameMs', 'Loop', 'Note'];
const SKILL_HEAD = ['Id', 'Name', 'Class', 'Kind', 'Cooldown', 'Mp', 'Charges', 'Target', 'Facing', 'MoveAllowed', 'Interruptible', 'Guard', 'OverrideSlots', 'Note'];
const SEG_HEAD = ['SkillId', 'Index', 'Id', 'Anim', 'DurationScale', 'Carrier', 'Chain', 'CancelWindow'];
const EVENT_HEAD = ['SkillId', 'SegmentIndex', 'Index', 'At', 'Type', 'Shape', 'SizeW', 'SizeH', 'OffsetX', 'OffsetY', 'Damage', 'HitstopMs', 'Active', 'Ref'];
const ENEMY_HEAD = ['Id', 'Name', 'Kind', 'MaxHp', 'MoveSpeed', 'DepthWeight', 'Radius', 'DepthRadius', 'PhaseThreshold', 'Attacks', 'Note'];
const ATTACK_HEAD = ['EnemyId', 'Id', 'Name', 'Shape', 'WarningMs', 'ActiveMs', 'RecoveryMs', 'Damage', 'RangeX', 'RangeDepth', 'Speed', 'Interruptible', 'Phase', 'WallStun', 'Note'];
const PROGRESSION_HEAD = ['Id', 'Level', 'ExpToNext', 'BaseHp', 'BaseMp', 'BaseAttack', 'Unlocks'];
const ITEM_HEAD = ['Id', 'Name', 'Kind', 'Slot', 'Rarity', 'RequiredLevel', 'BaseStats', 'EffectIds', 'RecipeId'];
const RECIPE_HEAD = ['Id', 'OutputItem', 'MaterialCosts', 'GoldCost', 'UnlockFlag', 'Repeatable'];
const MODIFIER_HEAD = ['Id', 'Trigger', 'Condition', 'Operation', 'Value', 'Cap'];
const DROP_HEAD = ['Id', 'Room', 'EntryKind', 'Entry', 'Weight', 'Quantity', 'Guarantee', 'FirstClearOnly'];
const DUNGEON_HEAD = ['Id', 'Layer', 'Name', 'RequiredLevel', 'RequiredFlag', 'SeedSalt'];
const ENHANCEMENT_HEAD = ['FromLevel', 'ToLevel', 'AttackBonus', 'MaterialCosts', 'GoldCost', 'SuccessChance', 'FailureLoss'];
const WORLD_AREA_HEAD = ['Id', 'Name', 'Palette', 'Description', 'Bounds', 'EntryX', 'EntryY', 'Backdrop'];
const WORLD_INTERACTABLE_HEAD = ['Id', 'Area', 'Kind', 'Name', 'X', 'Y', 'Prompt', 'RequirementKind', 'RequirementValue', 'RequirementAmount', 'RequirementFlag', 'OutcomeKind', 'OutcomeValue', 'OutcomeFlag', 'Description', 'ConfirmText', 'SuccessText'];
const WORLD_ROUTE_HEAD = ['Id', 'Area', 'Name', 'Layer', 'RequiredChoice', 'RequiredFlag', 'EntryFlag', 'Mode', 'Description', 'SuccessText'];

const KINDS = ['active', 'passive', 'buff', 'summon'];
const TARGETS = ['direction', 'enemy', 'self', 'ground'];
const FACINGS = ['cursor', 'target', 'input'];
const CHAINS = ['next', 'end'];
const EVENT_TYPES = ['hitbox', 'vfx', 'sfx', 'lunge', 'invuln', 'projectile'];
const SHAPES = ['rect', 'circle'];
const ENEMY_KINDS = ['watcher', 'thrower', 'boss'];
const ENEMY_SHAPES = ['circle', 'line'];
const ITEM_KINDS = ['equipment', 'material'];
import { EQUIPMENT_SLOTS, buildEquipmentSlots, validatePresets } from './slot-schema.mjs';
import { buildCampaign } from './campaign.mjs';
const RARITIES = ['common', 'rare', 'artifact', 'legendary', 'epic'];
const STAT_NAMES = ['MaxHp', 'MaxMp', 'Attack', 'Defense'];
const MODIFIER_TRIGGERS = ['Build', 'BasicHit', 'ChaseHit', 'PerfectBlock'];
const MODIFIER_OPERATIONS = [
  'AddMaxHp', 'AddMaxMp', 'AddAttack', 'DamageReduction',
  'DamageTakenPercent', 'CooldownReductionPercent', 'RestoreMp',
  'RefundCooldownMs', 'EmpowerNextBreakPercent',
];
const DROP_ENTRY_KINDS = ['item', 'xp'];
const WORLD_PALETTES = ['town', 'mountain', 'tower'];
const WORLD_BACKDROPS = ['town', 'battle_mountain', 'battle_tower'];
const WORLD_INTERACTABLE_KINDS = ['facility', 'repair', 'clue', 'npc'];
const WORLD_REQUIREMENT_KINDS = ['none', 'item', 'flag', 'level'];
const WORLD_OUTCOME_KINDS = ['panel', 'rest', 'repair', 'clue', 'none'];
const WORLD_CHOICES = ['', 'bridge', 'clock'];
const WORLD_ROUTE_MODES = ['standard', 'boss_direct', 'boss_bell'];

/* ============================ 构建 ============================ */

function buildAnimations() {
  const rows = loadTable('Animation.csv', ANIM_HEAD);
  const animations = {};
  for (const r of rows) {
    const ctx = `Config/Animation.csv 第 ${r.__line} 行`;
    const id = r.Id;
    if (!id) fail(`${ctx}：Id 不能为空`);
    if (animations[id]) fail(`${ctx}：Id "${id}" 重复`);
    const frames = splitList(r.Frames);
    if (frames.length === 0) fail(`${ctx}：Frames 至少要有 1 帧（多帧用 | 分隔）`);
    const frameMs = toNumber(r.FrameMs, `${ctx} FrameMs`);
    if (frameMs <= 0) fail(`${ctx}：FrameMs 必须 > 0`);
    const loop = toBool01(r.Loop, `${ctx} Loop`);
    animations[id] = { frames, frameMs, loop };
  }
  return animations;
}

function buildSkills() {
  const rows = loadTable('Skill.csv', SKILL_HEAD);
  const skills = {};
  for (const r of rows) {
    const ctx = `Config/Skill.csv 第 ${r.__line} 行`;
    const id = r.Id;
    if (!id) fail(`${ctx}：Id 不能为空`);
    if (skills[id]) fail(`${ctx}：Id "${id}" 重复`);
    if (!r.Name) fail(`${ctx}：Name 不能为空`);
    if (!r.Class) fail(`${ctx}：Class 不能为空`);
    const kind = toEnum(r.Kind, KINDS, `${ctx} Kind`);
    const cooldown = toNumber(r.Cooldown, `${ctx} Cooldown`);
    if (cooldown < 0) fail(`${ctx}：Cooldown 不能为负`);
    const mp = toNumber(r.Mp, `${ctx} Mp`);
    if (mp < 0) fail(`${ctx}：Mp 不能为负`);
    const charges = toInt(r.Charges, `${ctx} Charges`);
    if (charges < 1) fail(`${ctx}：Charges 至少为 1`);
    const target = toEnum(r.Target, TARGETS, `${ctx} Target`);
    const facing = toEnum(r.Facing, FACINGS, `${ctx} Facing`);
    const moveAllowed = toBool01(r.MoveAllowed, `${ctx} MoveAllowed`);
    const interruptible = toBool01(r.Interruptible, `${ctx} Interruptible`);
    const guard = toBool01(r.Guard, `${ctx} Guard`);
    skills[id] = {
      meta: { id, name: r.Name, class: r.Class, kind },
      cost: { mp, cooldown, charges },
      cast: { target, facing, moveAllowed, interruptible, guard },
      segments: [],
      overrideSlots: splitList(r.OverrideSlots),
    };
  }
  return skills;
}

function buildSegments(skills) {
  const rows = loadTable('SkillSegment.csv', SEG_HEAD);
  const bySkill = {};
  const seen = new Set();

  for (const r of rows) {
    const ctx = `Config/SkillSegment.csv 第 ${r.__line} 行`;
    if (!skills[r.SkillId]) fail(`${ctx}：SkillId "${r.SkillId}" 不存在于 Skill.csv`);
    const index = toInt(r.Index, `${ctx} Index`);
    if (index < 1) fail(`${ctx}：Index 必须从 1 开始`);
    const dupKey = `${r.SkillId}#${index}`;
    if (seen.has(dupKey)) fail(`${ctx}：${r.SkillId} 的段序号 ${index} 重复`);
    seen.add(dupKey);

    if (!r.Id) fail(`${ctx}：Id（段名）不能为空`);
    if (!r.Anim) fail(`${ctx}：Anim 不能为空`);
    const durationScale = toNumber(r.DurationScale, `${ctx} DurationScale`);
    if (durationScale <= 0) fail(`${ctx}：DurationScale 必须 > 0`);
    if (!/^(actor|entity:[A-Za-z0-9_-]+)$/.test(r.Carrier)) {
      fail(`${ctx}：Carrier 只能是 actor 或 entity:<id>，实际为 "${r.Carrier}"`);
    }
    const chain = toEnum(r.Chain, CHAINS, `${ctx} Chain`);
    const cancelWindow = r.CancelWindow === '' ? 0 : toNumber(r.CancelWindow, `${ctx} CancelWindow`);
    if (cancelWindow < 0) fail(`${ctx}：CancelWindow 不能为负`);
    if (chain === 'next' && cancelWindow > 0) {
      fail(`${ctx}：只有 Chain=end 的收尾段才能填 CancelWindow`);
    }

    (bySkill[r.SkillId] ||= []).push({
      index,
      id: r.Id,
      anim: r.Anim,
      durationScale,
      carrier: r.Carrier,
      events: [],
      chain,
      cancelWindow,
    });
  }

  // 段序号必须从 1 连续，且每个技能至少 1 段
  for (const skillId of Object.keys(skills)) {
    const list = bySkill[skillId] || [];
    if (list.length === 0) fail(`Skill "${skillId}" 没有任何段，至少需要 1 段（SkillSegment.csv）`);
    list.sort((a, b) => a.index - b.index);
    for (let i = 0; i < list.length; i++) {
      if (list[i].index !== i + 1) {
        fail(`Skill "${skillId}" 的段序号必须从 1 连续递增，缺少序号 ${i + 1}`);
      }
    }
    if (list[list.length - 1].chain !== 'end') {
      fail(`Skill "${skillId}" 的最后一段（Index ${list.length}）Chain 必须为 end`);
    }
    skills[skillId].segments = list;
  }
  return bySkill;
}

function buildEvents(bySkill) {
  const rows = loadTable('SkillEvent.csv', EVENT_HEAD);
  const seen = new Set();

  for (const r of rows) {
    const ctx = `Config/SkillEvent.csv 第 ${r.__line} 行`;
    if (!bySkill[r.SkillId]) fail(`${ctx}：SkillId "${r.SkillId}" 不存在于 SkillSegment.csv`);
    const segIndex = toInt(r.SegmentIndex, `${ctx} SegmentIndex`);
    const seg = bySkill[r.SkillId].find((s) => s.index === segIndex);
    if (!seg) fail(`${ctx}：Skill "${r.SkillId}" 没有 SegmentIndex=${segIndex} 的段`);
    const index = toInt(r.Index, `${ctx} Index`);
    if (index < 1) fail(`${ctx}：Index 必须从 1 开始`);
    const dupKey = `${r.SkillId}#${segIndex}#${index}`;
    if (seen.has(dupKey)) fail(`${ctx}：同一段内事件序号 ${index} 重复`);
    seen.add(dupKey);

    const at = toNumber(r.At, `${ctx} At`);
    if (at < 0 || at > 1) fail(`${ctx}：At 必须在 0~1 之间（段内归一化时间）`);
    const type = toEnum(r.Type, EVENT_TYPES, `${ctx} Type`);
    const active = toBool01(r.Active, `${ctx} Active`);

    const ev = { index, at, type, active };

    if (type === 'hitbox') {
      ev.shape = toEnum(r.Shape, SHAPES, `${ctx} Shape（hitbox 必填）`);
      const sizeW = toNumber(r.SizeW, `${ctx} SizeW`);
      const sizeH = toNumber(r.SizeH, `${ctx} SizeH`);
      if (sizeW <= 0 || sizeH <= 0) fail(`${ctx}：SizeW / SizeH 必须 > 0`);
      const offsetX = toNumber(r.OffsetX, `${ctx} OffsetX`);
      const offsetY = toNumber(r.OffsetY, `${ctx} OffsetY`);
      const damage = toNumber(r.Damage, `${ctx} Damage`);
      if (damage < 0) fail(`${ctx}：Damage 不能为负`);
      const hitstopMs = r.HitstopMs === '' ? 0 : toNumber(r.HitstopMs, `${ctx} HitstopMs`);
      if (hitstopMs < 0) fail(`${ctx}：HitstopMs 不能为负`);
      Object.assign(ev, {
        shape: ev.shape,
        size: [sizeW, sizeH],
        offset: [offsetX, offsetY],
        damage,
        hitstopMs,
      });
    }
    if (r.Ref) ev.ref = r.Ref;

    seg.events.push(ev);
  }

  // 段内事件按 Index 排序
  for (const skillId of Object.keys(bySkill)) {
    for (const seg of bySkill[skillId]) {
      seg.events.sort((a, b) => a.index - b.index);
    }
  }
}

function buildEnemies() {
  const rows = loadTable('Enemy.csv', ENEMY_HEAD);
  const enemies = {};
  for (const r of rows) {
    const ctx = `Config/Enemy.csv 第 ${r.__line} 行`;
    const id = r.Id;
    if (!id) fail(`${ctx}：Id 不能为空`);
    if (enemies[id]) fail(`${ctx}：Id "${id}" 重复`);
    if (!r.Name) fail(`${ctx}：Name 不能为空`);
    const kind = toEnum(r.Kind, ENEMY_KINDS, `${ctx} Kind`);
    const maxHp = toNumber(r.MaxHp, `${ctx} MaxHp`);
    if (maxHp <= 0) fail(`${ctx}：MaxHp 必须 > 0`);
    const moveSpeed = toNumber(r.MoveSpeed, `${ctx} MoveSpeed`);
    if (moveSpeed < 0) fail(`${ctx}：MoveSpeed 不能为负`);
    const depthWeight = toNumber(r.DepthWeight, `${ctx} DepthWeight`);
    if (depthWeight <= 0 || depthWeight > 1) fail(`${ctx}：DepthWeight 必须在 (0, 1]`);
    const radius = toNumber(r.Radius, `${ctx} Radius`);
    const depthRadius = toNumber(r.DepthRadius, `${ctx} DepthRadius`);
    if (radius <= 0 || depthRadius <= 0) fail(`${ctx}：Radius / DepthRadius 必须 > 0`);
    const phaseThreshold = toNumber(r.PhaseThreshold, `${ctx} PhaseThreshold`);
    if (phaseThreshold < 0 || phaseThreshold > 1) fail(`${ctx}：PhaseThreshold 必须在 0~1`);
    if (kind === 'boss' && (phaseThreshold <= 0 || phaseThreshold >= 1)) {
      fail(`${ctx}：Boss 必须有 (0, 1) 内的 PhaseThreshold`);
    }
    if (kind !== 'boss' && phaseThreshold !== 0) fail(`${ctx}：非 Boss 的 PhaseThreshold 必须为 0`);
    const attacks = splitList(r.Attacks);
    if (attacks.length === 0) fail(`${ctx}：Attacks 至少要有 1 个招式`);
    enemies[id] = { name: r.Name, kind, maxHp, moveSpeed, depthWeight, radius, depthRadius, phaseThreshold, attacks };
  }
  return enemies;
}

function buildEnemyAttacks(enemies) {
  const rows = loadTable('EnemyAttack.csv', ATTACK_HEAD);
  const attacks = {};
  for (const r of rows) {
    const ctx = `Config/EnemyAttack.csv 第 ${r.__line} 行`;
    if (!enemies[r.EnemyId]) fail(`${ctx}：EnemyId "${r.EnemyId}" 不存在于 Enemy.csv`);
    const id = r.Id;
    if (!id) fail(`${ctx}：Id 不能为空`);
    if (attacks[id]) fail(`${ctx}：Id "${id}" 重复`);
    if (!r.Name) fail(`${ctx}：Name 不能为空`);
    const shape = toEnum(r.Shape, ENEMY_SHAPES, `${ctx} Shape`);
    const warningMs = toNumber(r.WarningMs, `${ctx} WarningMs`);
    const activeMs = toNumber(r.ActiveMs, `${ctx} ActiveMs`);
    const recoveryMs = toNumber(r.RecoveryMs, `${ctx} RecoveryMs`);
    const damage = toNumber(r.Damage, `${ctx} Damage`);
    if (warningMs <= 0 || activeMs <= 0 || recoveryMs < 0 || damage <= 0) {
      fail(`${ctx}：WarningMs / ActiveMs / Damage 必须 > 0，RecoveryMs 不能为负`);
    }
    const rangeX = toNumber(r.RangeX, `${ctx} RangeX`);
    const rangeDepth = toNumber(r.RangeDepth, `${ctx} RangeDepth`);
    if (rangeX <= 0 || rangeDepth <= 0) fail(`${ctx}：RangeX / RangeDepth 必须 > 0`);
    const speed = toNumber(r.Speed, `${ctx} Speed`);
    if (speed < 0) fail(`${ctx}：Speed 不能为负`);
    if (shape === 'line' && speed <= 0) fail(`${ctx}：line 招式 Speed 必须 > 0`);
    const interruptible = toBool01(r.Interruptible, `${ctx} Interruptible`);
    const phase = toInt(r.Phase, `${ctx} Phase`);
    if (phase !== 1 && phase !== 2) fail(`${ctx}：Phase 只能是 1 或 2`);
    const wallStun = toBool01(r.WallStun, `${ctx} WallStun`);
    attacks[id] = {
      enemyId: r.EnemyId, name: r.Name, shape, warningMs, activeMs, recoveryMs, damage,
      rangeX, rangeDepth, speed, interruptible, phase, wallStun,
    };
  }

  for (const enemy of Object.values(enemies)) {
    for (const attackId of enemy.attacks) {
      const attack = attacks[attackId];
      if (!attack) fail(`Enemy "${enemy.name}" 引用了不存在的招式 "${attackId}"`);
      if (attack.enemyId !== Object.keys(enemies).find((id) => enemies[id] === enemy)) {
        fail(`Enemy "${enemy.name}" 的招式 "${attackId}" 属于其他敌人`);
      }
    }
  }
  return attacks;
}

function parseCost(value, ctx) {
  const costs = [];
  const seen = new Set();
  for (const part of splitList(value)) {
    const pair = part.split(':');
    if (pair.length !== 2 || !pair[0]) fail(`${ctx}：材料成本 "${part}" 应写成 item_id:数量`);
    const itemId = pair[0].trim();
    const quantity = toInt(pair[1].trim(), `${ctx} 材料 ${itemId} 数量`);
    if (quantity <= 0) fail(`${ctx}：材料 ${itemId} 数量必须 > 0`);
    if (seen.has(itemId)) fail(`${ctx}：材料 ${itemId} 重复出现`);
    seen.add(itemId);
    costs.push({ itemId, quantity });
  }
  return costs;
}

function parseStats(value, ctx) {
  const stats = [];
  const seen = new Set();
  for (const part of splitList(value)) {
    const pair = part.split(':');
    if (pair.length !== 2) fail(`${ctx}：属性 "${part}" 应写成 名称:+数值`);
    const stat = toEnum(pair[0].trim(), STAT_NAMES, `${ctx} 属性名`);
    const amount = toNumber(pair[1].trim().replace(/^\+/, ''), `${ctx} 属性 ${stat}`);
    if (amount === 0) fail(`${ctx}：属性 ${stat} 不能为 0`);
    if (seen.has(stat)) fail(`${ctx}：属性 ${stat} 重复出现`);
    seen.add(stat);
    stats.push({ stat, value: amount });
  }
  return stats;
}

function buildProgression() {
  const rows = loadTable('CharacterProgression.csv', PROGRESSION_HEAD);
  const levels = [];
  const seen = new Set();
  for (const r of rows) {
    const ctx = `Config/CharacterProgression.csv 第 ${r.__line} 行`;
    if (!r.Id) fail(`${ctx}：Id 不能为空`);
    const level = toInt(r.Level, `${ctx} Level`);
    if (level < 1 || level > MAX_LEVEL) fail(`${ctx}：等级必须在 1~${MAX_LEVEL}`);
    if (seen.has(level)) fail(`${ctx}：Level ${level} 重复`);
    seen.add(level);
    const expToNext = toInt(r.ExpToNext, `${ctx} ExpToNext`);
    if (level < MAX_LEVEL && expToNext <= 0) fail(`${ctx}：未满级时 ExpToNext 必须 > 0`);
    if (level === MAX_LEVEL && expToNext !== 0) fail(`${ctx}：满级时 ExpToNext 必须为 0`);
    const baseHp = toNumber(r.BaseHp, `${ctx} BaseHp`);
    const baseMp = toNumber(r.BaseMp, `${ctx} BaseMp`);
    const baseAttack = toNumber(r.BaseAttack, `${ctx} BaseAttack`);
    if (baseHp <= 0 || baseMp < 0 || baseAttack < 0) fail(`${ctx}：基础属性范围非法`);
    levels.push({
      id: r.Id, level, expToNext, baseHp, baseMp, baseAttack,
      unlocks: splitList(r.Unlocks),
    });
  }
  levels.sort((a, b) => a.level - b.level);
  if (levels.length !== MAX_LEVEL || levels.some((row, index) => row.level !== index + 1)) {
    fail(`Config/CharacterProgression.csv：必须完整且连续填写 Level 1~${MAX_LEVEL}`);
  }
  if (levels.reduce((sum, row) => sum + row.expToNext, 0) > INT_MAX)
    fail('Config/CharacterProgression.csv：累计经验超出 Int32 范围');
  return levels;
}

function buildItems() {
  const rows = loadTable('Item.csv', ITEM_HEAD);
  const items = [];
  const ids = new Set();
  for (const r of rows) {
    const ctx = `Config/Item.csv 第 ${r.__line} 行`;
    if (!r.Id) fail(`${ctx}：Id 不能为空`);
    if (ids.has(r.Id)) fail(`${ctx}：Id "${r.Id}" 重复`);
    ids.add(r.Id);
    if (!r.Name) fail(`${ctx}：Name 不能为空`);
    const kind = toEnum(r.Kind, ITEM_KINDS, `${ctx} Kind`);
    if (kind === 'equipment') {
      toEnum(r.Slot, EQUIPMENT_SLOTS, `${ctx} Slot`);
      const requiredLevel = toInt(r.RequiredLevel, `${ctx} RequiredLevel`);
      if (requiredLevel < 1 || requiredLevel > MAX_LEVEL) fail(`${ctx}：RequiredLevel 必须在 1~${MAX_LEVEL}`);
      toEnum(r.Rarity, RARITIES, `${ctx} Rarity`);
      items.push({
        id: r.Id, name: r.Name, kind, slot: r.Slot, rarity: r.Rarity, requiredLevel,
        baseStats: parseStats(r.BaseStats, `${ctx} BaseStats`),
        effectIds: splitList(r.EffectIds), recipeId: r.RecipeId,
      });
    } else {
      if (r.Slot || r.EffectIds || r.RecipeId) fail(`${ctx}：材料不能填写槽位、效果或配方`);
      if (r.BaseStats) fail(`${ctx}：材料不能有装备属性`);
      if (toInt(r.RequiredLevel, `${ctx} RequiredLevel`) !== 1) fail(`${ctx}：材料 RequiredLevel 固定为 1`);
      toEnum(r.Rarity, RARITIES, `${ctx} Rarity`);
      items.push({
        id: r.Id, name: r.Name, kind, slot: '', rarity: r.Rarity, requiredLevel: 1,
        baseStats: [], effectIds: [], recipeId: '',
      });
    }
  }
  const equipment = items.filter((item) => item.kind === 'equipment');
  if (equipment.length < 15 || equipment.length > 20) {
    fail(`Config/Item.csv：M4 候选装备应为 15~20 件，当前 ${equipment.length} 件`);
  }
  for (const slot of EQUIPMENT_SLOTS) {
    if (!equipment.some((item) => item.slot === slot)) fail(`Config/Item.csv：缺少 ${slot} 槽装备`);
  }
  return items;
}

function buildRecipes(items) {
  const rows = loadTable('Recipe.csv', RECIPE_HEAD);
  const recipes = [];
  const ids = new Set();
  const itemById = new Map(items.map((item) => [item.id, item]));
  for (const r of rows) {
    const ctx = `Config/Recipe.csv 第 ${r.__line} 行`;
    if (!r.Id) fail(`${ctx}：Id 不能为空`);
    if (ids.has(r.Id)) fail(`${ctx}：Id "${r.Id}" 重复`);
    ids.add(r.Id);
    const output = itemById.get(r.OutputItem);
    if (!output || output.kind !== 'equipment') fail(`${ctx}：OutputItem "${r.OutputItem}" 不是已定义装备`);
    const materialCosts = parseCost(r.MaterialCosts, ctx);
    if (materialCosts.length === 0) fail(`${ctx}：MaterialCosts 不能为空`);
    for (const cost of materialCosts) {
      const material = itemById.get(cost.itemId);
      if (!material || material.kind !== 'material') fail(`${ctx}：材料 "${cost.itemId}" 未定义或不是 material`);
    }
    const goldCost = toInt(r.GoldCost, `${ctx} GoldCost`);
    if (goldCost < 0) fail(`${ctx}：GoldCost 不能为负`);
    recipes.push({
      id: r.Id, outputItem: r.OutputItem, materialCosts, goldCost,
      unlockFlag: r.UnlockFlag, repeatable: toBool01(r.Repeatable, `${ctx} Repeatable`),
    });
  }
  return recipes;
}

function buildModifiers() {
  const rows = loadTable('Modifier.csv', MODIFIER_HEAD);
  const modifiers = [];
  const ids = new Set();
  for (const r of rows) {
    const ctx = `Config/Modifier.csv 第 ${r.__line} 行`;
    if (!r.Id) fail(`${ctx}：Id 不能为空`);
    if (ids.has(r.Id)) fail(`${ctx}：Id "${r.Id}" 重复`);
    ids.add(r.Id);
    const trigger = toEnum(r.Trigger, MODIFIER_TRIGGERS, `${ctx} Trigger`);
    const operation = toEnum(r.Operation, MODIFIER_OPERATIONS, `${ctx} Operation`);
    const value = toNumber(r.Value, `${ctx} Value`);
    const cap = toNumber(r.Cap, `${ctx} Cap`);
    if (cap < 0) fail(`${ctx}：Cap 不能为负`);
    if (trigger === 'Build' && ['RestoreMp', 'RefundCooldownMs', 'EmpowerNextBreakPercent'].includes(operation)) {
      fail(`${ctx}：${operation} 必须绑定战斗事件触发器`);
    }
    if (trigger !== 'Build' && ['AddMaxHp', 'AddMaxMp', 'AddAttack', 'DamageReduction',
      'DamageTakenPercent', 'CooldownReductionPercent'].includes(operation)) {
      fail(`${ctx}：${operation} 只能用于 Build 触发器`);
    }
    if (r.Condition && !/^(HpAbove|HpBelow):(1|100|[1-9][0-9])$/.test(r.Condition)) {
      fail(`${ctx}：Condition 只能为空或 HpAbove:HpBelow 百分比（1~100）`);
    }
    modifiers.push({ id: r.Id, trigger, condition: r.Condition, operation, value, cap });
  }
  return modifiers;
}

function buildDungeons(progression, recipes, enhancements) {
  const rows = loadTable('DungeonRoom.csv', DUNGEON_HEAD);
  const dungeons = [];
  const ids = new Set();
  const unlockRows = new Set(progression.flatMap((row) => row.unlocks));
  for (const recipe of recipes) if (recipe.unlockFlag) unlockRows.add(recipe.unlockFlag);
  for (const row of enhancements) unlockRows.add(`weapon.enhancement.${row.toLevel}`);
  for (const r of rows) {
    const ctx = `Config/DungeonRoom.csv 第 ${r.__line} 行`;
    if (!r.Id) fail(`${ctx}：Id 不能为空`);
    if (ids.has(r.Id)) fail(`${ctx}：Id "${r.Id}" 重复`);
    ids.add(r.Id);
    if (!r.Name) fail(`${ctx}：Name 不能为空`);
    const layer = toInt(r.Layer, `${ctx} Layer`);
    if (layer < 1 || layer > 3) fail(`${ctx}：Layer 必须是 1~3`);
    const requiredLevel = toInt(r.RequiredLevel, `${ctx} RequiredLevel`);
    if (requiredLevel < 1 || requiredLevel > MAX_LEVEL) fail(`${ctx}：RequiredLevel 必须在 1~${MAX_LEVEL}`);
    if (r.RequiredFlag && !unlockRows.has(r.RequiredFlag)) {
      fail(`${ctx}：RequiredFlag "${r.RequiredFlag}" 没有对应解锁来源`);
    }
    const seedSalt = toInt(r.SeedSalt, `${ctx} SeedSalt`);
    if (seedSalt < 0) fail(`${ctx}：SeedSalt 不能为负`);
    dungeons.push({ id: r.Id, layer, name: r.Name, requiredLevel, requiredFlag: r.RequiredFlag, seedSalt });
  }
  dungeons.sort((a, b) => a.layer - b.layer);
  if (dungeons.length !== 3 || dungeons.some((row, index) => row.layer !== index + 1)) {
    fail('Config/DungeonRoom.csv：必须连续定义 1~3 层');
  }
  return dungeons;
}

function buildEnhancements(items) {
  const rows = loadTable('Enhancement.csv', ENHANCEMENT_HEAD);
  const itemById = new Map(items.map((item) => [item.id, item]));
  const levels = [];
  for (const r of rows) {
    const ctx = `Config/Enhancement.csv 第 ${r.__line} 行`;
    const fromLevel = toInt(r.FromLevel, `${ctx} FromLevel`);
    const toLevel = toInt(r.ToLevel, `${ctx} ToLevel`);
    if (fromLevel < 0 || toLevel !== fromLevel + 1 || toLevel > 3) {
      fail(`${ctx}：强化必须连续覆盖武器 0→1→2→3`);
    }
    const attackBonus = toNumber(r.AttackBonus, `${ctx} AttackBonus`);
    if (attackBonus <= 0) fail(`${ctx}：AttackBonus 必须 > 0`);
    const materialCosts = parseCost(r.MaterialCosts, ctx);
    if (materialCosts.length === 0) fail(`${ctx}：MaterialCosts 不能为空`);
    for (const cost of materialCosts) {
      const material = itemById.get(cost.itemId);
      if (!material || material.kind !== 'material') fail(`${ctx}：材料 "${cost.itemId}" 未定义或不是 material`);
    }
    const goldCost = toInt(r.GoldCost, `${ctx} GoldCost`);
    const successChance = toNumber(r.SuccessChance, `${ctx} SuccessChance`);
    if (goldCost < 0 || successChance <= 0 || successChance > 1) {
      fail(`${ctx}：GoldCost 不能为负，SuccessChance 必须在 (0, 1]`);
    }
    if (r.FailureLoss !== 'materials_only') fail(`${ctx}：FailureLoss 在 M2 只能是 materials_only`);
    levels.push({ fromLevel, toLevel, attackBonus, materialCosts, goldCost, successChance, failureLoss: r.FailureLoss });
  }
  levels.sort((a, b) => a.fromLevel - b.fromLevel);
  if (levels.length !== 3 || levels.some((row, index) => row.fromLevel !== index)) {
    fail('Config/Enhancement.csv：必须完整定义 0→1、1→2、2→3 三行');
  }
  return levels;
}

function buildDrops(dungeons, items) {
  const rows = loadTable('DropTable.csv', DROP_HEAD);
  const drops = [];
  const ids = new Set();
  const rooms = new Set(dungeons.map((room) => room.layer));
  const itemIds = new Set(items.map((item) => item.id));
  for (const r of rows) {
    const ctx = `Config/DropTable.csv 第 ${r.__line} 行`;
    if (!r.Id) fail(`${ctx}：Id 不能为空`);
    if (ids.has(r.Id)) fail(`${ctx}：Id "${r.Id}" 重复`);
    ids.add(r.Id);
    const room = toInt(r.Room, `${ctx} Room`);
    if (!rooms.has(room)) fail(`${ctx}：Room ${room} 不存在`);
    const entryKind = toEnum(r.EntryKind, DROP_ENTRY_KINDS, `${ctx} EntryKind`);
    if (entryKind === 'item' && !itemIds.has(r.Entry)) fail(`${ctx}：Entry "${r.Entry}" 不存在于 Item.csv`);
    if (entryKind === 'xp' && r.Entry !== 'xp') fail(`${ctx}：xp 条目的 Entry 必须是 xp`);
    const weight = toNumber(r.Weight, `${ctx} Weight`);
    const quantity = toInt(r.Quantity, `${ctx} Quantity`);
    if (quantity > INT_MAX) fail(`${ctx}：Quantity 超出 Int32 范围`);
    if (weight <= 0 || quantity <= 0) fail(`${ctx}：Weight / Quantity 必须 > 0`);
    drops.push({
      id: r.Id, room, entryKind, entry: r.Entry, weight, quantity,
      guarantee: toBool01(r.Guarantee, `${ctx} Guarantee`),
      firstClearOnly: toBool01(r.FirstClearOnly, `${ctx} FirstClearOnly`),
    });
  }
  for (let room = 1; room <= 3; room++) {
    if (!drops.some((row) => row.room === room && row.entryKind === 'xp' && row.guarantee)) {
      fail(`Config/DropTable.csv：第 ${room} 层缺少保底经验`);
    }
    if (!drops.some((row) => row.room === room && !row.guarantee)) {
      fail(`Config/DropTable.csv：第 ${room} 层缺少随机掉落池`);
    }
  }
  return drops;
}

function buildWorldAreas() {
  const rows = loadTable('WorldArea.csv', WORLD_AREA_HEAD);
  const areas = [];
  const ids = new Set();
  for (const r of rows) {
    const ctx = `Config/WorldArea.csv 第 ${r.__line} 行`;
    if (!r.Id || ids.has(r.Id)) fail(`${ctx}：Id 不能为空或重复`);
    ids.add(r.Id);
    if (!r.Name || !r.Description) fail(`${ctx}：Name / Description 不能为空`);
    const palette = toEnum(r.Palette, WORLD_PALETTES, `${ctx} Palette`);
    const backdrop = toEnum(r.Backdrop, WORLD_BACKDROPS, `${ctx} Backdrop`);
    const bounds = splitList(r.Bounds).map((value) => toInt(value, `${ctx} Bounds`));
    if (bounds.length !== 4 || bounds[0] >= bounds[2] || bounds[1] >= bounds[3]) {
      fail(`${ctx}：Bounds 必须写成 minX|minY|maxX|maxY，且最小必须小于最大`);
    }
    const entryX = toInt(r.EntryX, `${ctx} EntryX`);
    const entryY = toInt(r.EntryY, `${ctx} EntryY`);
    if (entryX < bounds[0] || entryX > bounds[2] || entryY < bounds[1] || entryY > bounds[3]) {
      fail(`${ctx}：Entry 必须位于 Bounds 内`);
    }
    areas.push({
      id: r.Id, name: r.Name, palette, description: r.Description, backdrop,
      boundsMinX: bounds[0], boundsMinY: bounds[1], boundsMaxX: bounds[2], boundsMaxY: bounds[3],
      entryX, entryY,
    });
  }
  for (const required of ['dusk_town', 'mountain_road', 'old_tower']) {
    if (!ids.has(required)) fail(`Config/WorldArea.csv：缺少 M3 区域 "${required}"`);
  }
  return areas;
}

function buildWorldInteractables(areas, items) {
  const rows = loadTable('WorldInteractable.csv', WORLD_INTERACTABLE_HEAD);
  const result = [];
  const ids = new Set();
  const areaById = new Map(areas.map((area) => [area.id, area]));
  const itemById = new Map(items.map((item) => [item.id, item]));
  for (const r of rows) {
    const ctx = `Config/WorldInteractable.csv 第 ${r.__line} 行`;
    if (!r.Id || ids.has(r.Id)) fail(`${ctx}：Id 不能为空或重复`);
    ids.add(r.Id);
    const area = areaById.get(r.Area);
    if (!area) fail(`${ctx}：Area "${r.Area}" 不存在于 WorldArea.csv`);
    const kind = toEnum(r.Kind, WORLD_INTERACTABLE_KINDS, `${ctx} Kind`);
    const x = toInt(r.X, `${ctx} X`);
    const y = toInt(r.Y, `${ctx} Y`);
    if (x < area.boundsMinX || x > area.boundsMaxX || y < area.boundsMinY || y > area.boundsMaxY) {
      fail(`${ctx}：交互点必须位于所属区域 Bounds 内`);
    }
    const requirementKind = toEnum(r.RequirementKind, WORLD_REQUIREMENT_KINDS, `${ctx} RequirementKind`);
    const requirementAmount = toInt(r.RequirementAmount, `${ctx} RequirementAmount`);
    if (requirementAmount < 0) fail(`${ctx}：RequirementAmount 不能为负`);
    if (requirementKind === 'item') {
      if (!itemById.has(r.RequirementValue) || itemById.get(r.RequirementValue).kind !== 'material' ||
          requirementAmount <= 0) {
        fail(`${ctx}：item 需求必须引用材料且数量 > 0`);
      }
    }
    if (requirementKind === 'flag' && !r.RequirementFlag) fail(`${ctx}：flag 需求缺少 RequirementFlag`);
    if (requirementKind === 'level' && (requirementAmount < 1 || requirementAmount > MAX_LEVEL)) {
      fail(`${ctx}：level 需求必须在 1~${MAX_LEVEL}`);
    }
    const outcomeKind = toEnum(r.OutcomeKind, WORLD_OUTCOME_KINDS, `${ctx} OutcomeKind`);
    if (!r.OutcomeFlag) fail(`${ctx}：OutcomeFlag 不能为空`);
    if (outcomeKind === 'repair') {
      if (requirementKind !== 'item' || !['bridge', 'clock'].includes(r.OutcomeValue)) {
        fail(`${ctx}：repair 必须消耗物品且 OutcomeValue 为 bridge / clock`);
      }
    }
    if (!r.Name || !r.Prompt || !r.Description || !r.SuccessText) {
      fail(`${ctx}：Name / Prompt / Description / SuccessText 不能为空`);
    }
    result.push({
      id: r.Id, area: r.Area, kind, name: r.Name, x, y, prompt: r.Prompt,
      requirementKind, requirementValue: r.RequirementValue, requirementAmount,
      requirementFlag: r.RequirementFlag, outcomeKind, outcomeValue: r.OutcomeValue,
      outcomeFlag: r.OutcomeFlag, description: r.Description, confirmText: r.ConfirmText,
      successText: r.SuccessText,
    });
  }
  for (const id of ['dojo', 'notice_board', 'workshop', 'storage', 'inn', 'gate', 'bridge', 'clock', 'cracked_wall']) {
    if (!ids.has(id)) fail(`Config/WorldInteractable.csv：缺少 M3 功能点 "${id}"`);
  }
  return result;
}

function buildWorldRoutes(areas, interactables) {
  const rows = loadTable('WorldRoute.csv', WORLD_ROUTE_HEAD);
  const result = [];
  const ids = new Set();
  const areaIds = new Set(areas.map((area) => area.id));
  const knownFlags = new Set(interactables.flatMap((row) => [row.outcomeFlag, row.requirementFlag]).filter(Boolean));
  for (const r of rows) {
    const ctx = `Config/WorldRoute.csv 第 ${r.__line} 行`;
    if (!r.Id || ids.has(r.Id)) fail(`${ctx}：Id 不能为空或重复`);
    ids.add(r.Id);
    if (!areaIds.has(r.Area)) fail(`${ctx}：Area "${r.Area}" 不存在`);
    const layer = toInt(r.Layer, `${ctx} Layer`);
    if (layer < 1 || layer > 3) fail(`${ctx}：Layer 必须是 1~3`);
    const requiredChoice = toEnum(r.RequiredChoice, WORLD_CHOICES, `${ctx} RequiredChoice`);
    const mode = toEnum(r.Mode, WORLD_ROUTE_MODES, `${ctx} Mode`);
    if (requiredChoice && !r.RequiredFlag) fail(`${ctx}：互斥路线缺少 RequiredFlag`);
    if (r.RequiredFlag && !knownFlags.has(r.RequiredFlag)) fail(`${ctx}：RequiredFlag 没有世界交互来源`);
    if (r.EntryFlag && !knownFlags.has(r.EntryFlag)) fail(`${ctx}：EntryFlag 没有世界交互来源`);
    if (mode !== 'standard' && !requiredChoice) fail(`${ctx}：特殊路线必须声明互斥修复选择`);
    if (!r.Name || !r.Description || !r.SuccessText) fail(`${ctx}：Name / Description / SuccessText 不能为空`);
    result.push({
      id: r.Id, area: r.Area, name: r.Name, layer, requiredChoice,
      requiredFlag: r.RequiredFlag, entryFlag: r.EntryFlag, mode,
      description: r.Description, successText: r.SuccessText,
    });
  }
  if (!result.some((row) => row.mode === 'boss_direct') ||
      !result.some((row) => row.mode === 'boss_bell')) {
    fail('Config/WorldRoute.csv：必须同时定义修桥直达与修钟敲铃两条首领路线');
  }
  return result;
}

/* ============================ 汇总导出 ============================ */

function buildConfig() {
  const animations = buildAnimations();
  const skills = buildSkills();
  const bySkill = buildSegments(skills);
  buildEvents(bySkill);
  const enemies = buildEnemies();
  const enemyAttacks = buildEnemyAttacks(enemies);
  const progression = buildProgression();
  const items = buildItems();
  const recipes = buildRecipes(items);
  const modifiers = buildModifiers();
  const enhancements = buildEnhancements(items);
  const dungeons = buildDungeons(progression, recipes, enhancements);
  const dropTable = buildDrops(dungeons, items);
  const worldAreas = buildWorldAreas();
  const worldInteractables = buildWorldInteractables(worldAreas, items);
  const worldRoutes = buildWorldRoutes(worldAreas, worldInteractables);
  const equipmentSlots = buildEquipmentSlots(loadTable, progression, fail);
  validatePresets(loadTable, items, fail);
  const { firstClears, ascensions } = buildCampaign({ loadTable, parseCost, splitList, fail,
      progression, items, recipes, equipmentSlots, dropTable, worldAreas, worldRoutes, enemies, skills });
  const blueprints = new Set(firstClears.flatMap(r => r.blueprints));

  // 引用完整性：段引用的 Anim 必须存在；段 id 在技能内唯一
  for (const skillId of Object.keys(skills)) {
    const segIds = new Set();
    for (const seg of skills[skillId].segments) {
      if (!animations[seg.anim]) {
        fail(`Skill "${skillId}" 的段 "${seg.id}" 引用了不存在的动画 "${seg.anim}"（Animation.csv）`);
      }
      if (segIds.has(seg.id)) fail(`Skill "${skillId}" 内段名 "${seg.id}" 重复`);
      segIds.add(seg.id);
    }
  }

  // M2 跨表引用：解锁、装备效果、配方和现有技能必须全部有定义。
  const skillIds = new Set(Object.keys(skills));
  const recipeIds = new Set(recipes.map((recipe) => recipe.id));
  const modifierIds = new Set(modifiers.map((modifier) => modifier.id));
  const itemById = new Map(items.map((item) => [item.id, item]));
  const progressionUnlocks = new Set(progression.flatMap((row) => row.unlocks));
  for (const unlock of progressionUnlocks) {
    if (unlock.startsWith('skill.')) {
      if (!skillIds.has(unlock.slice('skill.'.length))) fail(`CharacterProgression 引用了不存在的技能解锁 "${unlock}"`);
    } else if (unlock.startsWith('recipe.')) {
      if (!recipeIds.has(unlock.slice('recipe.'.length))) fail(`CharacterProgression 引用了不存在的配方解锁 "${unlock}"`);
    } else if (!equipmentSlots.some(slot => slot.unlock === unlock)) {
      fail(`CharacterProgression 含未知解锁词 "${unlock}"`);
    }
  }
  for (const item of items) {
    for (const effectId of item.effectIds) {
      if (!modifierIds.has(effectId)) fail(`Item "${item.id}" 引用了不存在的 Modifier "${effectId}"`);
    }
    if (item.recipeId) {
      const recipe = recipes.find((candidate) => candidate.id === item.recipeId);
      if (!recipe || recipe.outputItem !== item.id) {
        fail(`Item "${item.id}" 的 RecipeId "${item.recipeId}" 不存在或未产出该装备`);
      }
    }
  }
  for (const recipe of recipes) {
    if (recipe.unlockFlag && !progressionUnlocks.has(recipe.unlockFlag) && !blueprints.has(recipe.unlockFlag)) {
      fail(`Recipe "${recipe.id}" 的 UnlockFlag "${recipe.unlockFlag}" 没有等级或首胜解锁来源`);
    }
  }
  for (const drop of dropTable) {
    if (drop.entryKind === 'item' && !itemById.has(drop.entry)) {
      fail(`DropTable "${drop.id}" 引用了不存在的物品`);
    }
  }

  // 清理内部字段
  for (const skillId of Object.keys(skills)) {
    skills[skillId].segments = skills[skillId].segments.map((s) => ({
      id: s.id,
      anim: s.anim,
      durationScale: s.durationScale,
      carrier: s.carrier,
      events: s.events.map(({ index, ...rest }) => rest),
      chain: s.chain,
      cancelWindow: s.cancelWindow,
    }));
  }

  return {
    animations, skills, enemies, enemyAttacks,
    progression, items, recipes, modifiers, dropTable, dungeons, enhancements, equipmentSlots, firstClears, ascensions,
    worldAreas, worldInteractables, worldRoutes,
  };
}

/* ============================ 主流程 ============================ */

function main() {
  let config;
  try {
    config = buildConfig();
  } catch (err) {
    if (err instanceof TableError) {
      console.error(`\n✗ 导表失败：\n  ${err.message}\n`);
      process.exit(1);
    }
    throw err;
  }

  const jsonText = JSON.stringify(config, null, 2) + '\n';
  const jsText =
    '// 此文件由 Tools/export-config.mjs 从 Config/*.csv 自动生成，请勿手改。\n' +
    'window.GAME_CONFIG = ' + JSON.stringify(config, null, 2) + ';\n';

  // Unity JsonUtility 无法反序列化以 Id 为键的字典。数组元素各自携带 Id，
  // 并把技能主表还原为单层字段，段与事件保持和网页版本相同的结构。
  const unityText = JSON.stringify({
    animations: Object.entries(config.animations).map(([id, anim]) => ({ id, ...anim })),
    skills: Object.values(config.skills).map(({ meta, cost, cast, segments, overrideSlots }) =>
      ({ ...meta, ...cost, ...cast, segments, overrideSlots })),
    enemies: Object.entries(config.enemies).map(([id, enemy]) => ({ id, ...enemy })),
    enemyAttacks: Object.entries(config.enemyAttacks).map(([id, attack]) => ({ id, ...attack })),
    progression: config.progression,
    equipmentSlots: config.equipmentSlots,
    firstClears: config.firstClears,
    ascensions: config.ascensions,
    items: config.items,
    recipes: config.recipes,
    modifiers: config.modifiers,
    dropTable: config.dropTable,
    dungeons: config.dungeons,
    enhancements: config.enhancements,
    worldAreas: config.worldAreas,
    worldInteractables: config.worldInteractables,
    worldRoutes: config.worldRoutes,
  }, null, 2) + '\n';

  const animCount = Object.keys(config.animations).length;
  const skillCount = Object.keys(config.skills).length;
  const segCount = Object.values(config.skills).reduce((n, s) => n + s.segments.length, 0);
  const evCount = Object.values(config.skills).reduce(
    (n, s) => n + s.segments.reduce((m, g) => m + g.events.length, 0),
    0
  );
  const enemyCount = Object.keys(config.enemies).length;
  const enemyAttackCount = Object.keys(config.enemyAttacks).length;
  const equipmentCount = config.items.filter((item) => item.kind === 'equipment').length;
  const worldCount = `区域 ${config.worldAreas.length} 个 / 交互 ${config.worldInteractables.length} 个 / 路线 ${config.worldRoutes.length} 条`;

  if (CHECK_ONLY) {
    console.log(`✓ 校验通过：动画 ${animCount} 条 / 技能 ${skillCount} 条 / 段 ${segCount} 条 / 事件 ${evCount} 条 / 敌人 ${enemyCount} 条 / 招式 ${enemyAttackCount} 条 / 等级 ${config.progression.length} 条 / 装备 ${equipmentCount} 件 / 配方 ${config.recipes.length} 条 / 强化 ${config.enhancements.length} 段 / ${worldCount}`);
    return;
  }

  try {
    fs.mkdirSync(OUT_DIR, { recursive: true });
    fs.mkdirSync(UNITY_DIR, { recursive: true });
    fs.writeFileSync(path.join(OUT_DIR, 'config.json'), jsonText, 'utf8');
    fs.writeFileSync(path.join(OUT_DIR, 'config.js'), jsText, 'utf8');
    fs.writeFileSync(path.join(UNITY_DIR, 'CombatConfig.json'), unityText, 'utf8');
  } catch (err) {
    console.error(`\n✗ 写出失败：${err.message}\n`);
    process.exit(1);
  }

  console.log(`✓ 导表完成：动画 ${animCount} 条 / 技能 ${skillCount} 条 / 段 ${segCount} 条 / 事件 ${evCount} 条 / 敌人 ${enemyCount} 条 / 招式 ${enemyAttackCount} 条 / 等级 ${config.progression.length} 条 / 装备 ${equipmentCount} 件 / 配方 ${config.recipes.length} 条 / 强化 ${config.enhancements.length} 段 / ${worldCount}`);
  console.log('→ prototype/data/config.json（工具/服务端用）');
  console.log('→ prototype/data/config.js（浏览器 file:// 直接 <script> 加载用）');
  console.log('→ Assets/Data/CombatConfig.json（Unity TextAsset）');
}

main();
