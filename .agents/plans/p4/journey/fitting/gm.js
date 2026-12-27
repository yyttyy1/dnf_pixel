'use strict';
const zoom = el('detail').getContext('2d');
const moves = {idle:'站街',x:'横斩',walk:'走路',run:'跑步'};
function play(on) {
  running = on;
  last = performance.now();
  el('play').textContent = on ? '暂停' : '播放';
}
function seek(index) {
  play(false);
  const n = clip.frames.length;
  actor.frame = (index + n) % n;
  actor.elapsed = clip.frames[actor.frame].ms;
  draw();
}
function selectMove(action) {
  const attack = action === 'x';
  const frames = attack ? J47.frames.filter(f => f.id.startsWith('x'))
    : J48.frames.filter(f => f.action === action && f.side === actor.side);
  const next = action === 'idle' ? actor.views[actor.angle]
    : attack ? {pack:'J47',frames,flip:actor.side < 0,duration:520} : {pack:'J48',frames};
  const hit = next.frames.findIndex(f => f.id === 'x249');
  if (actor.action !== action) {
    play(false);
    actor.action = action;
    actor.frame = Math.max(0,hit);
    actor.elapsed = next.frames[actor.frame].ms;
  }
  el('contact').hidden = hit < 0;
  el('contact').onclick = () => seek(hit);
  el('seek').max = next.frames.length - 1;
  chooseClip(next);
}
function choose(id) {
  play(false);
  actor = actors.find(a => a.id === id);
  clothes();
  const ids = actor.id === 'swordsman' ? ['idle','x'] : ['idle','walk','run'];
  options('moves',ids.map(id => ({id,name:moves[id]})),actor.action,selectMove);
  selectMove(actor.action);
}
afterDraw = f => {
  const [x,y] = f.gripMain;
  zoom.clearRect(0,0,50,30);
  zoom.drawImage(hero,(clip.flip ? 255-x : x)-25,y-15,50,30,0,0,50,30);
  el('seek').value = actor.frame;
  el('stamp').value = f.ms+' ms';
  el('contact').setAttribute('aria-pressed', f.id === 'x249');
  const face = actor.action === 'idle' ? names[actor.angle] : actor.side > 0 ? '向右' : '向左';
  el('caption').textContent = [actor.name, moves[actor.action], face,
    `${actor.frame+1} / ${clip.frames.length} 帧`, `握点 (${clip.flip ? 255-x : x}, ${y})`].join(' · ');
  hero.dataset.frame = f.id;
};
start(() => {
  el('play').onclick = () => play(!running);
  el('slow').onclick = () => {
    speed = speed === 1 ? .25 : 1;
    el('slow').setAttribute('aria-pressed',speed === .25);
  };
  el('prev').onclick = () => seek(actor.frame-1);
  el('next').onclick = () => seek(actor.frame+1);
  el('seek').oninput = e => seek(Number(e.target.value));
  el('face').onclick = () => {
    if (actor.action === 'idle') return turn(1);
    actor.side *= -1;
    selectMove(actor.action);
  };
  options('layers',[{id:'all',name:'全身'},{id:'body',name:'去武器'},{id:'weapon',name:'仅武器'}],
    mode,id => {mode = id; draw();});
  new ResizeObserver(([entry]) => {
    const scale = Math.max(1,Math.min(3,Math.floor(entry.contentRect.width/256)));
    hero.style.width = 256 * scale + 'px';
  }).observe(el('stage'));
  options('actors',actors,actors[0].id,choose);
  choose(actors[0].id);
  el('moves').lastChild.click();
}, window.actions);
