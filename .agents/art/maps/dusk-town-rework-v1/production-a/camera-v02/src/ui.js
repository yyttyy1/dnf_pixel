const $ = selector => document.querySelector(selector);
const lens = new TownLens(town);
const canvas = $('canvas'), ctx = canvas.getContext('2d', {alpha:false});
const play = $('#play'), track = $('#track'), pin = $('#pin');
const keys = new Set();
let playing = false, rate = 1, drag = null, request = 0, previous = 0;
ctx.imageSmoothingEnabled = false;
track.max = lens.length;
$('#scale').textContent = `全镇 ${town.width} × ${town.height}　/　视窗 ${VIEW_W} × ${VIEW_H}`;
const marker = __MARKER__;

const buttons = town.sites.map((site, index) => {
  const button = document.createElement('button');
  const order = document.createElement('b');
  order.textContent = String(index + 1).padStart(2,'0');
  button.append(order, site.label);
  button.onclick = () => {
    lens.seek(lens.stops.find(p => p.site === site).arrival);
    pause();
    draw();
  };
  $('nav').append(button);
  return button;
});

function draw() {
  if (!world.naturalWidth) return;
  const {x, y, left, top, px, py} = lens.frame();
  ctx.drawImage(world, left, top, VIEW_W, VIEW_H, 0, 0, VIEW_W, VIEW_H);
  if (pin.checked) {
    for (const [dx, dy, width, height, color] of marker) {
      ctx.fillStyle = color;
      ctx.fillRect(px + dx, py + dy, width, height);
    }
  }
  const next = lens.stops.find(p => p.site && p.arrival > lens.time);
  $('#location').textContent = lens.site?.label || (lens.offRoute ? (playing ? '回到路线' : '自由查看') : `前往 ${next.site.label}`);
  $('#coords').textContent = `脚点 ${x}, ${y}　·　镜头左上 ${left}, ${top}`;
  const text = `${Math.round(lens.travel)} / ${Math.round(lens.length)} px`;
  $('#distance').textContent = lens.offRoute ? `距环线 ${Math.round(distance(lens, lens.join))} px` : text;
  track.value = lens.travel;
  track.setAttribute('aria-valuetext', text);
  buttons.forEach((b, i) => b.setAttribute('aria-current', String(lens.site === town.sites[i])));
}

function pause() {
  playing = false;
  play.classList.remove('playing');
  play.textContent = lens.time === lens.duration ? '重游一圈' : lens.time > 0 ? '继续游览' : '自动游览';
}
function toggle() {
  if (playing) return pause();
  if (lens.time === lens.duration && !lens.offRoute) lens.seek(0);
  playing = true;
  play.classList.add('playing');
  play.textContent = '暂停游览';
  schedule();
}
function schedule() {
  if (!request) {
    previous = performance.now();
    request = requestAnimationFrame(tick);
  }
}
function tick(now) {
  const dt = Math.max(0, Math.min((now - previous) / 1000, .08));
  previous = now;
  const dx = keys.has('ArrowRight') - keys.has('ArrowLeft');
  const dy = keys.has('ArrowDown') - keys.has('ArrowUp');
  if (dx || dy) {
    const step = dt * 204 / Math.hypot(dx, dy);
    lens.move(lens.x + dx * step, lens.y + dy * step);
  } else if (playing) {
    lens.advance(dt * rate);
    if (lens.time === lens.duration) pause();
  }
  draw();
  request = playing || keys.size ? requestAnimationFrame(tick) : 0;
}

play.onclick = toggle;
pin.onchange = draw;
track.oninput = () => {lens.seekDistance(Number(track.value)); pause(); draw();};
$('#speed').onclick = () => {
  rate = rate === 1 ? 2 : rate === 2 ? 0.5 : 1;
  $('#speed').textContent = `${rate}×`;
};
function layout() {
  const zoom = $('main').classList.contains('zoom');
  const available = document.body.clientWidth - 28;
  $('main').classList.toggle('stack', available < (zoom ? 1280 : 640) + 252);
  $('#zoom').hidden = available <= 640;
  $('#zoom').textContent = zoom ? '原寸 1×' : available < 1280 ? '放大' : '放大 2×';
}
$('#zoom').onclick = () => {$('main').classList.toggle('zoom'); layout();};
window.onresize = layout;
window.onkeydown = event => {
  if (event.ctrlKey || event.altKey || event.metaKey) return;
  if (event.code.startsWith('Arrow')) {
    event.preventDefault();
    if (!keys.has(event.code)) {
      pause();
      keys.add(event.code);
      // A short key tap must still move, even if released before the next paint.
      const step = 3;
      lens.move(lens.x + step * (keys.has('ArrowRight') - keys.has('ArrowLeft')),
                lens.y + step * (keys.has('ArrowDown') - keys.has('ArrowUp')));
      schedule();
    }
  } else if (event.code === 'Space' || event.code === 'Escape') {
    event.preventDefault();
    if (!event.repeat) event.code === 'Space' ? toggle() : pause();
  }
};
window.onkeyup = e => keys.delete(e.code);
window.onblur = () => {keys.clear(); drag = null; pause();};
canvas.onpointerdown = e => {
  if (e.button || drag) return;
  pause();
  canvas.setPointerCapture(e.pointerId);
  drag = {id:e.pointerId, x:e.clientX, y:e.clientY, startX:lens.x, startY:lens.y};
};
canvas.onpointermove = e => {
  if (drag?.id !== e.pointerId) return;
  const factor = VIEW_W / canvas.clientWidth;
  lens.move(drag.startX + (drag.x - e.clientX)*factor, drag.startY + (drag.y - e.clientY)*factor);
  draw();
};
canvas.onlostpointercapture = () => {drag = null;};
world.onload = () => {layout(); draw();};
world.onerror = () => {$('#location').textContent = '地图未能解码，请重新生成浏览页。';};
