import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { isDeepStrictEqual } from 'node:util';

const local = file => new URL(file, import.meta.url);
const read = file => readFileSync(file, 'utf8').replace(/^\uFEFF/, '');
const record = value => value !== null && typeof value === 'object' && !Array.isArray(value);

function loadVectors() {
  const vectors = JSON.parse(read(local('vectors.json')));
  assert.equal(vectors.format, 'm5-offline-v1');
  const cases = new Map();
  for (const { id, given, steps } of vectors.cases) {
    assert.ok(id && !cases.has(id) && given && steps.length, `用例定义有误：${id}`);
    assert.equal(new Set(steps.map(s => s.id)).size, steps.length, `${id} 检查点重复`);
    for (const step of steps) {
      assert.ok(step.id && step.drive.length && record(step.expect) && Object.keys(step.expect).length,
        `${id}/${step.id} 缺操作或期望`);
    }
    cases.set(id, steps);
  }
  assert.ok(cases.size, '空用例集');
  return cases;
}

function parseRows(text) {
  const rows = [];
  for (const [i, line] of text.split(/\r?\n/).entries()) {
    if (!line.trim()) continue;
    try { rows.push(JSON.parse(line)); }
    catch { throw new Error(`第 ${i + 1} 行不是有效 JSON`); }
  }
  return rows;
}

// Only compare reported observations. No simulation, transport, or clock.
function check(cases, rows) {
  const cursor = new Map();
  for (const [i, row] of rows.entries()) {
    if (!Array.isArray(row) || row.length !== 3 || !record(row[2])) {
      throw new Error(`第 ${i + 1} 条应为 [用例, 检查点, 观测对象]`);
    }
    const [id, at, facts] = row;
    if (!cases.has(id)) throw new Error(`未知用例 ${id}`);
    const index = cursor.get(id) ?? 0;
    const step = cases.get(id)[index];
    if (!step || at !== step.id) {
      throw new Error(`${id}/${at} 检查点不符，期望 ${step?.id ?? '已结束'}`);
    }
    for (const key of new Set([...Object.keys(step.expect), ...Object.keys(facts)])) {
      const where = `${id}/${at}.${key}`;
      if (!Object.hasOwn(facts, key)) throw new Error(`${where} 缺失`);
      if (!Object.hasOwn(step.expect, key)) throw new Error(`${where} 未定义`);
      if (!isDeepStrictEqual(facts[key], step.expect[key])) {
        throw new Error(`${where} 期望 ${JSON.stringify(step.expect[key])}，收到 ${JSON.stringify(facts[key])}`);
      }
    }
    cursor.set(id, index + 1);
  }
  for (const [id, steps] of cases) {
    const missing = steps[cursor.get(id) ?? 0];
    if (missing) throw new Error(`${id}/${missing.id} 缺少观测`);
  }
}

function selfTest(cases) {
  const rows = parseRows(read(local('pass.jsonl')));
  check(cases, rows);
  const negatives = JSON.parse(read(local('negative.json')));
  assert.ok(Object.keys(negatives).length, '空反例集');
  for (const [name, [id, at, key, value]] of Object.entries(negatives)) {
    const bad = structuredClone(rows);
    const row = bad.find(r => r[0] === id && r[1] === at);
    assert.ok(row && Object.hasOwn(row[2], key), `反例 ${name} 定位失败`);
    row[2][key] = value;
    assert.throws(() => check(cases, bad), error => error.message.startsWith(`${id}/${at}.${key} 期望`), name);
  }
  const [first, second, ...rest] = rows;
  const wrongType = structuredClone(rows);
  wrongType.find(r => r[0] === 'guest-menu' && r[1] === 'local')[2].paused = 'false';
  const malformed = [wrongType, [], rows.slice(0, -1), [first, ...rows], [second, first, ...rest],
    [['unknown', 'extra', {}], ...rows], [[first[0], first[1], {}], ...rows.slice(1)],
    [[first[0], first[1], { ...first[2], extra: true }], ...rows.slice(1)], [null, ...rows]];
  for (const bad of malformed) assert.throws(() => check(cases, bad));
  assert.throws(() => parseRows('{'), /有效 JSON/);
  console.log(`离线夹具自检通过：${cases.size} 组 ${rows.length} 个检查点，拒绝 ${Object.keys(negatives).length} 个行为反例、${malformed.length + 1} 个格式或完整性反例。`);
}

try {
  const args = process.argv.slice(2);
  const cases = loadVectors();
  if (args.length === 1 && args[0] === '--self-test') {
    selfTest(cases);
  } else {
    if (args.length === 3 && args[0] === '--case') {
      const id = args[1];
      if (!cases.has(id)) throw new Error(`未知用例 ${id}`);
      for (const key of cases.keys()) if (key !== id) cases.delete(key);
      args.splice(0, 2);
    }
    if (args.length !== 1) throw new Error('用法：node check.mjs --self-test | [--case ID] 观测.jsonl');
    const rows = parseRows(read(args[0]));
    check(cases, rows);
    console.log(`离线观测与期望一致：${cases.size} 组 ${rows.length} 个检查点。`);
  }
} catch (error) {
  console.error(`离线检查失败：${error.message}`);
  process.exitCode = 1;
}
