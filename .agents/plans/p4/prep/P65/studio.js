'use strict';
const el = id => document.getElementById(id);
const W = 64, COUNT = 24, WIDTH = W * COUNT;
const bytes = b64 => Uint8Array.from(atob(b64), c => c.charCodeAt(0));
const names = Array.from({length:COUNT}, (_, i) => `f${String(i).padStart(2,'0')}.png`);
let selected, frame = 0, playing = false, fitted = true;

function message(text, error=false) {
  el('message').textContent = text;
  el('message').classList.toggle('error',error);
  if (error) el('message').scrollIntoView({block:'nearest'});
}

function inspect(png,width) {
  const header = [137,80,78,71,13,10,26,10,0,0,0,13,73,72,68,82,0,0,width>>8,width&255,0,0,0,W,8,6,0,0,0];
  if (header.some((byte,i) => png[i]!==byte)) throw Error(`请使用 ${width} × ${W} 的非交错 RGBA8 PNG。`);
}

function validateAlpha(base,pixels) {
  if (pixels.length!==WIDTH*W*4) throw Error('待机图集不完整。');
  for (let i=3; i<pixels.length; i+=4) {
    if (pixels[i]===base[i]) continue;
    const x = (i>>2)%WIDTH, y = Math.floor((i>>2)/WIDTH);
    throw Error(`第 ${1+Math.floor(x/W)} 帧（${names[Math.floor(x/W)]}）的 (${x%W}, ${y}) 透明度变了，请对照原图修正。`);
  }
}

async function decode(png) {
  inspect(png, WIDTH);
  const decoded = await image(btoaFrom(png));
  if (decoded.width!==WIDTH || decoded.height!==W) throw Error('图集尺寸不符。');
  const sheet = canvas(WIDTH, W);
  sheet.getContext('2d').drawImage(decoded,0,0);
  return sheet;
}

function btoaFrom(png) {
  let s = '';
  for (const b of png) s+=String.fromCharCode(b);
  return btoa(s);
}

function pixels(sheet) {
  return sheet.getContext('2d').getImageData(0,0,WIDTH,W).data;
}

async function prepare(record) {
  const raw = bytes(record.png);
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256',raw));
  const basis = Array.from(digest, b=>b.toString(16).padStart(2,'0')).join('');
  if (basis!==record.basis) throw Error(`${record.person} 的原图版本不符。`);
  const original = await decode(raw);
  const item = {record,original,base:pixels(original),art:canvas(WIDTH,W),id:record.id,name:record.name,
    groups:structuredClone(record.groups),custom:null};
  paint(item);
  return item;
}

function paint(item) {
  const map = new Map();
  for (const group of item.groups) group.source.forEach((c,i)=>map.set(parseInt(c,16),parseInt(group.target[i],16)));
  const data = new Uint8ClampedArray(item.base);
  function dye(i,rgb) {
    data[i]=rgb>>>16; data[i+1]=rgb>>>8 & 255; data[i+2]=rgb & 255;
  }
  for (let i=0;i<data.length;i+=4) {
    if (!data[i+3]) continue;
    const rgb = map.get(data[i]<<16 | data[i+1]<<8 | data[i+2]);
    if (rgb!==undefined) dye(i,rgb);
  }
  for (const [pos,ink] of item.record.stitches) dye(pos*4,parseInt(ink,16));
  validateAlpha(item.base,data);
  item.art.getContext('2d').putImageData(new ImageData(data,WIDTH,W),0,0);
}

function active(item) { return item.custom || item.art; }

function render(target,sheet,index) {
  const ctx = target.getContext('2d');
  ctx.clearRect(0,0,W,W);
  ctx.drawImage(sheet,index*W,0,W,W,0,0,W,W);
}

function display(index) {
  frame = (index+COUNT)%COUNT;
  el('frame').value = frame;
  el('counter').textContent = String(frame+1).padStart(2,'0')+' / 24';
  render(el('before'),selected.original,frame);
  render(el('after'),fitted ? active(selected) : selected.original,frame);
}

function fit(value) {
  fitted = value;
  el('state').textContent = fitted ? '试穿' : '已还原';
  el('outfit').textContent = fitted ? selected.name || '未命名' : selected.record.person;
  el('toggle').textContent = fitted ? '关闭试穿' : '再试穿';
  el('toggle').setAttribute('aria-pressed',fitted);
  display(frame);
}

function choose(item) {
  selected = item;
  const {person,skin,row} = item.record;
  el('person').textContent = person;
  el('packId').value = item.id;
  el('packName').value = item.name;
  for (const [i,button] of Array.from(el('people').children).entries()) button.setAttribute('aria-pressed',i===row);
  el('paletteTitle').textContent = item.custom ? '手绘图集' : '衣料染色';
  el('tip').textContent = item.custom ? '导出的内容以手绘图集为准' : '点色块换色，24 帧同步更新';
  el('reset').textContent = item.custom ? '返回染色' : '重置配色';
  el('colors').replaceChildren();
  if (!item.custom) for (const group of item.groups) {
    const ramp = document.createElement('div');
    ramp.className = 'ramp';
    const title = document.createElement('span');
    title.textContent = group.label;
    ramp.append(title);
    group.target.forEach((color,i)=>{
      const label = document.createElement('label');
      const input = document.createElement('input');
      const output = document.createElement('output');
      input.type = 'color'; input.value = '#'+color;
      input.setAttribute('aria-label',`${group.label} 第 ${i+1} 色`);
      output.textContent = color;
      input.oninput = () => {
        output.textContent = group.target[i] = input.value.slice(1).toUpperCase();
        paint(item); fit(true);
        message(`${person} · 已同步 24 帧。`);
      };
      label.title = `原色 #${group.source[i]}`;
      label.append(input,output); ramp.append(label);
    });
    el('colors').append(ramp);
  }
  fit(true);
  message(`${person}　/　${skin}　·　待机 24 帧，每帧 120 毫秒。`);
}

async function importSheet(item,file) {
  if (file.size>1024*1024) throw Error('请选择 1 MiB 以内的透明 PNG 横图。');
  const art = await decode(new Uint8Array(await file.arrayBuffer()));
  validateAlpha(item.base,pixels(art));
  if (item!==selected) throw Error('已切换居民，请重新选择图集。');
  item.custom = art;
  choose(item);
  message('已导入全部 24 帧。点「返回染色」可撤下手绘图，找回刚才的配色。');
}

function archive(item) {
  const {id,name,record:{resident,skin,basis}} = item;
  if (!/^[a-z0-9][a-z0-9_-]{0,47}$/.test(id) || /^(con|prn|aux|nul|com[0-9]|lpt[0-9])$/.test(id))
    throw Error('编号请用小写字母或数字开头，可含短横线、下划线，限 48 个字符，请避开系统保留名。');
  if (!name || name.length>32 || name.trim()!==name || /[<>\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u.test(name))
    throw Error('名称需 1–32 个字符，去掉首尾空格、控制符和尖括号。');
  const spec = {schema:1,id,name,resident,skin,action:'idle',basis,frames:names};
  const prefix = `Mods/Residents/${id}/`;
  const sheet = active(item);
  validateAlpha(item.base,pixels(sheet));
  const files = [[prefix+'resident.json',new TextEncoder().encode(JSON.stringify(spec,null,2)+'\n')]];
  const cell = canvas(W,W);
  names.forEach((file,i)=>{
    render(cell,sheet,i);
    const png = bytes(cell.toDataURL('image/png').split(',')[1]);
    inspect(png,W);
    if (png.length>65536) throw Error(`${file} 超过 64 KiB。`);
    files.push([prefix+file,png]);
  });
  return zip(files);
}

function download(filename,blob) {
  const link = document.createElement('a');
  link.download = filename;
  link.href = URL.createObjectURL(blob);
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),30000);
  message(`已生成 ${filename}。`);
}

function play(on) {
  playing = on;
  el('play').textContent = on ? '暂停' : '播放';
}

el('help').onclick = () => {
  el('guide').hidden = !el('guide').hidden;
  el('help').setAttribute('aria-expanded',!el('guide').hidden);
};

Promise.all(residents.map(prepare)).then(items=>{
  for (const item of items) {
    const button = document.createElement('button');
    const icon = canvas(W,W);
    render(icon,item.original,0);
    button.append(icon,item.record.person);
    button.onclick = ()=>choose(item);
    el('people').append(button);
  }
  choose(items[0]);
  play(!matchMedia('(prefers-reduced-motion: reduce)').matches);
  setInterval(()=>{ if (playing) display(frame+1); },120);
  el('prev').onclick = ()=>{ play(false); display(frame-1); };
  el('next').onclick = ()=>{ play(false); display(frame+1); };
  el('play').onclick = ()=>play(!playing);
  el('frame').oninput = e=>{ play(false); display(Number(e.target.value)); };
  el('toggle').onclick = ()=>fit(!fitted);
  el('reset').onclick = ()=>{
    if (selected.custom) selected.custom = null;
    else {
      selected.groups = structuredClone(selected.record.groups);
      paint(selected);
    }
    choose(selected);
  };
  el('packId').oninput = e=>{ selected.id = e.target.value; message(''); };
  el('packName').oninput = e=>{ selected.name = e.target.value; fit(fitted); message(''); };
  el('load').onclick = ()=>el('upload').click();
  el('upload').onchange = async e=>{
    const [file] = e.target.files;
    e.target.value = '';
    if (file) try { await importSheet(selected,file); } catch (err) { message(err.message,true); }
  };
  el('template').onclick = ()=>download(`${selected.record.skin}-idle.png`,new Blob([bytes(selected.record.png)],{type:'image/png'}));
  el('sheet').onclick = ()=>{
    const filename = `${selected.record.skin}-art.png`;
    active(selected).toBlob(blob=>download(filename,blob),'image/png');
  };
  for (const button of [el('save'),el('export')]) {
    button.disabled = false;
    button.onclick = ()=>{
      try { download(selected.id+'.zip',archive(selected)); }
      catch (err) { message(err.message,true); }
    };
  }
}).catch(err=>message('无法载入，请核对本地资源：'+err.message,true));
