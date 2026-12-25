// Minimal in-memory gatebreaker delta against the M3 catalog and the separate content checker.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { readProject } from '../content-node/tables.mjs';
import { validate } from '../content-node/validate.mjs';

const input = readProject(fileURLToPath(new URL('../../../../', import.meta.url)));
const before = validate(input);
function delta(table) {
  const csv = readFileSync(new URL(`${table}.delta.csv`, import.meta.url), 'utf8');
  const [header, ...rows] = csv.split(/\r?\n/);
  assert.equal(input.csv[table].split(/\r?\n/)[0].replace(/^\uFEFF/, ''), header);
  const matches = rows.filter(r => r.startsWith('gatebreaker_edge,'));
  assert.equal(matches.length, 1);
  return matches[0];
}
const csv = { ...input.csv };
csv.Item = csv.Item.replace(/^gatebreaker_edge,[^\r\n]*/m, delta('Item'));
csv.Recipe = csv.Recipe.trimEnd() + '\n' + delta('Recipe') + '\n';
const after = validate({...input, csv});
assert.equal(before.sources.gatebreaker_edge, undefined);
assert.deepEqual(after.sources.gatebreaker_edge, ['recipe:gatebreaker_edge']);
const oldErrors = before.issues.filter(e => e.code === 'NO_SOURCE' && e.message.includes('gatebreaker_edge'));
assert.equal(oldErrors.length, 1);
assert.deepEqual(after.issues, before.issues.filter(e => !oldErrors.includes(e)));
console.log('PASS gatebreaker_edge: NO_SOURCE -> recipe:gatebreaker_edge; all other issues unchanged.');
