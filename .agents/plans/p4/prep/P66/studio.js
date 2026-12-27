'use strict';
const el = id => document.getElementById(id);
const {slots,titles,spec} = town;
const scene = {}, drafts = {}, originals = {};
const W = 64, H = 32;
let current = 'roof', wearing = true, guard = false, loading = false;

function canvas(w,h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return c;
}
function bytes(text) { return Uint8Array.from(atob(text), c=>c.charCodeAt(0)); }
async function decode(base64) {
  const img = new Image();
  img.src = 'data:image/png;base64,'+base64;
  await img.decode();
  return img;
}
function checkPNG(data) {
  const view = new DataView(data.buffer,data.byteOffset,data.byteLength);
  if (data.length<45 || data.length>1048576 || view.getUint32(0)!==0x89504e47 ||
      view.getUint32(4)!==0x0d0a1a0a || view.getUint32(8)!==13 || view.getUint32(12)!==0x49484452 ||
      view.getUint32(16)!==W || view.getUint32(20)!==H || view.getUint16(24)!==0x0806 ||
      data[26] || data[27] || data[28]) {
    throw Error('需要 64 × 32、非交错 RGBA8 PNG，大小不超过 1 MiB。');
  }
  const meta = new Map(Object.entries({sRGB:1,gAMA:4,cHRM:32,pHYs:9,sBIT:4,bKGD:6,tIME:7}));
  let count=0, pixels=0;
  for (let pos=8; pos+12<=data.length && ++count<=256;) {
    const n=view.getUint32(pos), end=pos+12+n;
    if (end>data.length) break;
    const type=String.fromCharCode(...data.subarray(pos+4,pos+8));
    let crc=-1;
    for (let j=pos+4;j<end-4;j++) {
      crc ^= data[j];
      for (let k=0;k<8;k++) crc=(crc>>>1)^(crc&1 ? 0xedb88320 : 0);
    }
    if ((~crc>>>0)!==view.getUint32(end-4)) break;
    if (type==='IEND' && !n && end===data.length && pixels>=8) return;
    if (type==='IDAT') pixels+=n;
    else if (count>1 && (pixels || meta.get(type)!==n || !meta.delete(type))) break;
    pos=end;
  }
  throw Error('PNG 损坏或包含不支持的附加数据，请重新保存为静态图片。');
}

function pigment(data, i) { return (data[i]<<16)|(data[i+1]<<8)|data[i+2]; }
function hex(color) { return '#'+color.toString(16).padStart(6,'0'); }
function prepare(source, original=null) {
  const tile=canvas(W,H), ctx=tile.getContext('2d',{willReadFrequently:true});
  ctx.drawImage(source,0,0);
  const data=ctx.getImageData(0,0,W,H).data, counts=new Map();
  for(let i=0;i<data.length;i+=4) if (data[i+3]) {
    const key=pigment(data,i);
    counts.set(key,(counts.get(key)||0)+1);
  }
  if (!counts.size) throw Error('本图全透明，请至少绘制一个可见像素。');
  return {tile, data, original, colors:new Map(), included:true,
    palette:[...counts.keys()].sort((a,b)=>counts.get(b)-counts.get(a)).slice(0,24)};
}

// P35 one-pass dye mapping: always read the source, not the last recolour.
function paint(draft) {
  const copy = new Uint8ClampedArray(draft.data);
  for(let i=0;i<copy.length;i+=4) {
    if(!copy[i+3]) continue;
    const c = draft.colors.get(pigment(copy,i));
    if(c===undefined) continue;
    copy[i]=c>>16; copy[i+1]=c>>8&255; copy[i+2]=c&255;
  }
  draft.tile.getContext('2d').putImageData(new ImageData(copy,W,H),0,0);
}
function tileBytes(draft) {
  const data = draft.original && !draft.colors.size ? draft.original : bytes(draft.tile.toDataURL('image/png').split(',')[1]);
  checkPNG(data);
  return data;
}
function archive() {
  const id=el('packId').value, name=el('packName').value;
  if (loading) throw Error('请等待图片载入。');
  if (!/^[a-z0-9][a-z0-9_-]{0,47}$/.test(id) || /^(con|prn|aux|nul|com[0-9]|lpt[0-9])$/.test(id))
    throw Error('编号用小写字母或数字开头，可含下划线和短横线，避开系统保留名。');
  if (!name || name.length>32 || name.trim()!==name || /[<>\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u.test(name))
    throw Error('名称需 1–32 个字符，去掉首尾空格、控制符和尖括号。');
  const patches=slots.filter(s=>drafts[s.slot].included).map(({slot})=>({slot,file:slot+'.png'}));
  if(!patches.length) throw Error('请至少将一个位置加入布景包。');
  const manifest={schema:1,id,name,basis:spec.basis,patches};
  const prefix=`Mods/Towns/${id}/`;
  const files=[[prefix+'town.json',new TextEncoder().encode(JSON.stringify(manifest,null,2)+'\n')]];
  for (const {slot,file} of patches) files.push([prefix+file,tileBytes(drafts[slot])]);
  return zip(files);
}
function message(text) { el('message').textContent=text; }
function download(single) {
  try {
    const blob=single ? new Blob([tileBytes(drafts[current])],{type:'image/png'}) : archive();
    const link=document.createElement('a');
    link.download=single ? current+'.png' : el('packId').value+'.zip';
    link.href=URL.createObjectURL(blob);
    link.click(); setTimeout(()=>URL.revokeObjectURL(link.href),30000);
    message('已生成 '+link.download+(single?'。':'，解压后复制 Mods 文件夹，详见使用说明。'));
  } catch(error) {
    message(error.message); el('message').scrollIntoView({block:'center'});
  }
}

const stage=canvas(1536,864), overlay=canvas(1536,864);
function lamp() { return scene[el('festival').value]; }
function visible(slot) { return wearing && drafts[slot].included && (slot!=='festival' || !!lamp()); }

// Representative closing scenes: J26 town states, chapter A choices, landmarks, P63 lamps.
// The editor never exports these planes. They always cover the draft, even in close-up.
function layers() {
  const ctx=overlay.getContext('2d');
  ctx.clearRect(0,0,1536,864);
  const chapter=el('chapter').selectedIndex+1, route=el('route').selectedIndex;
  const draw=(key,x=0,y=0)=>ctx.drawImage(scene[key],x,y);
  if(route===1) draw('bridge_open');
  draw(route===2?'clock_ringing':'clock_stopped');
  draw('lamp_gate_on');
  if(el('hidden').checked) draw('lamps_all_on');
  draw('inn_open');
  if(el('hidden').checked) draw('lamplighter_rescued');
  const cell=(n,x,y)=>ctx.drawImage(scene.chapter,n%4*96,Math.floor(n/4)*96,96,96,x,y,96,96);
  cell(route,560,680);
  if (chapter>=2) cell(3,816,74);
  if (chapter>=3) cell(5,76,458);
  if (chapter>=4) cell(7,808,498);
  cell(chapter>=4?14:chapter>=3?13:12,798,554);
  if (chapter>=2) draw('shift_lit',659,95);
  if (chapter>=3) draw('ferry_lit',88,510);
  if (chapter>=4) draw('well_lit',488,468);
  if (chapter>=2) draw('copper',659,95);
  if (chapter>=4) draw('gate',656,680);
  if (lamp()) ctx.drawImage(lamp(),0,0);
  if (chapter>=4) ctx.drawImage(scene.marks,144,0,24,24,902,566,24,24);
}
function composite(enabled) {
  const ctx=stage.getContext('2d');
  ctx.drawImage(scene.base,0,0);
  if (enabled) for(const {slot,x,y} of slots) if (visible(slot)) ctx.drawImage(drafts[slot].tile,x,y);
  ctx.drawImage(overlay,0,0);
}
function frame(target,source,x,y,w=96,h=48) {
  const ctx=target.getContext('2d');
  ctx.clearRect(0,0,target.width,target.height);
  ctx.imageSmoothingEnabled=false;
  ctx.drawImage(source,x,y,w,h,0,0,target.width,target.height);
}
function showMap() {
  const ctx=el('map').getContext('2d');
  ctx.drawImage(stage,0,0);
  ctx.lineWidth=4;
  if(guard) {
    ctx.fillStyle='#112637ac';ctx.fillRect(0,0,1536,864);
    ctx.font='bold 22px "Microsoft YaHei",sans-serif';ctx.textAlign='center';
    for(const [name,x,y] of town.sites) {
      ctx.beginPath();ctx.arc(x,y,40,0,2*Math.PI);
      ctx.strokeStyle='#ffa38a';ctx.stroke();ctx.fillStyle='#4f2924bd';ctx.fill();
      ctx.fillStyle='#fff0d9';ctx.fillText(name,x,y+8);
    }
  }
  for (const {slot,x,y} of slots) {
    if (guard) ctx.drawImage(stage,x,y,W,H,x,y,W,H);
    if(slot!==current && !guard) continue;
    ctx.strokeStyle='#112222';ctx.strokeRect(x-5,y-5,W+10,H+10);
    ctx.strokeStyle=slot===current?'#ffde76':'#75ffdf';ctx.strokeRect(x-3,y-3,W+6,H+6);
  }
  el('layer').textContent=guard?'暗色保护 · 红圈定位交互点 · 亮框可装饰':'金框定位当前装饰，点击小图切换';
}

function render() {
  const {x,y}=slots.find(s=>s.slot===current);
  composite(false); frame(el('before'),stage,x-16,y-8);
  composite(true); frame(el('after'),stage,x-16,y-8);
  showMap();
  el('title').textContent=titles[current];
  el('focus').textContent=`${titles[current]}　${x}, ${y}`;
  el('caption').textContent=visible(current)?'试挂':!wearing?'已还原':!drafts[current].included?'已移除':'灯会未开启';
  el('state').textContent=lamp()?'灯会挂饰在原花灯之下。章饰取各章 A 路示意，开关不改变游戏进度。':
    '平日不显示灯会挂饰。选择铜叶或纸鸢查看；原花灯缺图时保持平日。';
  el('include').checked=drafts[current].included;
  el('count').textContent=`已选 ${slots.filter(s=>drafts[s.slot].included).length} / 4 幅`;
  el('guard').setAttribute('aria-pressed',guard);
  el('toggle').setAttribute('aria-pressed',!wearing);
  el('toggle').textContent=wearing?'只看原景':'再看布景';
  slots.forEach(({slot},i)=>{
    const button=el('views').children[i];
    frame(button.firstChild,drafts[slot].tile,0,0,W,H);
    button.lastChild.textContent=titles[slot]+(drafts[slot].included?'':' · 未选');
    button.setAttribute('aria-pressed',slot===current);
  });
}

function choose(slot) {
  current=slot;
  const draft=drafts[slot];
  el('colors').replaceChildren(...draft.palette.map(from=>{
    const field=document.createElement('input');
    field.type='color'; field.value=hex(draft.colors.get(from)??from);
    field.title='原色 '+hex(from); field.setAttribute('aria-label',field.title);
    field.oninput=()=>{
      const to=parseInt(field.value.slice(1),16);
      if (from===to) draft.colors.delete(from); else draft.colors.set(from,to);
      paint(draft); wearing=true; render();
    };
    return field;
  }));
  render();
}
async function importTile(file) {
  if (!file || loading) return;
  const slot=current;
  loading=true;
  for (const id of ['open','reset','single','save','export']) el(id).disabled=true;
  try {
    if(file.size>1048576) throw Error('文件大于 1 MiB。');
    const data=new Uint8Array(await file.arrayBuffer());checkPNG(data);
    const bitmap=await createImageBitmap(file,{colorSpaceConversion:'none'});
    let next;
    try {next=prepare(bitmap);} finally {bitmap.close();}
    drafts[slot]=next;
    wearing=true; choose(slot);
    message(titles[slot]+'已导入。可点色块改常用色，最多显示 24 色。');
  } catch (error) {
    message('导入失败，保留原图。'+error.message);
  } finally {
    loading=false;
    for (const id of ['open','reset','single','save','export']) el(id).disabled=false;
    el('file').value='';
  }
}
async function init() {
  await Promise.all(Object.entries(town.scene).map(async ([key,data])=>{
    scene[key]=await decode(data);
  }));
  await Promise.all(slots.map(async ({slot})=>{
    const data=town.tiles[slot];
    const raw=bytes(data);checkPNG(raw);
    originals[slot]=await decode(data);
    drafts[slot]=prepare(originals[slot],raw);
  }));
  frame(el('seal'),drafts.roof.tile,15,0,32,32);
  el('views').replaceChildren(...slots.map(({slot})=>{
    const button=document.createElement('button');
    button.append(canvas(W,H),document.createElement('span'));
    button.onclick=()=>choose(slot);
    return button;
  }));
  el('map').onclick=e=>{
    const rect=el('map').getBoundingClientRect();
    const mx=(e.clientX-rect.left)*1536/rect.width, my=(e.clientY-rect.top)*864/rect.height;
    const match=slots.find(({x,y})=>mx>=x-8 && mx<x+W+8 && my>=y-8 && my<y+H+8);
    if(match) choose(match.slot);
  };
  for(const option of el('festival').options) if(option.value && !scene[option.value]) option.disabled=true;
  for(const id of ['chapter','route','festival','hidden']) el(id).onchange=()=>{layers();render();};
  el('toggle').onclick=()=>{wearing=!wearing;render();};
  el('guard').onclick=()=>{guard=!guard;render();};
  el('include').onchange=()=>{drafts[current].included=el('include').checked;render();};
  el('help').onclick=()=>el('guide').open=!el('guide').open;
  el('reset').onclick=()=>{
    const restored=prepare(originals[current],bytes(town.tiles[current]));
    restored.included=drafts[current].included;
    drafts[current]=restored;wearing=true;choose(current);message('已还原'+titles[current]+'示例。');
  };
  el('packId').value=spec.id;el('packName').value=spec.name;
  el('open').onclick=()=>el('file').click();
  el('file').onchange=()=>importTile(el('file').files[0]);
  el('single').onclick=()=>download(true);
  layers();choose(current);
  for (const id of ['save','export']) {el(id).onclick=()=>download(false);el(id).disabled=false;}
}
init().catch(error=>message('载入失败，请保持页面及资源同目录：'+error.message));
