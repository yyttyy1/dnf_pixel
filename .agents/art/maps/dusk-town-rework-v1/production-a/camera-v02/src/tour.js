// Run after lens.js with Node. Samples also drive the GIF so the camera stays identical.
const assert = require('node:assert/strict');
const town = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
assert(town.width > VIEW_W && town.height > VIEW_H);
assert.deepEqual(town.route[0], town.route.at(-1));
assert(new Set(town.sites.map(s => s.id)).size === town.sites.length);
for (const [x,y] of town.route) {
  assert(Number.isInteger(x) && x >= 0 && x < town.width);
  assert(Number.isInteger(y) && y >= 0 && y < town.height);
}
const lens = new TownLens(town);
const stops = lens.stops.filter(p => p.site);
assert.deepEqual(stops.map(p => p.site.id), [...town.sites, town.sites[0]].map(s => s.id));
function check(f) {
  assert(f.left >= 0 && f.top >= 0 && f.left + VIEW_W <= town.width && f.top + VIEW_H <= town.height);
  assert(f.px >= 0 && f.px < VIEW_W && f.py >= 0 && f.py < VIEW_H);
  assert.equal(f.left + f.px, f.x);
  assert.equal(f.top + f.py, f.y);
  if (f.left !== 0 && f.left !== town.width - VIEW_W) assert.equal(f.px, VIEW_W / 2);
  if (f.top !== 0 && f.top !== town.height - VIEW_H) assert.equal(f.py, VIEW_H / 2);
}
const sites = stops.slice(0,-1).map(stop => {
  lens.seek(stop.arrival);
  const f = lens.frame();
  check(f);
  assert.equal(f.x,stop.site.x);
  assert.equal(f.y,stop.site.y);
  return {...stop.site,...f,travel:stop.length};
});
const edges = [];
for (const x of [-2000,5000]) for (const y of [-2000,5000]) {
  lens.move(x, y);
  let f = lens.frame();
  check(f);
  assert.equal(f.px, x < 0 ? 0 : 639);
  assert.equal(f.py, y < 0 ? 0 : 359);
  edges.push(f);
  for (let step = 0; lens.offRoute; ++step) {
    assert(step < 2000);
    lens.advance(1/60);
    const next = lens.frame();
    check(next);
    assert(distance(f, next) < 4);
    f = next;
  }
}
lens.seek(0);
let count = 0, prev = lens.frame();
while (lens.time < lens.duration) {
  lens.advance(1/60);
  const f = lens.frame();
  check(f);
  assert(distance(f,prev) < 4);
  prev = f;
  ++count;
}
assert.deepEqual(lens.frame(),lens.frame(town.sites[0]));
const tour = new TownLens(town, 210, .64);
const frames = [];
const interval = 90;
for (let ms = 0; ms < tour.duration*1000; ms += interval) {
  tour.seek(ms / 1000);
  const f = tour.frame();
  check(f);
  const target = tour.site || tour.stops.find(p => p.site && p.arrival > tour.time).site;
  frames.push({...f, label:target.label, moving:!tour.site, progress:tour.travel/tour.length});
}
console.log(JSON.stringify({sites,edges,count,length:lens.length,duration:lens.duration,interval,frames}));
