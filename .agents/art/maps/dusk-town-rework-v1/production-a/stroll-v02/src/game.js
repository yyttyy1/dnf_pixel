const $ = sel => document.querySelector(sel);
const canvas = $('canvas'), paint = canvas.getContext('2d', {alpha:false});
paint.imageSmoothingEnabled = false;
const {nav, sites, routes, slots} = bundle;
const world = document.createElement('canvas');
world.width = nav.width; world.height = nav.height;
const back = world.getContext('2d', {willReadFrequently:true});
const lens = new TownLens(sites), actor = SwordMotion.create(1);
const foot = {...nav.spawn}, keys = new Set();
const DRAW_W = 112, DRAW_H = 84, SCALE = DRAW_W / 256;
let layers, masks, pages, ready = false, previous = 0;
let choice = 'unselected', inn = false, lamp = 0, style = 0, mapOpen = false, panel = null;
let bearing = null, blocked = '';

async function unpack(data) {
  return Object.fromEntries(await Promise.all(Object.entries(data).map(async ([key,url]) => {
    const img = new Image(); img.src = url; await img.decode();
    return [key,img];
  })));
}

function compose() {
  const layer = id => back.drawImage(layers[id], 0, 0);
  layer('base');
  if (choice === 'bridge') layer('bridge_open');
  layer(choice === 'clock' ? 'clock_ringing' : 'clock_stopped');
  if (lamp) layer('lamp_gate_on');
  if (lamp === 2) layer('lamps_all_on');
  if (inn) layer('inn_open');
  if (lamp === 2) layer('lamplighter_rescued');
}

function walkable(x,y) {
  if (x<0 || y<0 || x>=nav.width || y>=nav.height) return false;
  const mask = choice === 'bridge' ? masks.repaired : masks.broken;
  return mask[Math.floor(x) + Math.floor(y)*nav.width] === nav.passValue;
}

// The PNG already includes the character radius. Sample each axis, even during a sprint.
function move(dx,dy) {
  const count = Math.ceil(Math.hypot(dx,dy)/nav.movement.maxStepPx);
  const ox = foot.x, oy = foot.y;
  for (let i=0;i<count;++i) {
    if (walkable(foot.x+dx/count, foot.y)) foot.x += dx/count;
    if (walkable(foot.x,foot.y+dy/count)) foot.y += dy/count;
  }
  return foot.x!==ox || foot.y!==oy;
}

function stop() {
  keys.clear(); bearing = null; blocked = '';
  actor.reset(actor.frame.face);
}

function tick(dt) {
  if (mapOpen || panel) return;
  const x = +keys.has('ArrowRight') - +keys.has('ArrowLeft');
  const y = +keys.has('ArrowDown') - +keys.has('ArrowUp');
  const vector = `${x},${y}`;
  const held = x || y;
  if (blocked !== vector) blocked = '';
  const dir = held && !blocked ? x || actor.frame.face : 0;
  const frame = actor.step(dt, dir, keys.has('ShiftLeft') || keys.has('ShiftRight'));
  // Complete a braking stride along its original heading before mirroring the body.
  if (dir && frame.face === dir) {
    const norm = Math.hypot(x,y);
    bearing = {x:x/norm, y:y*nav.movement.depthMultiplier/norm};
  }
  if (frame.state === 'idle') bearing = null;
  if (!bearing || !frame.dx) return;
  const travel = Math.abs(frame.dx)*SCALE;
  if (!move(bearing.x*travel,bearing.y*travel)) {
    if (dir === frame.face) blocked = vector;
    bearing = null;
    actor.reset(frame.face);
  }
}

function nearest() {
  let best = null, limit = nav.rules.maxDistanceSquaredExclusive;
  for (const row of nav.interactables) {
    if (lamp === 2 && row.outcomeValue === nav.rules.hideClueForEvent) continue;
    const d = (row.x-foot.x)**2 + (row.y-foot.y)**2;
    if (d < limit) { best = row; limit = d; }
  }
  return best;
}

function drawHero({px,py}) {
  const {face,id} = actor.frame, slot = slots[id];
  const page = pages[slot>>6][['base','sleeve','sword','both'][style]];
  paint.save();
  paint.translate(px,py); paint.scale(face,1);
  paint.fillStyle='#37232552';
  paint.fillRect(-10,-2,20,4); paint.fillRect(-13,-1,26,2);
  paint.drawImage(page, (slot%8)*256, (slot%64>>3)*192, 256,192,
    -DRAW_W/2, -Math.round(179.5*SCALE), DRAW_W, DRAW_H);
  paint.restore();
}

function drawMap() {
  const ratio = VIEW_W/nav.width;
  paint.drawImage(world,0,0,VIEW_W,VIEW_H);
  paint.fillStyle = '#152f3240'; paint.fillRect(0,0,VIEW_W,VIEW_H);
  paint.font = 'bold 12px "Microsoft YaHei UI",sans-serif';
  paint.textAlign = 'center'; paint.textBaseline = 'middle';
  const markerX = Math.round(foot.x*ratio), markerY = Math.round(foot.y*ratio);
  for (const r of nav.interactables) {
    const x = Math.round(r.x*ratio), y = Math.round(r.y*ratio);
    const label = lamp===2 && r.type==='clue' ? '点灯人' : r.label;
    const w = Math.ceil(paint.measureText(label).width/2)+6;
    const labelY = Math.abs(x-markerX)<w+6 && Math.abs(y-15-markerY)<17 ? y+17 : y-15;
    paint.fillStyle = '#152832ee'; paint.fillRect(x-w,labelY-10,w*2,19);
    paint.fillStyle = '#ffda91'; paint.fillText(label,x,labelY);
    paint.fillRect(x-2,y-3,5,5);
  }
  const x = markerX, y = markerY;
  paint.fillStyle = '#133e47'; paint.fillRect(x-5,y-5,11,11);
  paint.fillStyle = '#fff'; paint.fillRect(x-4,y-4,9,9);
  paint.fillStyle = '#159e98'; paint.fillRect(x-2,y-2,5,5);
}

const choiceName = () => ({bridge:'断桥',clock:'钟楼'})[choice];
const routeName = () => routes[choice] || '西边断桥、东北钟楼，任选一处修复。';
function siteText(row) {
  switch (row.id) {
    case 'gate': return '路牌　' + routeName();
    case 'notice_board': return [choiceName() ? `${choiceName()}已修复` : '等待修桥或修钟',
        inn ? '药炉已开' : '药炉未开', ['灯未亮','镇口亮灯 · 预览','全街亮灯 · 预览'][lamp]].join('　/　');
    case 'dojo': return '道场可练剑、挑战试炼。散步时只参观场地。';
    case 'workshop': return '这里可制作和强化装备。散步时只参观工坊。';
    case 'storage': return '试穿：Q 换上衣，E 换剑。可随时搭配，不消耗材料。';
    case 'inn': return '药炉已营业。走到街边可以看见店门的变化。';
    case 'cracked_wall': return row.description;
    default: return choice === row.outcomeValue ? `已修复　${routeName()}` : `铜丝绳已用于${choiceName()}，本次无法修复这里。`;
  }
}

function interact() {
  if (mapOpen) return;
  const row = nearest();
  if (!row) return;
  if (panel) {
    if (panel.confirm && panel.row === row && choice === 'unselected') {
      choice = row.outcomeValue;
      compose();
    }
    panel = null;
    return;
  }
  stop();
  panel = {row, confirm:row.type === 'repair' && choice === 'unselected'};
  if (row.outcomeKind === 'rest') { inn = true; compose(); }
}

function caption() {
  if (mapOpen) return ['街区全图','青白方块是你的位置。金色标记是附近可查看的地标。','M  收起'];
  if (panel) {
    const {row,confirm} = panel;
    if (confirm) return [row.label,row.confirm,'Z  修复　Esc  取消'];
    return [row.label,siteText(row),'Z  返回'];
  }
  const row = nearest();
  if (row) {
    let text = ({dojo:'剑士们在这里练习招式。',notice_board:'查看修复进度和街灯近况。',
      storage:'这里陈列着衣装和佩剑。',workshop:'铁匠的炉火正旺。'})[row.id] || row.prompt;
    if (row.id === 'gate') text = '路牌上标记着镇外的路线。';
    if (row.id === 'inn') text = inn ? '药炉已营业。' : '查看旅店，点起药炉。';
    if (row.type === 'repair') text = choiceName() ? siteText(row) : row.description;
    return [row.label,text,'Z  查看'];
  }
  let nearestSite = sites.sites.reduce((a,b) => distance(foot,a)<distance(foot,b) ? a : b);
  const area = distance(foot,nearestSite)<96 ? nearestSite.label : '铃庭环街';
  return [area,choiceName() ? `已修复${choiceName()}　·　${routeName()}` : '往西到断桥，往东北到钟楼。铜丝绳只够修一处。','M  街图'];
}

function updateText(id,text) {
  const el = $('#'+id);
  if (el.textContent !== text) el.textContent = text;
}
function draw() {
  const f = lens.frame(foot);
  if (mapOpen) drawMap();
  else {
    paint.drawImage(world,f.left,f.top,VIEW_W,VIEW_H,0,0,VIEW_W,VIEW_H);
    drawHero(f);
  }
  const [name,details,action] = caption();
  updateText('name',name); updateText('details',details); updateText('action',action);
  updateText('cord',choiceName() ? `${choiceName()}已修复` : '铜丝绳 × 1');
  updateText('sleeve',style&1 ? '霜蓝阔袖' : '换袖');
  updateText('sword',style&2 ? '嵌金宽剑' : '换剑');
  updateText('lamps',['灯景预览','预览 · 镇口','预览 · 全街'][lamp]);
  for (const [key,on] of Object.entries({KeyQ:style&1,KeyE:style&2,KeyL:lamp,KeyM:mapOpen})) {
    const button = $(`[data-code="${key}"]`);
    if (button.getAttribute('aria-pressed') !== String(!!on)) button.setAttribute('aria-pressed',!!on);
  }
}

function press(code) {
  if (!ready) return;
  switch (code) {
    case 'KeyQ': style ^= 1; break;
    case 'KeyE': style ^= 2; break;
    case 'KeyL': lamp = (lamp+1)%3; panel=null; compose(); break;
    case 'KeyM': stop(); panel=null; mapOpen=!mapOpen; break;
    case 'KeyZ': interact(); break;
    case 'Escape': stop(); panel=null; mapOpen=false; break;
    default:
      if (mapOpen || panel) return;
      keys.add(code);
      tick(0);
  }
  draw();
}
const gameKeys = ['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','ShiftLeft','ShiftRight',
  'KeyQ','KeyE','KeyL','KeyM','KeyZ','Escape'];
addEventListener('keydown',e => {
  if (!gameKeys.includes(e.code) || e.ctrlKey || e.altKey || e.metaKey) return;
  e.preventDefault();
  if (!e.repeat) press(e.code);
});
addEventListener('keyup',e => keys.delete(e.code));
for (const button of document.querySelectorAll('button')) button.onclick = () => press(button.dataset.code);
addEventListener('blur',() => { stop(); previous=0; if (ready) draw(); });

function animate(now) {
  let dt = previous ? Math.min(nav.movement.frameCapMs,now-previous) : 0;
  previous = now;
  const before = actor.frame;
  while (dt>0) {
    const slice = Math.min(10,dt);
    tick(slice); dt -= slice;
  }
  if (actor.frame.id!==before.id || actor.frame.face!==before.face || actor.frame.x!==before.x) draw();
  requestAnimationFrame(animate);
}

async function start() {
  if (!SwordMotion.paths.every(path => Number.isInteger(slots[path.split('/').pop().slice(0,-4)]))) {
    throw new Error('动作与服装帧不匹配');
  }
  const navImages = await unpack(bundle.masks);
  masks = {};
  for (const [key,img] of Object.entries(navImages)) {
    back.drawImage(img,0,0);
    const px = back.getImageData(0,0,nav.width,nav.height).data;
    const data = masks[key] = new Uint8Array(nav.width*nav.height);
    for (let i=0;i<data.length;++i) data[i] = px[i*4];
  }
  [layers,...pages] = await Promise.all([unpack(bundle.layers),...bundle.pages.map(unpack)]);
  if (!walkable(foot.x,foot.y)) throw new Error('起点无法通行');
  compose(); draw(); ready = true;
  requestAnimationFrame(animate);
}
start().catch(e => {
  updateText('name','街景加载失败'); updateText('details',e.message); console.error(e);
});
