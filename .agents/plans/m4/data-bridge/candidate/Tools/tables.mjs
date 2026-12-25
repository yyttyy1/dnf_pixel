import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { join, relative } from 'node:path';

// Only the columns used by this audit. The exporter owns complete headers and order.
export const columns = {
  Animation: 'Id Frames Note', Skill: 'Id', SkillSegment: 'SkillId Index Id Anim Chain',
  SkillEvent: 'SkillId SegmentIndex Index', Enemy: 'Id Attacks', EnemyAttack: 'Id EnemyId',
  CharacterProgression: 'Id Level Unlocks', Item: 'Id Kind RequiredLevel EffectIds RecipeId',
  Modifier: 'Id', Recipe: 'Id OutputItem MaterialCosts UnlockFlag',
  Enhancement: 'FromLevel ToLevel MaterialCosts', DungeonRoom: 'Id Layer RequiredLevel RequiredFlag',
  DropTable: 'Id Room EntryKind Entry Weight Quantity Guarantee FirstClearOnly',
  WorldArea: 'Id', WorldInteractable: 'Id Area RequirementKind RequirementValue RequirementAmount RequirementFlag OutcomeFlag',
  WorldRoute: 'Id Area Layer RequiredFlag EntryFlag',
  Quest: 'Id EntryId ResultFlag RewardId', Reward: 'Id RewardId EntryKind Entry Quantity',
};

export function readProject(root) {
  const config = join(root, 'Config');
  const art = join(root, 'Assets', 'Art', 'Characters');
  const files = existsSync(config) ? readdirSync(config).filter(name => /\.csv$/i.test(name)) : [];
  const csv = Object.fromEntries(files.map(file => [file.slice(0, -4), readFileSync(join(config, file), 'utf8')]));
  const frames = existsSync(art) ? readdirSync(art, { recursive: true, withFileTypes: true })
    .filter(entry => entry.isFile() && /\.png$/i.test(entry.name))
    .map(entry => relative(root, join(entry.parentPath, entry.name)).replaceAll('\\', '/')).sort() : [];
  return { csv, frames };
}

// Keep physical record start lines across quoted newlines, including CRLF and BOM files.
function* records(text) {
  let line = 1, start = 1, cells = [], field = '', quoted = false, closed = false;
  for (const ch of text.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n') + '\n') {
    if (quoted) {
      if (ch === '"') { quoted = false; closed = true; }
      else { field += ch; if (ch === '\n') line++; }
    } else if (ch === ',' || ch === '\n') {
      cells.push(field.trim());
      field = ''; closed = false;
      if (ch === '\n') {
        if (cells.length !== 1 || cells[0]) yield { line: start, cells };
        start = ++line; cells = [];
      }
    } else if (ch === '"' && (closed || !field)) {
      if (closed) field += '"';
      closed = false; quoted = true;
    } else if (closed || ch === '"') {
      throw Object.assign(new Error('CSV 引号位置错误'), { line });
    } else field += ch;
  }
  if (quoted) throw Object.assign(new Error('CSV 引号未闭合'), { line: start });
}

export function loadTables(csv, report, requireQuests) {
  const tables = {}, status = {};
  const quests = requireQuests || Object.hasOwn(csv, 'Quest') || Object.hasOwn(csv, 'Reward');
  for (const [name, spec] of Object.entries(columns)) {
    const at = line => ({ table: name, line });
    if (!Object.hasOwn(csv, name)) {
      if (!quests && (name === 'Quest' || name === 'Reward')) {
        status[name] = 'not-applicable';
        report('NA', at(0), '', '尚无任务/奖励表，本次未检验任务', 'info');
      } else {
        status[name] = 'missing';
        report('TABLE_MISSING', at(0), '', '缺少必需表');
      }
      continue;
    }
    status[name] = 'invalid';
    const rows = [];
    let headers;
    try {
      for (const { line, cells } of records(csv[name])) {
        if (!headers) {
          headers = cells;
          const missing = spec.split(' ').filter(key => !headers.includes(key));
          if (missing.length || headers.includes('') || new Set(headers).size !== headers.length) {
            report('HEADER', at(line), '', missing.length ? `缺列：${missing.join(', ')}` : '表头有空列名或重复列名');
            break;
          }
        } else if (cells.length !== headers.length) {
          report('COLUMNS', at(line), '', `应有 ${headers.length} 列，实际 ${cells.length} 列`);
        } else {
          rows.push({ ...Object.fromEntries(headers.map((key, i) => [key, cells[i]])), ...at(line) });
        }
      }
    } catch (error) {
      if (!error.line) throw error;
      report('CSV', at(error.line), '', error.message);
      continue;
    }
    if (!headers || !rows.length) {
      report('EMPTY', at(1), '', '缺少表头或数据行');
      continue;
    }
    tables[name] = rows;
    status[name] = rows.length;
  }
  for (const name of Object.keys(csv)) {
    if (!Object.hasOwn(columns, name)) report('UNHANDLED', { table: name, line: 0 }, '', '未定义检查规则', 'warning');
  }
  return { tables, status };
}
