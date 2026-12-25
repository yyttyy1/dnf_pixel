// Never write corrupt records. Feed each mutation to the original checker in memory.
import assert from 'node:assert/strict';
import {validate} from '../content-node/validate.mjs';
import {readProject} from '../content-node/tables.mjs';

const {csv} = readProject(process.argv[2]);
const {frames} = readProject(process.argv[3]);
const results = {};
function broken(name, table, edit, code) {
  const rows = csv[table].trimEnd().split('\n');
  edit(rows);
  const mutated = {...csv, [table]: rows.join('\n') + '\n'};
  const {issues} = validate({csv: mutated, frames}, {requireQuests: true});
  const error = issues.find(i => i.severity === 'error' && i.code === code && i.file === table + '.csv');
  assert(error, name);
  results[name] = error;
}
broken('emptyQuest', 'Quest', rs => rs.splice(1), 'EMPTY');
broken('unknownHub', 'Quest', rs => rs[1] = rs[1].replace(',gate,', ',unknown,'), 'UNKNOWN');
broken('duplicateResult', 'Quest', rs => rs[2] = rs[2].replace(/claimedRewards:[^,]+/, rs[1].split(',')[2]), 'DUPLICATE');
broken('missingOutput', 'Quest', rs => rs[1] += '_lost', 'NO_REWARD');
broken('orphan', 'Reward', rs => rs[1] = rs[1].replace(',xp,xp,', '_lost,xp,xp,'), 'UNKNOWN');
broken('zeroXp', 'Reward', rs => rs[1] = rs[1].replace(/\d+$/, '0'), 'POSITIVE');
broken('fakeItem', 'Reward', rs => rs[1] = rs[1].replace('xp,xp,', 'item,unknown,'), 'UNKNOWN');
console.log(JSON.stringify(results));
