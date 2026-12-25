(() => {
'use strict';
const $ = id => document.getElementById(id);
const stage = $('stage'), surface = $('surface'), shade = $('shade');
const scenario = new URLSearchParams(location.search);
let beforeFailure = Number(scenario.get('after')) || 0;
const icons = ['speaker','screen','keyboard'];
const pages = ['声音','显示','按键'];
const tracks = [['master','总音量','muted'],['music','背景音乐','musicMuted'],['sfx','游戏音效','sfxMuted']];
const sizes = [[960,540],[1280,720],[1600,900],[1920,1080]];
const defaults = { audio:{master:80,music:60,sfx:80,muted:false,musicMuted:false,sfxMuted:false},
                   display:{mode:'windowed',width:1280,height:720} };
// Listed entries in the M4 InputActionCatalog; browser key codes never enter the game.
const actions = {
  MoveUp:['向上移动','ArrowUp'], MoveDown:['向下移动','ArrowDown'],
  MoveLeft:['向左移动','ArrowLeft'], MoveRight:['向右移动','ArrowRight'],
  Interact:['拾取 / 交互','KeyZ'], Pause:['暂停','Escape'],
  BasicAttack:['普通攻击','KeyX'], Jump:['跳跃','KeyC'], Chase:['追斩','KeyA'],
  Break:['破势','KeyS'], Guard:['回风守','KeyD'], Retry:['重练当前房','KeyR'],
  SkillSlotF:['章节技能槽 F','KeyF'], SkillSlotG:['章节技能槽 G','KeyG'], SkillSlotH:['章节技能槽 H','KeyH'],
  Mute:['音效开关','KeyM'], QuickSave:['快速保存','F5']
};
const factoryKeys = Object.fromEntries(Object.entries(actions).map(([id, [,key]]) => [id,key]));
const navIds = ['MoveUp','MoveDown','MoveLeft','MoveRight','Interact','Pause'];
const emergency = () => navIds.some(id => !keys[id]);
const nav = () => emergency() ? {...factoryKeys,Interact:'Enter',Mute:null} : keys;
const labels = {ArrowUp:'↑',ArrowDown:'↓',ArrowLeft:'←',ArrowRight:'→',Escape:'Esc',Space:'空格',
  Backspace:'退格',Delete:'Del',Insert:'Ins',PageUp:'PgUp',PageDown:'PgDn',ShiftLeft:'左Shift',ShiftRight:'右Shift',
  ControlLeft:'左Ctrl',ControlRight:'右Ctrl',AltLeft:'左Alt',AltRight:'右Alt',Minus:'-',Equal:'=',Comma:',',
  Period:'.',Slash:'/',Backquote:'`',BracketLeft:'[',BracketRight:']',Backslash:'\\',Semicolon:';',Quote:"'"};
const keyName = code => code ? labels[code] || code.replace(/^(Key|Digit)/,'') : '未绑定';
const label = id => keyName(nav()[id]);
const icon = id => `<svg aria-hidden="true"><use href="#${id}"/></svg>`;
const btn = (id,text,style='',attrs='') => `<button type="button" id="${id}" class="${style}" ${attrs}>${text}</button>`;
const title = text => `<div class="top"><h1>${icon('bell')}${text}</h1></div>`;
const mode = d => d.mode === 'windowed' ? '窗口' : '无边框全屏';
const size = d => `${d.width} × ${d.height}`;
const same = (d,e) => d.mode === e.mode && d.width === e.width && d.height === e.height;
const copy = structuredClone;
const wrap = (n,count) => (n+count)%count;
const memory = {preferences:copy(defaults),input:{...factoryKeys}};
let keys = {...memory.input}, screenNow = copy(defaults.display), origin = scenario.has('pause')?'pause':'town';
let draft, screenAtOpen, approved, page, dialog, timer, pointer, error, notice, keyError = false;
let soundContext, voice, bus, focused = true;
const held = new Set();
const levels = () => {
  const a = (draft || memory.preferences).audio;
  return ['music','sfx'].map(id => a.muted || a[id+'Muted'] ? 0 : a.master*a[id]/10000);
};
function stopSample() {
  if (voice) voice.stop();
  voice = null;
}
function applyMix() {
  const gain = focused ? levels()[1] : 0;
  if (bus) bus.gain.value = gain;
  if (!gain) stopSample();
}
// One short filtered noise burst, only on explicit request. No music or external files.
async function sample() {
  if (!levels()[1]) return message('音效当前无声，请检查静音开关和音量。');
  try {
    if (scenario.has('silent')) throw Error();
    if (!soundContext) {
      soundContext = new AudioContext();
      bus = soundContext.createGain();
      bus.connect(soundContext.destination);
    }
    const context = soundContext, session = draft;
    if (context.state !== 'running') await context.resume();
    if (!focused || draft !== session || page !== 0 || !levels()[1]) return;
    stopSample();
    applyMix();
    const buffer = context.createBuffer(1,Math.ceil(.24*context.sampleRate),context.sampleRate);
    const samples = buffer.getChannelData(0);
    for (let i=0;i<samples.length;i++) {
      const t = i/context.sampleRate;
      samples[i] = (Math.random()-.5)*Math.min(1,t*350)*Math.exp(-t*26);
    }
    const filter = context.createBiquadFilter();
    filter.type = 'bandpass';
    filter.frequency.value = 1350;
    voice = context.createBufferSource();
    voice.buffer = buffer;
    voice.connect(filter).connect(bus);
    voice.start();
    message('已试听一次音效。');
  } catch { message('暂时无法试听，仍可调整和保存声音设置。',true); }
}

function soundPage() {
  return `<div class="contents">${tracks.map(([id,name,flag]) => `<div class="soundRow">
    <span class="name">${name}</span>
    ${btn(id,'<span class="track"><i class="knob"></i></span>','range',
      `role="slider" aria-label="${name}" aria-valuemin="0" aria-valuemax="100"`)}
    <span class="percent" id="${id}Value"></span>${btn(flag,'','mute')}
    </div>`).join('')}<div class="sample">
    ${btn('sample',icon('play')+'试听音效')}<output id="mix"></output></div></div>`;
}
function refreshSound() {
  const audio = draft.audio;
  for (const [id,name,flag] of tracks) {
    $(id).style.setProperty('--level',audio[id]+'%');
    $(id).setAttribute('aria-valuenow',audio[id]);
    $(id+'Value').textContent = audio[id]+'%';
    $(flag).textContent = audio[flag]?'已静音':'开启';
    $(flag).setAttribute('aria-label',name+'静音');
    $(flag).setAttribute('aria-pressed',audio[flag]);
  }
  const [music,sfx] = levels().map(n => Math.round(n*10000)/100+'%');
  $('mix').textContent = `实际音量　音乐 ${music}　音效 ${sfx}`;
  applyMix();
}

function displayPage() {
  const choice = (id,name,value) => `<div class="row"><strong>${name}</strong><span class="choice">
    ${btn(id+'Prev','◀','',`aria-label="上一项${name}"`)}<span id="${id}">${value}</span>
    ${btn(id+'Next','▶','',`aria-label="下一项${name}"`)}</span></div>`;
  const d = draft.display;
  return `<div class="display contents"><div>
    ${choice('mode','显示模式',mode(d))}${choice('size','分辨率',size(d))}
    ${btn('try','试用显示')}<p>仅在此处预览，15 秒内未确认将自动还原。</p></div>
    <div><div class="monitor"><div class="screen ${d.mode==='borderless'?'fullscreen':''}" style="width:${d.width/20}%;height:${d.width/20}%"></div></div>
    <div class="caption">当前：${mode(screenNow)} · ${size(screenNow)}</div></div></div>`;
}
function keysPage() {
  return `<div class="keys contents">${Object.entries(actions).map(([id,[name]]) =>
    btn(id,`${name}<kbd class="${keys[id]?'':'unbound'}">${keyName(keys[id])}</kbd>`)).join('')}</div>`;
}

function guidance() {
  const hint = (key,text) => `<span><kbd>${key}</kbd> ${text}</span>`;
  return `<div class="guide">${emergency()?'<b class="error">临时导航</b>':''}
    ${hint(label('MoveUp')+label('MoveDown'),'选择')}${hint(label('MoveLeft')+label('MoveRight'),'切页 / 调整')}
    ${hint(label('Interact'),'确认')}${hint(label('Pause'),'返回')}
    ${!emergency() && page===0 && keys.Mute? hint(label('Mute'),'音效'):''}</div>`;
}
function focusOn(id) {
  const el = $(id);
  el.focus({preventScroll:true});
  if (matchMedia('(max-aspect-ratio:1/1)').matches) el.scrollIntoView({block:'nearest'});
}
function message(text='',bad=false) {
  notice = text;
  error = bad;
  const hint = ['拖动滑条或用方向键调整音量。','试用后选择保留，再保存设置。','选择动作，再按下新键。数字 1–6 已预留。'][page];
  const el = $('notice');
  el.textContent = text || (draft ? hint : '本次预览的设置在关闭页面后重置。');
  el.classList.toggle('error',bad);
}
function show(focusId,text='',bad=false) {
  pointer = null;
  if (draft) {
    const tabs = pages.map((name,i) => btn('page'+i,icon(icons[i])+name,'',`role="tab" aria-selected="${page===i}" tabindex="${page===i?0:-1}"`));
    surface.innerHTML = `<section class="frame">${title('游戏设置')}
      <nav role="tablist" class="tabs">${tabs.join('')}</nav>
      ${[soundPage,displayPage,keysPage][page]()}
      <div class="feedback"><span id="notice" role="status"></span>
      ${keyError?'<span class="error">按键仅本局生效，未保存</span>':'<small>按键单独即时保存</small>'}</div>
      <div class="buttons">${btn('reset',page===2?'恢复默认按键':'恢复本页默认')}
      ${btn('cancel','取消')}${btn('save','保存并返回','primary')}</div>${guidance()}</section>`;
    if (page===0) refreshSound();
  } else {
    const pause = origin==='pause';
    const on = memory.preferences.audio;
    surface.innerHTML = `<section class="frame compact">${title(pause?'已暂停':'暮铃镇')}
      ${pause?btn('resume','继续','primary'):''}${btn('open','游戏设置',pause?'':'primary')}
      ${pause?btn('quick',`游戏音效：${on.sfxMuted?'关闭':on.muted?'开启（总静音）':'开启'}`):btn('pause','暂停')}
      <p id="notice" role="status"></p>${keyError?'<div class="error">按键仅本局生效，未保存</div>':''}${guidance()}</section>`;
  }
  message(text,bad);
  focusOn(focusId);
}
function begin() {
  screenAtOpen = copy(screenNow);
  draft = copy(memory.preferences);
  approved = null;
  page = 0;
  show('page0');
}
function commit(value,type) {
  if (scenario.get('fail')===type && beforeFailure-- <= 0) {
    scenario.delete('fail'); // one-shot fault; the next deliberate save can succeed
    return false;
  }
  memory[type] = copy(value);
  return true;
}
function leave(save) {
  stopSample();
  if (save) {
    if (!same(draft.display,screenNow) || (!same(draft.display,screenAtOpen) && (!approved || !same(approved,draft.display)))) {
      return tryDisplay();
    }
    if (!commit(draft,'preferences')) {
      draft = copy(memory.preferences);
      screenNow = copy(screenAtOpen);
      approved = null;
      applyMix();
      return show('save','未保存，已恢复原设置。请重新调整后再试。',true);
    }
  } else screenNow = copy(screenAtOpen);
  draft = null;
  page = null;
  applyMix();
  show('open',save?'音画设置已保存至本次预览。':'已撤销音画更改。');
}
function quickMute() {
  const next = copy(memory.preferences);
  next.audio.sfxMuted = !next.audio.sfxMuted;
  const ok = commit(next,'preferences');
  applyMix();
  show(document.activeElement.id || 'open',!ok?'未保存，已恢复原设置。':next.audio.sfxMuted?'音效已关。':next.audio.muted?'音效已开，当前总静音。':'音效已开。',!ok);
}

function modal(data,heading,body,buttons,initial) {
  pointer = null;
  dialog = data;
  surface.inert = true;
  shade.innerHTML = `<section class="frame modal" role="dialog" aria-modal="true" aria-labelledby="heading">
    <h2 id="heading">${heading}</h2><p id="description" role="status">${body}</p>
    <div class="row">${buttons}</div></section>`;
  shade.hidden = false;
  focusOn(initial);
}
function dismiss() {
  clearInterval(timer);
  shade.hidden = true;
  shade.replaceChildren();
  surface.inert = false;
  pointer = null;
  dialog = null;
}
function tryDisplay() {
  stopSample();
  const returnTo = document.activeElement.id;
  const previous = screenNow;
  screenNow = copy(draft.display);
  modal({type:'trial',returnTo,previous,deadline:performance.now()+15000},'保留这次显示设置？',
    `${mode(screenNow)} · ${size(screenNow)}<br><span class="countdown" id="seconds">15</span> 秒后自动还原。`,
    btn('keep','保留')+btn('restore','还原'),'restore');
  timer = setInterval(() => {
    const seconds = Math.ceil((dialog.deadline-performance.now())/1000);
    if (seconds>0) $('seconds').textContent = seconds;
    else endTrial(false,'试用已超时');
  },100);
}
function endTrial(keep,why='') {
  const {previous,returnTo,deadline} = dialog;
  dismiss();
  if (keep && performance.now()<deadline && focused) {
    approved = copy(screenNow);
    show('save','显示已保留，选择「保存并返回」完成设置。');
  } else {
    screenNow = previous;
    draft.display = copy(previous);
    approved = same(previous,screenAtOpen)?null:copy(previous);
    show(returnTo,`${why?why+'，':''}已还原至${mode(previous)} ${size(previous)}。`);
  }
}
function capture(id) {
  modal({type:'capture',id,starter:new Set(held)},`更改按键 · ${actions[id][0]}`,
    `当前按键：<kbd>${keyName(keys[id])}</kbd><br>请按下新键，按 Esc 取消。`,btn('abort','取消'),'abort');
}
function endBinding(text='已取消改键。') {
  const {id} = dialog;
  dismiss();
  show(id,text);
}
function writeKeys(newKeys,id) {
  keys = newKeys;
  keyError = !commit(keys,'input');
  if (dialog) dismiss();
  show(id,keyError?'按键保存失败。':id==='reset'?'按键已恢复默认。':`${actions[id][0]}已绑定至 ${keyName(keys[id])}。`,keyError);
}
function recordKey(code) {
  const {id,starter} = dialog;
  if (code==='Escape') return endBinding();
  if (starter.size) return;
  if (/^Digit[1-6]$/.test(code)) {
    $('description').textContent = '数字 1–6 留给道具栏，请按其他键。';
    return;
  }
  if (!Object.hasOwn(labels,code) && !/^(Key[A-Z]|Digit[0-9]|F([1-9]|1[0-2])|Enter|Tab|Home|End)$/.test(code)) {
    $('description').textContent = '不支持这个键，请按其他键。';
    return;
  }
  if (code===keys[id]) return endBinding('按键未变。');
  const owner = Object.keys(keys).find(k => keys[k]===code);
  if (!owner) return writeKeys({...keys,[id]:code},id);
  modal({type:'conflict',id,code,owner},'按键已占用',
    `<kbd>${keyName(code)}</kbd> 已绑定「${actions[owner][0]}」，要改给「${actions[id][0]}」吗？<br>
    交换后「${actions[owner][0]}」${keys[id]?'使用 '+keyName(keys[id]):'将未绑定'}；覆盖会解除它的绑定。`,
    btn('swap','交换')+btn('overwrite','覆盖')+btn('abort','取消'),'abort');
}

function changeDisplay(id,step) {
  const d = draft.display;
  if (id.startsWith('mode')) d.mode = d.mode==='windowed'?'borderless':'windowed';
  else {
    const index = sizes.findIndex(([width]) => width===d.width);
    [d.width,d.height] = sizes[wrap(index+step,sizes.length)];
  }
  approved = null;
  show(id);
}
function adjustVolume(id,value) {
  draft.audio[id] = Math.max(0,Math.min(value,100));
  refreshSound();
  message('声音更改可立即试听，取消可撤销。');
}
function switchPage(next) {
  stopSample();
  page = next;
  show('page'+page);
}
function activate(id) {
  if (dialog) {
    if (dialog.type==='trial') return endTrial(id==='keep');
    if (id==='abort') return endBinding();
    if (dialog.type==='conflict') {
      const {owner,id:target,code} = dialog;
      writeKeys({...keys,[owner]:id==='swap'?keys[target]:null,[target]:code},target);
    }
    return;
  }
  if (!draft) {
    if (id==='open') begin();
    if (id==='quick') quickMute();
    if (id==='pause' || id==='resume') {
      origin = id==='pause'?'pause':'town';
      show(id==='pause'?'resume':'pause');
    }
    return;
  }
  if (id.startsWith('page')) return switchPage(Number(id.slice(4)));
  if (id==='save' || id==='cancel') return leave(id==='save');
  if (id==='reset') {
    if (page===2) return writeKeys({...factoryKeys},'reset');
    if (page===0) draft.audio = copy(defaults.audio);
    else { draft.display = copy(defaults.display); approved = null; }
    return show('reset',`已恢复${pages[page]}默认值，保存后生效。`);
  }
  if (page===0) {
    if (id==='sample') return sample();
    if (!tracks.some(t => t[2]===id)) return;
    const a = draft.audio;
    a[id] = !a[id];
    refreshSound();
    message(a.muted?'当前总静音，各项音量仍会保留。':'');
  } else if (page===1) {
    if (id==='try') return tryDisplay();
    changeDisplay(id,id.endsWith('Next')?1:-1);
  } else capture(id);
}
function move(id,step,horizontal) {
  if (!dialog && draft && horizontal) {
    if (id.startsWith('page')) return switchPage(wrap(page+step,pages.length));
    if ($(id).classList.contains('range')) return adjustVolume(id,draft.audio[id]+5*step);
    if (/^(mode|size)/.test(id)) return changeDisplay(id,step);
  }
  const buttons = [...(dialog?shade:surface).querySelectorAll('button:not([tabindex="-1"])')];
  const index = buttons.findIndex(b => b.id===id);
  focusOn(buttons[wrap(index+step,buttons.length)].id);
}
function back() {
  if (dialog) return dialog.type==='trial' ? endTrial(false) : endBinding();
  if (draft) return leave(false);
  activate(origin==='pause'?'resume':'pause');
}
function onKey(event) {
  const code = event.code;
  if (event.isComposing || event.metaKey || (event.ctrlKey && !code.startsWith('Control')) || (event.altKey && !code.startsWith('Alt'))) return;
  const k = nav();
  const captureMode = dialog?.type==='capture';
  const physicalCancel = code==='Escape' && !!dialog;
  const isTab = code==='Tab' && !Object.values(k).includes(code);
  const isEnter = code==='Enter' && !Object.values(k).includes(code);
  if (!captureMode && !physicalCancel && !isTab && !isEnter && !['Space','Enter','Tab'].includes(code) && !Object.values(k).includes(code)) return;
  event.preventDefault();
  if (pointer || event.repeat || held.has(code)) return;
  held.add(code);
  if (captureMode) return recordKey(code);
  if (physicalCancel || code===k.Pause) return back();
  const id = document.activeElement.id;
  if (!id) return;
  if (code===k.Interact || isEnter) return activate(id);
  if (code===k.Mute && !dialog) {
    if (!draft) quickMute();
    else if (page===0) activate('sfxMuted');
    return;
  }
  if (isTab) return move(id,event.shiftKey?-1:1,false);
  const direction = navIds.slice(0,4).findIndex(action => code===k[action]);
  if (direction!==-1) move(id,direction%2===0?-1:1,direction>=2);
}

function drag(event) {
  const rect = pointer.button.querySelector('.track').getBoundingClientRect();
  adjustVolume(pointer.button.id,Math.round((event.clientX-rect.left)*100/rect.width));
}
document.addEventListener('pointerdown',event => {
  const button = event.target.closest('button');
  if (!button || event.button!==0 || !event.isPrimary || pointer || !(dialog?shade:surface).contains(button)) {
    if (event.pointerType==='mouse') event.preventDefault();
    return;
  }
  event.preventDefault();
  focusOn(button.id);
  pointer = {button,id:event.pointerId,range:button.classList.contains('range')};
  button.setPointerCapture(event.pointerId);
  if (pointer.range) drag(event);
});
document.addEventListener('pointermove',event => {
  if (pointer?.range && event.pointerId===pointer.id) drag(event);
});
document.addEventListener('pointerup',event => {
  if (event.pointerId!==pointer?.id) return;
  const {button,range} = pointer;
  pointer = null;
  if (!range && button.contains(document.elementFromPoint(event.clientX,event.clientY))) activate(button.id);
});
document.addEventListener('pointercancel',() => { pointer = null; });
// Only assistive activation reaches this path. Pointer and keyboard actions run once above.
document.addEventListener('click',event => {
  const button = event.target.closest('button');
  if (!event.detail && button && (dialog?shade:surface).contains(button)) activate(button.id);
});
document.addEventListener('keydown',onKey);
document.addEventListener('keyup',event => {
  held.delete(event.code);
  dialog?.starter?.delete(event.code);
});
function blur() {
  focused = false;
  pointer = null;
  held.clear();
  applyMix();
  if (dialog?.type==='trial') endTrial(false,'窗口已切换');
  else if (dialog) endBinding();
}
function fit() {
  const scale = Math.min(innerWidth/1280,innerHeight/720);
  stage.style.transform = `translate(-50%,-50%) scale(${scale})`;
  if (dialog?.type==='trial') endTrial(false,'窗口大小改变');
}
window.addEventListener('resize',fit);
window.addEventListener('blur',blur);
window.addEventListener('focus',() => { focused = true; applyMix(); });
document.addEventListener('visibilitychange',() => { if (document.hidden) blur(); });
fit();
begin();
})();
