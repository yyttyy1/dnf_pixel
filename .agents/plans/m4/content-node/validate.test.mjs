import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validate } from './validate.mjs';
import { valid, unknown, noOutput, changed } from './fixtures.mjs';

function at(result, code, file, line, field) {
  assert.ok(result.issues.some(i => i.severity === 'error' && i.code === code &&
    i.file === `${file}.csv` && i.line === line && i.field === field), `${file}:${line}.${field} 缺 ${code}`);
}

test('有效整链：新档、掉落、制作和复合任务奖励分别成立', () => {
  const result = validate(valid, { requireQuests: true });
  assert.deepEqual(result.issues, []);
  assert.deepEqual(result.sources, {
    worn_sword: ['NewProfile'], ore: ['drop:ore1'], blade: ['recipe:forge'], charm: ['quest:q1'],
  });
});

test('未知引用保留物理起始行与列名，包括跨行引号、BOM 与 CRLF', () => {
  const result = validate(unknown);
  at(result, 'FRAME_MISSING', 'Animation', 4, 'Frames');
  at(result, 'UNKNOWN', 'SkillSegment', 3, 'Anim');
  at(result, 'UNKNOWN', 'SkillEvent', 2, 'SegmentIndex');
  at(result, 'UNKNOWN', 'DropTable', 3, 'Room');
  at(result, 'UNKNOWN', 'DropTable', 3, 'Entry');
  at(result, 'MATERIAL', 'Recipe', 2, 'MaterialCosts');
  at(result, 'UNKNOWN', 'WorldRoute', 2, 'Layer');
});

test('无结果任务、孤立奖励和零数量物品无法构成来源', () => {
  const result = validate(noOutput);
  at(result, 'REQUIRED', 'Quest', 2, 'ResultFlag');
  at(result, 'NO_REWARD', 'Quest', 2, 'RewardId');
  at(result, 'UNKNOWN', 'Reward', 2, 'RewardId');
  at(result, 'POSITIVE', 'Reward', 3, 'Quantity');
  at(result, 'NO_SOURCE', 'Item', 5, 'Id');
});

test('任务入口无效、奖励包破损或入口靠自身发放的材料解锁', () => {
  const missing = validate(changed({ Quest: ['board', 'unknown'] }));
  at(missing, 'UNKNOWN', 'Quest', 2, 'EntryId');
  at(missing, 'NO_SOURCE', 'Item', 5, 'Id');
  const broken = validate(changed({ Reward: ['xp,20', 'xp,0'] }));
  at(broken, 'NO_REWARD', 'Quest', 2, 'RewardId');
  at(broken, 'NO_SOURCE', 'Item', 5, 'Id');
  const circular = validate(changed({
    WorldInteractable: ['none,,0', 'item,ore,4'], Reward: ['charm,1', 'ore,1'],
  }));
  at(circular, 'LOCKED_QUEST', 'Quest', 2, 'EntryId');
});

test('同名占位或歧义资源不能通过，诊断模式仍拒绝非法帧名和断链', () => {
  const input = changed({ Animation: ['收势', '占位动作名'] });
  input.frames.push('Other/combo_a.png');
  const result = validate(input);
  at(result, 'PLACEHOLDER', 'Animation', 4, 'Frames');
  at(result, 'FRAME_AMBIGUOUS', 'Animation', 2, 'Frames');
  const bad = validate(changed({
    Animation: ['combo_b', 'combo_b||../walk'], SkillSegment: ['windup,next', 'windup,end'],
  }), { referencesOnly: true });
  at(bad, 'FRAME_NAME', 'Animation', 4, 'Frames');
  at(bad, 'CHAIN', 'SkillSegment', 2, 'Chain');
});

test('首通池同次只能抽一条，不能拼出两份材料；可重复掉落可提供来源', () => {
  const input = changed({ DropTable: ['ore,1,3,1,1', 'ore,1,1,0,1\nore2,1,item,ore,1,1,0,1'] });
  const result = validate(input);
  at(result, 'INSUFFICIENT_SOURCE', 'Recipe', 2, 'MaterialCosts');
  at(result, 'NO_SOURCE', 'Item', 3, 'Id');
  input.csv.DropTable = input.csv.DropTable.replace('ore,1,1,0,1', 'ore,1,1,0,0');
  assert.deepEqual(validate(input).issues, []);
});

test('任务两表均缺明确 NA；单表、强制检查、空表、必需表缺失均阻断', () => {
  const neither = changed({ Quest: null, Reward: null });
  const audit = validate(neither, { referencesOnly: true });
  assert.equal(audit.tables.Quest, 'not-applicable');
  assert.equal(audit.tables.Reward, 'not-applicable');
  assert.equal(audit.issues.filter(i => i.severity === 'error').length, 0);
  const strict = validate(neither, { requireQuests: true });
  at(strict, 'TABLE_MISSING', 'Quest', 0, '');
  at(strict, 'TABLE_MISSING', 'Reward', 0, '');
  at(strict, 'NO_SOURCE', 'Item', 5, 'Id');
  at(validate(changed({ Reward: null })), 'TABLE_MISSING', 'Reward', 0, '');
  at(validate(changed({ Quest: ['\npatrol,board,patrol.done,q1', ''] })), 'EMPTY', 'Quest', 1, '');
  at(validate(changed({ DropTable: null })), 'TABLE_MISSING', 'DropTable', 0, '');
});

test('损坏的表头或引号不能被当作有效输入', () => {
  at(validate(changed({ Animation: ['Frames', 'Frmaes'] })), 'HEADER', 'Animation', 1, '');
  at(validate(changed({ Animation: ['第二行"', '第二行'] })), 'CSV', 'Animation', 2, '');
});
