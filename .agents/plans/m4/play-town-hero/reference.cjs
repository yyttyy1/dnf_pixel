// Emit traces from the frozen JS, including its own paired pose coverage suite.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const art = path.resolve(__dirname, '../../../art');
const motion = path.join(art, 'swordsman/2026-12-25/motion-link-v01');
const town = path.join(art, 'maps/dusk-town-rework-v1/production-a');
require(path.join(motion, 'motion.js'));
const create = SwordMotion.create;
let serial = 0, lines = '';
function row(n, op, ms, x, y, run, f, moves = []) {
  lines += [n, op, ms, x, y, +run, f.id, f.state, f.face, f.x, f.dx, f.ms, f.remaining, ...moves].join('\t') + '\n';
  if (lines.length > 65536) { process.stdout.write(lines); lines = ''; }
}
SwordMotion.create = face => {
  const n = ++serial, a = create(face);
  row(n, 'reset', 0, face, 0, false, a.frame);
  return { get frame() {return a.frame;}, step(ms, x, run) {
    const f = a.step(ms, x, run);
    row(n, 'step', ms, x, 0, run, f);
    return f;
  }};
};
console.log = console.error;
require(path.join(motion, 'check.js'));
for (const face of [-1, 1]) {
  const a = SwordMotion.create(face);
  for (const ms of [0, 700, 980, 1680, 700.25]) a.step(ms, 0, false);
  for (const x of [1, -1, 0, 2, -2, 0])
    for (const ms of [0, 29.75, 0.25, 30, 50, 444, 1320.5, 4850]) a.step(ms, x, ms >= 50);
}

// Exercise the actual browser tick and animation loop without a browser or keyboard binding.
const src = fs.readFileSync(path.join(town, 'stroll-v02/src/game.js'), 'utf8');
const nav = require(path.join(town, 'nav-v02/nav.json'));
const clip = (from,to) => src.slice(src.indexOf(from),src.indexOf(to));
const simulate = new Function('actor','nav','keys','move', `
  ${clip('const DRAW_W', 'let layers')}
  let previous = 1, bearing = null, blocked = '', panel = null, mapOpen = false;
  function draw() {} function requestAnimationFrame() {}
  ${clip('function stop()', 'function nearest()')}
  ${clip('function animate(now)', 'async function start()')}
  return ms => ms === 0 ? tick(0) : animate(previous + ms);
`);
for (const face of [-1,1]) {
  const n = ++serial, a = create(face), keys = new Set(), moves = [];
  let allow;
  const step = simulate(a, nav, keys, (dx,dy) => { moves.push([dx,dy,+allow].join(',')); return allow; });
  row(n, 'reset', 0, face, 0, false, a.frame);
  function input(x,y,run,count,canMove=true) {
    keys.clear(); allow = canMove;
    if (x) keys.add(x > 0 ? 'ArrowRight' : 'ArrowLeft');
    if (y) keys.add(y > 0 ? 'ArrowDown' : 'ArrowUp');
    if (run) keys.add(src.match(/actor\.step\(dt, dir, keys\.has\('([^']+)'/)[1]);
    for (let i=0; i<count; ++i) {
      const ms = [0, 5, 9.75, 16.25, 32, 45.5, 50, 200][i % 8];
      moves.length = 0;
      step(ms);
      row(n, 'town', ms, x, y, run, a.frame, moves);
    }
  }
  for (const x of [-1,0,1]) for (const y of [-1,0,1]) {
    input(x,y,false,35); input(x,y,true,32); input(-x,-y,true,45);
    input(-x,-y,true,20,false); input(-x,-y,true,24); // remain blocked
    input(0,0,false,2); input(-x,-y,true,28); input(0,0,false,22);
  }
  input(1,1,true,36); input(-1,0,true,4,false); input(-1,0,true,30);
}
process.stdout.write(lines);
