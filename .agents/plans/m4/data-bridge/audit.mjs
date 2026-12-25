// Run after a successful isolated export. Preserve the unmodified upstream findings too.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {validate} from '../content-node/validate.mjs';
import {readProject, columns} from '../content-node/tables.mjs';

const here = fileURLToPath(new URL('./', import.meta.url));
const root = resolve(here, '../../../..');
const out = resolve(process.argv.slice(2).find(arg => arg !== '--strict') || join(here, 'candidate'));
const input = readProject(root);
const {csv} = readProject(out);
const read = file => readFileSync(join(out, file), 'utf8');
const campaign = JSON.parse(read('prototype/data/config.json'));
const unity = JSON.parse(read('Assets/Data/CombatConfig.json'));
const js = read('prototype/data/config.js');
assert.deepEqual(JSON.parse(js.split('window.GAME_CONFIG = ')[1].trim().slice(0, -1)), campaign);
const flatten = records => Object.entries(records).map(([id, fields]) => ({id, ...fields}));
assert.deepEqual(unity, {...campaign,
  skills: Object.values(campaign.skills).map(({meta,cost,cast,segments,overrideSlots}) => ({...meta,...cost,...cast,segments,overrideSlots})),
  enemies: flatten(campaign.enemies), enemyAttacks: flatten(campaign.enemyAttacks), animations: flatten(campaign.animations)});
const config = Object.fromEntries(Object.entries(csv).filter(([name]) => Object.hasOwn(columns, name)));
const extensions = Object.keys(csv).filter(name => !Object.hasOwn(columns, name)).sort();
assert.deepEqual(extensions, ['Ascension', 'FirstClear', 'Preset', 'Slot']);
const strict = {requireQuests:true};
const {validate: adapted} = await import(pathToFileURL(join(out, 'Tools/content.mjs')));
const baseline = validate(input, strict);
const original = validate({csv, frames:input.frames}, strict);
const merged = adapted({csv:config, frames:input.frames, campaign}, strict);
const summarize = report => {
  const errors = report.issues.filter(i => i.severity === 'error');
  const groups = Object.groupBy(report.issues, i => i.code);
  return {referencesChecked:report.referencesChecked, errors:errors.length, warnings:report.issues.length-errors.length,
    codes:Object.fromEntries(Object.entries(groups).map(([key, group]) => [key, group.length]))};
};
const missingQuests = new Set(['Quest.csv','Reward.csv']);
const unexpected = merged.issues.filter(i => !(i.code === 'TABLE_MISSING' && missingQuests.has(i.file)) &&
  !['FRAME_MISSING', 'PLACEHOLDER', 'FRAME_AMBIGUOUS'].includes(i.code));
assert(merged.referencesChecked && !unexpected.length, JSON.stringify(unexpected));
assert.deepEqual(merged.sources.gatebreaker_edge, ['recipe:gatebreaker_edge']);
assert.deepEqual(merged.sources.rail_shoulders, ['recipe:forge_steel']);
assert.equal(Object.keys(merged.sources).length, campaign.items.length);
const report = {
  options:strict, exportsEqual:true,
  originalM3: {...summarize(baseline), issues:baseline.issues},
  originalCheckerOnM4: {...summarize(original), issues:original.issues},
  candidate: {...summarize(merged), extensionsValidatedByExporter:extensions,
    tables:merged.tables, issues:merged.issues, sources:merged.sources,
    frames:{total:merged.frames.length, placeholders:merged.frames.filter(r => r.placeholder).length,
      unmatched:merged.frames.filter(r => !r.paths.length).map(r => r.name)}},
};
console.log(JSON.stringify(report, null, 2));
if (process.argv.includes('--strict') && report.candidate.errors) process.exitCode = 1;
