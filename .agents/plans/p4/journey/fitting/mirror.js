'use strict';
// Shared renderer: the player supplies only standing poses. The separate GM page adds clips.
const el = id => document.getElementById(id);
const angles = ['diagonal','right','back','left','front'];
const names = ['斜站','右侧','背面','左侧','正面'];
const hero = el('hero');
const ctx = hero.getContext('2d');
const part = document.createElement('canvas');
part.width = hero.width;
part.height = hero.height;
const paint = part.getContext('2d', {willReadFrequently:true});
const art = new Map();

async function load(pack) {
  const img = new Image();
  img.src = pack.url;
  await img.decode();
  for (const [path, rect] of Object.entries(pack.layers)) art.set(path, {img, rect});
}

function layer(dest, key, role, tone) {
  const {img,rect} = art.get(key);
  if (!rect.length) return; // Empty item.
  const [x,y,w,h,dx,dy] = rect;
  if (tone === 'original' || !J55.masks[role][key]?.length) {
    dest.drawImage(img,x,y,w,h,dx,dy,w,h);
    return;
  }
  // J55 masks use uncropped, unflipped source coordinates, including sleeves and fingers.
  paint.clearRect(0,0,256,192);
  paint.drawImage(img,x,y,w,h,dx,dy,w,h);
  const data = paint.getImageData(0,0,256,192);
  paint.putImageData(J55.apply(data,role,tone,key),0,0);
  dest.drawImage(part,0,0);
}

function makeActor(id,name,diagonal,turns,weapon) {
  const data = window[diagonal];
  const idle = data.frames.filter(f => f.side == null || (f.action === 'idle' && f.side === 1));
  const views = angles.map((angle,i) => ({
    pack:i ? turns : diagonal,
    frames:i ? window[turns].frames.filter(f => f.view === angle) : idle
  }));
  return {id,name,data,views,weapon,sleeve:'base',tone:'original',angle:0,action:'idle',
          elapsed:0,frame:0,side:1};
}

let actors, actor, clip, duration, last, running = true, speed = 1, mode = 'all';
let afterDraw = () => {};
function chooseClip(next) {
  clip = next;
  const end = clip.frames.at(-1);
  duration = clip.duration ?? end.ms + (end.durationMs ?? end.holdMs);
  draw();
}

function turn(step) {
  actor.angle = (actor.angle + step + angles.length) % angles.length;
  chooseClip(actor.views[actor.angle]);
}
function draw() {
  const f = clip.frames[actor.frame];
  const shirt = f.sleeves?.[actor.sleeve];
  const held = mode !== 'body' && f.weapons[actor.weapon].image;
  const layers = mode === 'weapon' ? [held] : [f.weaponBehind && held, f.body, shirt?.back,
    !f.weaponBehind && held, shirt?.front, f.hands];
  ctx.clearRect(0,0,256,192);
  ctx.save();
  if (clip.flip) { ctx.translate(256,0); ctx.scale(-1,1); }
  for (const path of layers) if (path) layer(ctx,clip.pack+'/'+path,actor.id,actor.tone);
  ctx.restore();
  afterDraw(f);
}

function tick(now) {
  // The browser's current animation timestamp may predate a Play click in this frame.
  now = Math.max(now,last);
  if (running) {
    actor.elapsed = (actor.elapsed + (now-last)*speed) % duration;
    const index = clip.frames.findLastIndex(f => f.ms <= actor.elapsed);
    if (index !== actor.frame) { actor.frame = index; draw(); }
  }
  last = now;
  requestAnimationFrame(tick);
}

function options(id, items, current, select, decorate) {
  const box = el(id);
  box.replaceChildren(...items.map(item => {
    const button = document.createElement('button');
    button.textContent = item.id === 'none' ? '空手' : item.name;
    button.dataset.id = item.id;
    button.setAttribute('aria-pressed', item.id === current);
    decorate?.(button, item);
    button.onclick = () => {
      if (button.getAttribute('aria-pressed') === 'true') return;
      for (const peer of box.children) peer.setAttribute('aria-pressed', peer === button);
      select(item.id);
    };
    return button;
  }));
}

function clothes(icon) {
  const wear = field => id => { actor[field] = id; draw(); };
  options('weapons', actor.data.weapons, actor.weapon, wear('weapon'), icon);
  el('dress').hidden = !actor.data.sleeves;
  options('sleeves', actor.data.sleeves ?? [], actor.sleeve, wear('sleeve'), icon);
  options('tones', J55.tones, actor.tone, wear('tone'), (button,tone) => {
    button.style.setProperty('--tone',tone.swatches?.[actor.id] || tone.swatch);
  });
}
async function start(setup,extra) {
  try {
    await load(window.standing);
    if (extra) await load(extra);
    actors = [makeActor('swordsman','剑士','J53','J58','gatebreaker_edge'),
              makeActor('summoner','召唤师','J48','J54','gatebreaker_staff')];
    setup();
    el('notice').hidden = true;
    last = performance.now();
    requestAnimationFrame(tick);
  } catch (error) {
    el('notice').textContent = '衣装未能载入，请检查素材文件。';
    console.error(error);
  }
}
