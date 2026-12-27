// Run the real exporter in a disposable project. Never change the project's own Assets or tables.
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';

const root = fileURLToPath(new URL('../../../../', import.meta.url));
const temp = path.join(root, '.agents/tmp/p4-config');
fs.mkdirSync(temp, {recursive:true});
const run = fs.mkdtempSync(path.join(temp, 'test-'));
const exporter = 'Tools/export-campaign.mjs';
const source = 'Config/Campaign';
fs.mkdirSync(path.join(run, 'Tools'));
fs.copyFileSync(path.join(root, exporter), path.join(run, exporter));
fs.cpSync(path.join(root, source), path.join(run, source), {recursive:true});
function invoke(args, error) {
  const result = spawnSync(process.execPath, [exporter, ...args], {cwd:run, encoding:'utf8'});
  assert.equal(result.status, error ? 1 : 0, result.stderr || args.join(' '));
  if (error) assert.match(result.stderr, error);
}

invoke(['--check']);
assert.equal(fs.existsSync(path.join(run, 'Assets')), false);
const products = [
  ['Data/Campaign.json', 'Data/CombatConfig.json', []],
  ['Campaign/Runtime/Adventure/CampaignTables.cs', 'Scripts/Adventure/CampaignTables.cs', ['--tables']],
];
for (const [output, baseline, flags] of products) {
  invoke(flags);
  invoke([...flags, '--verify']);
  const actual = fs.readFileSync(path.join(run, 'Assets', output));
  const original = path.join(root, '.agents/tmp/m4-sound-win64/Project/Assets', baseline);
  if (fs.existsSync(original)) {
    let expected = fs.readFileSync(original);
    if (output === 'Data/Campaign.json') {
      // P4 separates the two enemies in C3-02. No other changes from the archived M4 build.
      const data = JSON.parse(expected.toString('utf8'));
      const room = data.chapterRooms.find(r => r.nodeId === 'C3-02');
      const warden = room.spawns.find(s => s.instanceId === 'c3-02-hammer');
      assert.equal(warden.enemyId, 'rift_warden');
      assert.equal(warden.x, 439);
      warden.x = 510;
      expected = Buffer.from(JSON.stringify(data, null, 2) + '\n');
    }
    assert.ok(actual.equals(expected), `unexpected campaign diff: ${output}`);
    console.log(`Matches P4 baseline: ${output} (${actual.length} bytes)`);
  } else console.log(`No local B; rebuilt and verified ${output}`);
}
const tests = [
  ['SkillEvents', 'strike,0.35,', 'strike,1.35,', /命中事件/],
  ['SkillSegments', 'windup,atk_windup', 'windup,unknown', /技能段/],
  ['EnemyAttacks', 'watcher_charge,watcher_guard', 'watcher_charge,gatekeeper', /招式归属/],
  ['RiftRules', 'c3-01-post,rift_ebb', 'c3-01-post,rift_hammer', /潮汐规则/],
  ['ChapterSpawns', 'watcher-1,760,500', 'watcher-1,760,590', /出生点/],
  ['Items', 'chase_refund_800', 'missing_modifier', /物品效果/],
  ['Recipes', 'iron_ore:2', 'unknown:2', /材料或金币/],
  ['ChapterEntrances', 'c1_c01_clear|c1_q01_patrol_report', 'c1_c01_clear|c1_q05_chapter_close', /入口不可达/],
  ['Ledger', 'encounter,60,1,once', 'encounter,59,1,once', /等级不足/],
  ['Nodes', 'C2-A|C2-B', 'C2-A|C2-A', /支路/],
  ['Cues', 'Drain,倒流,1,840,180', 'Drain,倒流,1,840,0', /终局节拍/],
  ['Rules', '100.0,100.0', '100.0,NaN', /值无效/],
];
const sentinel = path.join(run, 'previous.json');
fs.writeFileSync(sentinel, 'keep old game data');
for (const [file, before, after, expected] of tests) {
  const csv = path.join(run, source, file + '.csv');
  const clean = fs.readFileSync(csv, 'utf8');
  assert.ok(clean.includes(before), file);
  fs.writeFileSync(csv, clean.replace(before, after));
  invoke(['--out', sentinel], expected);
  assert.equal(fs.readFileSync(sentinel, 'utf8'), 'keep old game data');
  fs.writeFileSync(csv, clean);
}
invoke(['--out', 'Assets/Data/CombatConfig.json'], /不能覆盖旧配置/);
invoke(['--verify', '--out', sentinel], /导出物与表源不符/);
console.log(`PASS: ${tests.length} malformed inputs rejected, old output preserved, legacy path refused, drift detected.`);
