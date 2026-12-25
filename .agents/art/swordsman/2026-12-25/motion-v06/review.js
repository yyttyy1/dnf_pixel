'use strict';
const byId = id => document.getElementById(id);
const select = byId('group'), seek = byId('seek'), play = byId('play');
const legend = {
  base: ['原横斩', '双手平刃，右腰收剑', '../B1-recovery/H7/real.gif', 249],
  slow: ['拔刀斩 A · 缓收', '缓慢收柄，再发力', 'draw/real.gif', 629],
  snap: ['拔刀斩 B · 定势', '快速入架，压住再斩', 'draw/snap/real.gif', 709],
  grand: ['大拔刀', '腰肩再蓄力，横扫后稳住', 'grand/real.gif', 829],
  walk: ['慢走', '单手斜垂，另一臂随步摆动', 'walk/real.gif'],
  run: ['跑步', '身体前倾，剑随右手向后带', 'run/real.gif']
};
const cache = new Map();
function load(path) {
  if (!cache.has(path)) {
    const img = new Image();
    img.onerror = () => { byId('problem').textContent = '未载入画面：' + path; };
    img.src = '../' + path;
    cache.set(path, img);
  }
  return cache.get(path);
}
function panel(id, parent) {
  const {duration,frames} = clips[id], [name,subtitle,url,contact] = legend[id];
  const el = document.createElement('article');
  el.innerHTML = `<div class="info"><h2>${name}</h2><span>${subtitle}</span></div>
    <div class="stage"><canvas width="200" height="160" aria-label="${name}"></canvas></div>
    <div class="line"><span>${contact ? `接触姿 ${contact} ms` : '循环'} · ${duration} ms</span><a href="${url}">原速 GIF</a></div>`;
  parent.append(el);
  const ctx = el.querySelector('canvas').getContext('2d');
  frames.forEach(([, path]) => load(path));
  let last;
  return t => {
    const local = contact ? t : t % duration;
    const [, path] = frames.findLast(([at]) => at <= local);
    const img = cache.get(path);
    if (!img.naturalWidth || last === img) return;
    ctx.clearRect(0, 0, 200, 160);
    ctx.drawImage(img, contact ? -48 : -28, -30);
    last = img;
  };
}
let running = !matchMedia('(prefers-reduced-motion: reduce)').matches;
let cuts, steps, duration, elapsed = 0, time = 0, before;
const feet = ['walk','run'].map(id => panel(id, byId('feet')));
function pause(value) {
  running = !value;
  play.textContent = running ? '暂停' : '播放';
  before = undefined;
}
function jump(t) {
  pause(true);
  elapsed = time = t;
}
function setup() {
  const ids = select.value.split(',');
  const group = byId('cuts');
  group.replaceChildren();
  group.classList.toggle('pair', ids.length === 2);
  cuts = ids.map(id => panel(id, group));
  steps = [...new Set(ids.flatMap(id => clips[id].frames.map(([t]) => t)))].sort((a,b) => a-b);
  duration = Math.max(...ids.map(id => clips[id].duration));
  seek.max = duration;
  const markers = byId('jump');
  markers.replaceChildren();
  for (const [label, t] of [['入架',200], ['定势',410], ...ids.map(id => [legend[id][0]+'接触姿',legend[id][3]])]) {
    const btn = document.createElement('button');
    btn.textContent = `${label} · ${t} ms`;
    btn.onclick = () => jump(t);
    markers.append(btn);
  }
  elapsed = time = 0;
  pause(!running);
}
function frame(now) {
  if (running && before !== undefined) {
    const delta = (now - before) * Number(byId('rate').value);
    time = (time + delta) % (duration + 280);
    elapsed += delta;
  }
  before = now;
  const at = Math.min(Math.floor(time), duration);
  for (const show of cuts) show(at);
  for (const show of feet) show(elapsed);
  seek.value = at;
  byId('stamp').value = at + ' ms';
  requestAnimationFrame(frame);
}
select.onchange = setup;
play.onclick = () => pause(running);
byId('reset').onclick = () => { jump(0); pause(false); };
seek.oninput = () => jump(Number(seek.value));
document.addEventListener('keydown', e => {
  if (e.target.matches('select') || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.code === 'Space' && !e.target.matches('button')) pause(running);
  else if (e.key === 'ArrowLeft') jump(steps.findLast(t => t < time) ?? 0);
  else if (e.key === 'ArrowRight') jump(steps.find(t => t > time) ?? duration);
  else return;
  e.preventDefault();
});
setup();
requestAnimationFrame(frame);
