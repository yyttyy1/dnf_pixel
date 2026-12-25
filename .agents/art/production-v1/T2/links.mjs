// Read-only adapter. All CSV parsing, ID and relationship checks belong to M4.
import { readFileSync } from 'node:fs';
import { validate } from '../../../plans/m4/content-node/validate.mjs';
import { readProject, loadTables } from '../../../plans/m4/content-node/tables.mjs';

const project = readProject('.');
const live = validate(project, { referencesOnly: true });
const csv = { ...project.csv };
for (const table of ['Skill', 'SkillSegment', 'SkillEvent', 'Animation']) {
  const draft = readFileSync(`.agents/plans/m4/skill-drafts/${table}.draft.csv`, 'utf8').replace(/^\uFEFF/, '');
  const first = text => text.replace(/^\uFEFF/, '').split(/\r?\n/, 1)[0];
  if (first(csv[table]) !== first(draft)) throw Error(`${table}: draft header mismatch`);
  csv[table] = csv[table].trimEnd() + '\n' + draft.slice(first(draft).length).trimStart();
}
const merged = validate({ csv, frames: project.frames }, { referencesOnly: true });
const { tables } = loadTables(csv, () => {});
const draftRows = key => (tables[key] ?? []).map((row, i) => ({...row, draft: i >= live.tables[key]}));
const { Enemy, EnemyAttack, Recipe, Item } = tables;
const existing = new Set(live.issues.map(issue => JSON.stringify(issue)));
console.log(JSON.stringify({
  live: { checked: live.referencesChecked, issues: live.issues, tables: live.tables },
  draft: { checked: merged.referencesChecked, issues: merged.issues.filter(x => !existing.has(JSON.stringify(x))) },
  frames: merged.frames.map((frame, i) => ({ ...frame, draft: i >= live.frames.length })),
  skills: draftRows('Skill'), segments: draftRows('SkillSegment'), Enemy, EnemyAttack, Recipe, Item,
}));
