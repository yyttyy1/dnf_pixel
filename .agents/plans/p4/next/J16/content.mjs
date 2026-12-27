// Reuse the project's existing content validator on J16, not the historical fixture.
import { readFileSync, writeFileSync } from 'node:fs';
import { basename, join } from 'node:path';
import assert from 'node:assert/strict';
import { readProject } from '../../../m4/data-bridge/candidate/Tools/tables.mjs';
import { validate } from '../../../m4/data-bridge/candidate/Tools/content.mjs';

const root = process.cwd();
const input = readProject(root);
const campaign = JSON.parse(readFileSync(join(root, 'Assets/Data/Campaign.json'), 'utf8'));
const result = validate({...input, campaign}, {referencesOnly:true});
const png = Map.groupBy(input.frames, name => basename(name, '.png'));
const frames = campaign.animations.flatMap(a => a.frames);
assert.equal(frames.length, 32);
for (const name of frames) assert.equal(png.get(name)?.length, 1, name);
result.campaignFrames = frames.map(name => png.get(name)[0]);
const sources = new Map([['worn_sword', 'NewProfile']]);
const unlocks = new Set(campaign.progression.flatMap(p => p.unlocks));
const totals = new Map();
for (const clear of campaign.firstClears) {
  for (const {itemId, quantity} of clear.grants) {
    totals.set(itemId, (totals.get(itemId) ?? 0) + quantity);
    sources.set(itemId, `firstClear:${clear.nodeId}`);
  }
  for (const token of clear.blueprints) unlocks.add(token);
}
for (const recipe of campaign.recipes) {
  assert.ok(!recipe.unlockFlag || unlocks.has(recipe.unlockFlag), recipe.id);
  for (const {itemId, quantity} of recipe.materialCosts) {
    assert.ok(totals.get(itemId) >= quantity, `${recipe.id} requires ${itemId}`);
  }
  sources.set(recipe.outputItem, `recipe:${recipe.id}`);
}
for (const row of campaign.dropTable) {
  if (row.entryKind === 'item' && !row.guarantee && row.firstClearOnly && row.weight > 0 && row.quantity > 0 &&
      campaign.firstClears.some(c => c.optionalPool === row.room) && !sources.has(row.entry)) {
    sources.set(row.entry, `roll:${row.id}`);
  }
}
for (const item of campaign.items) assert.ok(sources.has(item.id), item.id);
result.campaignSources = Object.fromEntries(sources);
console.log('Campaign items with sources:', sources.size, 'recipes:', campaign.recipes.length);
writeFileSync(join(root, '../content.json'), JSON.stringify(result, null, 2)+'\n');
console.log('Legacy frames:', result.frames.length, 'Campaign:', frames.length, result.issues);
assert.ok(result.referencesChecked);
assert.deepEqual(result.issues.filter(i => i.severity === 'error'), []);
