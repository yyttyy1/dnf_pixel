'use strict';
const byId = id => document.getElementById(id);
const drafts = outfits.map(pack => structuredClone(pack.spec));
let actor = 0, pose = 0, wearing = true;

function canvas(w,h) {
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return c;
}

async function image(data) {
  const im = new Image();
  im.src = 'data:image/png;base64,' + data;
  await im.decode();
  return im;
}

async function prepare(pack) {
  pack.patterns = {};
  await Promise.all(Object.entries(pack.files).map(async ([path,data]) => {
    pack.patterns[path] = await image(data);
  }));
  await Promise.all(Object.values(pack.cells).map(async cell => {
    cell.base = await image(cell.png);
    if (cell.patch) cell.thread = pack.patterns[cell.patch];
  }));
}

// The angled trouser panels use the same dye ramp as the standing and battle art.
// Remap original pigment once, so swapping two colours never cascades.
function pattern(file) {
  const pack=outfits[actor];
  const src=pack.patterns[file];
  if (!file.startsWith('angled-')) return src;
  const ramp=new Map();
  pack.spec.colors.forEach((item,i) => {
    const target=drafts[actor].colors[i].to;
    if (target!==item.to) ramp.set(parseInt(item.to,16),parseInt(target,16));
  });
  if (!ramp.size) return src;
  const c=canvas(src.width,src.height), ctx=c.getContext('2d');
  ctx.drawImage(src,0,0);
  const im=ctx.getImageData(0,0,c.width,c.height), pixels=im.data;
  for(let i=0;i<pixels.length;i+=4) {
    if(!pixels[i+3]) continue;
    const replacement=ramp.get((pixels[i]<<16)|(pixels[i+1]<<8)|pixels[i+2]);
    if(replacement===undefined) continue;
    pixels[i]=replacement>>16; pixels[i+1]=replacement>>8&255; pixels[i+2]=replacement&255;
  }
  ctx.putImageData(im,0,0);
  return c;
}

function paint(cell) {
  if (!cell.paint && !cell.thread) return cell.base;
  if (cell.dyed) return cell.dyed;
  const {width,height} = cell.base;
  const result = canvas(width,height), ctx = result.getContext('2d');
  ctx.drawImage(cell.base,0,0);
  const data = ctx.getImageData(0,0,width,height);
  for (const [id,indices] of Object.entries(cell.paint || {})) {
    const color = parseInt(drafts[actor].colors[id].to,16);
    for (const pos of indices) {
      const at = pos*4;
      data.data[at] = color>>16;
      data.data[at+1] = color>>8 & 255;
      data.data[at+2] = color & 255;
    }
  }
  ctx.putImageData(data,0,0);
  // Bundled patches are binary alpha, prechecked against the six-tone mask.
  if (cell.thread) ctx.drawImage(pattern(cell.patch),0,0);
  return cell.dyed = result;
}

function render(target,index,on,small = false) {
  const pack = outfits[actor];
  const ctx = target.getContext('2d');
  ctx.clearRect(0,0,target.width,target.height);
  ctx.imageSmoothingEnabled = false;
  const battle = actor===0 && index>=5;
  const scale = small ? 1 : actor===1 ? 4 : battle ? 2 : 3;
  const x = Math.floor(target.width/2) - (battle ? 30*scale : 0), y = small ? 132 : 392;
  if (!small) {
    ctx.fillStyle = '#17101e63';
    ctx.beginPath(); ctx.ellipse(x,y-2,26*scale,3*scale,0,0,Math.PI*2); ctx.fill();
  }
  for (const id of pack.clips[index].layers[byId('tone').selectedIndex]) {
    const cell = pack.cells[id];
    const bitmap = on ? paint(cell) : cell.base;
    ctx.drawImage(bitmap,x+cell.x*scale,y+cell.y*scale,bitmap.width*scale,bitmap.height*scale);
  }
}

function redraw(dirty = false) {
  const pack = outfits[actor];
  if (dirty) for (const cell of Object.values(pack.cells)) cell.dyed = null;
  render(byId('before'),pose,false);
  render(byId('after'),pose,wearing);
  byId('pose').textContent = pack.clips[pose].title;
  byId('outfit').textContent = wearing ? drafts[actor].name : '原装';
  byId('caption').textContent = wearing ? '试穿中' : '已还原';
  byId('toggle').textContent = wearing ? '关闭衣装' : '再试穿';
  byId('toggle').setAttribute('aria-pressed',wearing);
  [...byId('views').children].forEach((button,i) => {
    render(button.firstChild,i,wearing,true);
    button.setAttribute('aria-pressed',i===pose);
  });
}

function choose(index) {
  actor = index; wearing = true;
  const pack = outfits[index], draft = drafts[index];
  byId('sword').setAttribute('aria-pressed',!actor);
  byId('mage').setAttribute('aria-pressed',!!actor);
  byId('packId').value = draft.id;
  byId('packName').value = draft.name;
  byId('message').textContent = '';
  byId('views').replaceChildren(...pack.clips.map((clip,i) => {
    const b = document.createElement('button');
    const pic = canvas(152,137);
    pic.style.width = '112px';
    b.append(pic,clip.title);
    b.onclick = () => { pose = i; redraw(); };
    return b;
  }));
  const groups = new Map();
  pack.spec.colors.forEach((item,i) => {
    if (!groups.has(item.to)) groups.set(item.to,[]);
    groups.get(item.to).push(i);
  });
  const visible = [...groups.values()].filter(group => Object.values(pack.cells).some(cell=>group.some(i=>cell.paint?.[i])));
  byId('colors').replaceChildren(...visible.map(group => {
    const item=draft.colors[group[0]];
    const label = document.createElement('label');
    const input = document.createElement('input');
    const output = document.createElement('output');
    input.type = 'color'; input.value = '#' + item.to;
    input.setAttribute('aria-label','替换原色 ' + item.from);
    output.textContent = item.to;
    input.oninput = () => {
      for(const id of group) draft.colors[id].to = input.value.slice(1).toUpperCase();
      output.textContent = item.to;
      wearing = true; redraw(true);
    };
    label.title = '原色 #' + group.map(i=>draft.colors[i].from).join(' / #');
    label.append(input,output);
    return label;
  }));
  byId('tip').textContent = actor ? '试试把倒数第二格换成蓝色，看看裙摆的变化。' :
    '试试第 4 格改裤装主色。站姿、出招和手绘斜侧联动，背面的金枫纹保留。';
  redraw(true);
}

// ZIP STORE: no dependencies, fixed date, only skin.json and declared PNGs.
function zip(files) {
  const encoder = new TextEncoder(), records = [], directory = [];
  let offset = 0, size = 0;
  const u16 = n => [n&255,n>>8&255];
  const u32 = n => [...u16(n),...u16(n>>>16)];
  for (const [path,data] of files) {
    const name = encoder.encode(path);
    let crc = -1;
    for (const byte of data) {
      crc ^= byte;
      for (let j=0;j<8;j++) crc = (crc>>>1) ^ (crc&1 ? 0xedb88320 : 0);
    }
    const common = [...u16(20),...u16(0x800),...u16(0),...u16(0),...u16(0x5d9a),
      ...u32(~crc),...u32(data.length),...u32(data.length),...u16(name.length),0,0];
    const local = Uint8Array.from([...u32(0x04034b50),...common,...name]);
    const entry = Uint8Array.from([...u32(0x02014b50),...u16(20),...common,...Array(10).fill(0),...u32(offset),...name]);
    records.push(local,data); directory.push(entry);
    offset += local.length + data.length; size += entry.length;
  }
  const end = Uint8Array.from([...u32(0x06054b50),0,0,0,0,...u16(files.length),...u16(files.length),...u32(size),...u32(offset),0,0]);
  return new Blob([...records,...directory,end],{type:'application/zip'});
}

function archive() {
  const draft = drafts[actor];
  if (!/^[a-z0-9][a-z0-9_-]{0,47}$/.test(draft.id) || /^(con|prn|aux|nul|com[0-9]|lpt[0-9])$/.test(draft.id))
    throw new Error('用小写字母或数字开头，编号可含下划线和短横线，请避开系统保留名。');
  if (!draft.name || draft.name.length>32 || draft.name.trim()!==draft.name || /[<>\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/u.test(draft.name))
    throw new Error('名称需 1–32 个字符，去掉首尾空格、控制符和尖括号。');
  const prefix = `Mods/Skins/${draft.id}/`;
  const files = [[prefix+'skin.json',new TextEncoder().encode(JSON.stringify(draft,null,2)+'\n')]];
  for (const [name,data] of Object.entries(outfits[actor].files)) {
    const layer=pattern(name);
    const png=layer instanceof HTMLCanvasElement ? layer.toDataURL('image/png').split(',')[1] : data;
    files.push([prefix+name,Uint8Array.from(atob(png),c=>c.charCodeAt(0))]);
  }
  return zip(files);
}

function download() {
  try {
    const blob = archive(), link = document.createElement('a');
    link.download = drafts[actor].id + '.zip'; link.href = URL.createObjectURL(blob);
    link.click(); setTimeout(()=>URL.revokeObjectURL(link.href),30000);
    byId('message').textContent = `已生成 ${link.download}。解压后复制 Mods 文件夹，详见使用说明。`;
  } catch (error) {
    byId('message').textContent = error.message;
    byId('message').scrollIntoView({block:'center'});
  }
}

byId('help').onclick = () => byId('guide').open = !byId('guide').open;
Promise.all(outfits.map(prepare)).then(() => {
  choose(0);
  byId('sword').onclick = () => choose(0);
  byId('mage').onclick = () => choose(1);
  byId('toggle').onclick = () => { wearing = !wearing; redraw(); };
  byId('tone').onchange = () => redraw();
  byId('packId').oninput = event => drafts[actor].id = event.target.value;
  byId('packName').oninput = event => { drafts[actor].name = event.target.value; redraw(); };
  byId('reset').onclick = () => { drafts[actor].colors = structuredClone(outfits[actor].spec.colors); choose(actor); };
  for (const id of ['save','export']) {
    byId(id).disabled = false;
    byId(id).onclick = download;
  }
}).catch(error => { byId('message').textContent = '载入失败，请保留预览页旁的资源并重新打开：'+error.message; });
