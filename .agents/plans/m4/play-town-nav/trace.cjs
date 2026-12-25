// Replay the saved Edge key durations through the original stroll code, without a browser or writes.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const [town, work] = process.argv.slice(2);
const read = file => fs.readFileSync(path.join(town, file), 'utf8');
const checks = JSON.parse(read('stroll-v02/checks.json'));
const bundle = {nav: JSON.parse(read('nav-v02/nav.json')), sites: JSON.parse(read('districts-v02/sites.json'))};
const sources = [read('../../../swordsman/2026-12-25/motion-link-v01/motion.js'),
  read('camera-v02/src/lens.js'), read('stroll-v02/src/game.js').split('start().catch(')[0]];
const stub = {getContext: () => ({})};
const context = vm.createContext({bundle, document: {querySelector: () => stub,
  querySelectorAll: () => [], createElement: () => stub}, addEventListener() {}, requestAnimationFrame() {},
  red: Object.fromEntries(['broken', 'repaired'].map(key => [key, fs.readFileSync(path.join(work, key+'.bytes'))])),
  emit: line => process.stdout.write(line+'\n')});
vm.runInContext(sources.join('\n') + `
  masks = red; ready = true; draw = compose = () => {};
  const rawMove = move;
  move = (dx, dy) => {
    const moved = rawMove(dx, dy), f = lens.frame(foot);
    emit([dx, dy, choice === 'bridge' ? 1 : 0, +moved, foot.x, foot.y,
      f.left, f.top, f.px, f.py, nearest()?.id ?? '-'].join(' '));
    return moved;
  };
  let now = 1;
  animate(now);
  this.reset = () => {
    stop(); actor.reset(1); Object.assign(foot, nav.spawn); choice = 'unselected'; emit('reset');
  };
  this.leg = ({key, run, count}) => {
    if (run) press('ShiftLeft');
    press(key);
    for (let i = 0; i < count; ++i) animate(now += 20);
    const wall = !!blocked;
    press('Escape');
    return wall;
  };
  this.point = () => [foot.x, foot.y, nearest()?.id, choice];
  this.visit = cancel => {press('KeyZ'); press(cancel ? 'Escape' : 'KeyZ');};
  this.drift = () => {
    for (let i = 0; i < 250; ++i) move(Math.sin(i * .27) * 14, Math.cos(i * .19) * 15 - 3);
  };
`, context);

let visited = 0;
function visit() {
  const [x,y,id,choice] = context.point(), action = checks.actions[visited++];
  assert.deepEqual({x,y,id,choice}, {x:action.x,y:action.y,id:action.id,choice:action.choice});
  context.visit(visited === 2); // The first bridge confirmation is cancelled.
}
assert.equal(checks.steps.length, 48);
context.reset(); visit();
for (const [i, step] of checks.steps.entries()) {
  if (i === 35) context.reset(); // Reload for the bell tower branch.
  assert.equal(context.leg(step), step.wall, 'wall at leg '+i);
  const [x, y] = context.point();
  assert.deepEqual([x, y], [step.x, step.y], 'endpoint at leg '+i);
  while (visited < checks.actions.length && checks.actions[visited].x === x && checks.actions[visited].y === y) visit();
}
assert.equal(visited, 12);
context.reset(); context.drift();
