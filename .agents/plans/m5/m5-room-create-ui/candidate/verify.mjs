import assert from 'node:assert/strict';
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
import {spawn} from 'node:child_process';
import {setTimeout as pause} from 'node:timers/promises';
import fixture from './room.js';
const {RoomFixture, RoomFailure} = fixture;
const file = name => new URL(name, import.meta.url);
const matrix = fs.readFileSync(file('../../plans/m5/m5-room-create-ui/error-matrix.csv'), 'utf8').trim().split(/\r?\n/).slice(1).map(s=>s.split(','));
const cases = new Map(matrix.map(([id, trigger, state, message, to])=>[id,{id,trigger,state,message,to}]));
assert.equal(cases.size,matrix.length);
const result = {transport:[], browser:[], review:'PENDING'};
const r = new RoomFixture();
const c = Object.freeze({ CharacterId:'same-local-slot', Name:'同名剑士', ClassId:'swordsman', AppearancePresetId:'base' });
const options = {name:'暮铃镇小队', password:'abc123'};
function fail(id, action) {
  const before=r.list();
  assert.throws(action,e=> e instanceof RoomFailure && e.code===id && e.message===cases.get(id).message,id);
  assert.deepEqual(r.list(),before,`failure mutated state: ${id}`);
  result.transport.push(id);
}
fail('R01',()=>r.create('a', c, {name:'  '}));
fail('R02',()=>r.create('a', c, {name:'<>/'}));
fail('R02',()=>r.create('a', c, {name:'我'.repeat(17)}));
fail('R21',()=>r.create('a', c, {name:'名',password:'a b'}));
fail('R19',()=>r.create('a', null, options));
const {id}=r.create('a', c, options);
const duplicate=r.create('c', c, options);
assert.notEqual(id,duplicate.id);
assert.equal(r.list().length,2);
assert(!JSON.stringify(r.list()).includes(options.password));
fail('R20',()=>r.create('d',c,options,id));
fail('R06',()=>r.join('absent','b', c));
fail('R04',()=>r.join(id,'b',c));
fail('R05',()=>r.join(id,'b',c,'x'));
fail('R11',()=>r.start(id,'a'));
r.failNext=true;
fail('R09',()=>r.join(id,'b',c,options.password));
const snapshot=r.join(id,'b',c,options.password);
snapshot.seats[0].ready=true;
assert.equal(r.read(id).seats[0].ready,false);
fail('R07',()=>r.join(id,'c',c,options.password));
fail('R08',()=>r.join(id,'b',c,options.password));
fail('R12',()=>r.start(id,'a'));
fail('R17',()=>r.start(id,'b'));
fail('R17',()=>r.edit(id,'b',{name:'不允许'}));
assert(r.ready(id,'a',true).seats[0].ready);
assert(!r.ready(id,'a',false).seats[0].ready);
r.ready(id,'b',true);
r.edit(id,'a',{name:'重命名'});
assert(r.read(id).seats.every(s=>!s.ready));
r.ready(id,'a',true);
r.leave(id,'b');
assert.equal(r.read(id).seats.length,1);
assert(!r.read(id).seats[0].ready);
r.join(id,'b',c,options.password);
r.ready(id,'a',true);
r.ready(id,'b',true);
assert.equal(r.start(id,'a').started,true);
fail('R18',()=>r.start(id,'a'));
fail('R18',()=>r.ready(id,'b',false));
const closed=r.leave(id,'a');
assert.equal(closed.message,cases.get('R10').message);
assert.deepEqual(r.list(),[duplicate]);
result.transport.push('R03','R10','R13','R14','R15','R16');
result.transport=[...new Set(result.transport)].sort();
assert.deepEqual(result.transport,[...cases.keys()]);
console.log(`Transport: ${result.transport.length}/${matrix.length}`);

function play() {
  const rows=[];
  const $=id=>document.getElementById(id);
  const click=id=>$(id).click();
  const join=i=>document.querySelectorAll('[data-join]')[i].click();
  function ok(condition,why) { if (!condition) throw Error(why); }
  function view(name,id) {
    const active=document.querySelector('section:not([hidden])');
    ok(active.dataset.view===name,`${name} expected ${id}: ${active.textContent}`);
    ok(document.documentElement.scrollWidth<=innerWidth,`overflow on ${name}`);
    if(id) rows.push({id,view:name,text:name==='error'?$('errorMessage').textContent:$('notice').textContent});
  }
  try {
    view('room-list');
    click('refreshRooms');
    ok(document.querySelectorAll('[data-join]')[2].disabled,'full');
    click('openCreate'); view('create-form');
    ok(document.activeElement===$('roomName'),'name focus');
    click('submitCreate');view('error','R01');click('errorRetry');
    $('roomName').value='?';click('submitCreate');view('error','R02');click('errorRetry');
    $('roomName').value='我的房间';$('roomPassword').value='a b';click('submitCreate');view('error','R21');click('errorRetry');
    $('roomPassword').value='123';click('submitCreate');view('lobby','R03');
    ok($('startRoom').disabled,'R11');
    click('peer');ok($('startRoom').disabled,'R12');click('peerReady');
    click('toggleReady');view('lobby','R13');ok(!$('startRoom').disabled,'double ready');
    click('toggleReady');view('lobby','R14');ok($('startRoom').disabled,'cancel');
    click('edit');$('roomName').value='暮铃镇小队';click('submitCreate');
    ok($('peerReady').textContent==='队友准备','edit did not reset');
    click('peer');ok($('peerReady').hidden,'peer left');click('peer');click('peerReady');click('toggleReady');
    click('startRoom');view('started','R16');click('startedBack');view('room-list');
    ok(document.querySelectorAll('[data-join]').length===3,'stale host');
    join(1);view('join-password');$('passwordForm').requestSubmit();view('error','R04');click('errorRetry');
    $('joinPassword').value='x';$('passwordForm').requestSubmit();view('error','R05');click('errorRetry');
    $('joinPassword').value='1234';$('passwordForm').requestSubmit();view('lobby');
    ok($('startRoom').hidden && $('edit').hidden,'guest authority');click('peer');view('error','R10');click('errorBack');
    click('fail');join(0);view('error','R09');click('errorRetry');view('room-list');
    join(0);view('lobby');click('leaveRoom');view('room-list','R15');
    click('stale');view('error','R06');click('errorBack');view('room-list');
    click('openCreate');document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));view('room-list');
    return rows;
  } catch(e) {throw Error(`${e.message}: ${JSON.stringify(rows)}`);}
}
const edge=process.env.M5_ROOM_BROWSER||'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const profile=fileURLToPath(file(`test-edge-${process.pid}`));
const active=file(`test-edge-${process.pid}/DevToolsActivePort`);
const target=file('index.html').href;
const proc=spawn(edge,['--headless=new','--disable-background-networking','--disable-gpu','--no-first-run','--remote-debugging-port=0',`--user-data-dir=${profile}`,target],{stdio:'ignore',windowsHide:true});
let ws, serial=0, sessionId;
const pending=new Map();
function send(method,params={}) {
  return new Promise((resolve,reject)=>{
    const request=++serial;
    const timer=setTimeout(()=>reject(new Error(`Timeout: ${method}`)),5000);
    pending.set(request,msg=>{clearTimeout(timer);pending.delete(request);if(msg.error)reject(new Error(msg.error.message));else resolve(msg.result);});
    ws.send(JSON.stringify({method,params,id:request,sessionId:method.startsWith('Target.')||method==='Browser.close'?undefined:sessionId}));
  });
}
async function run(expression) {
  const response=await send('Runtime.evaluate',{expression,returnByValue:true});
  if(response.exceptionDetails) throw Error(response.exceptionDetails.exception.description);
  return response.result.value;
}
try {
  for(let i=0;i<80&&!fs.existsSync(active);i++)await pause(100);
  const [port,address]=fs.readFileSync(active,'utf8').trim().split(/\r?\n/);
  ws=new WebSocket(`ws://127.0.0.1:${port}${address}`);
  await new Promise((resolve,reject)=>{ws.onopen=resolve;ws.onerror=reject;});
  ws.onmessage=event=>{const msg=JSON.parse(event.data);pending.get(msg.id)?.(msg)};
  for (const width of [1140,390]) {
    const {targetId}=await send('Target.createTarget',{url:target});
    sessionId=(await send('Target.attachToTarget',{targetId,flatten:true})).sessionId;
    await send('Emulation.setDeviceMetricsOverride',{width,height:820,deviceScaleFactor:1,mobile:false});
    for(let i=0;i<80;i++) {if(await run("document.readyState==='complete' && document.querySelectorAll('[data-join]').length === 3")) break; await pause(80);}
    fs.writeFileSync(file(`list-${width}.png`),Buffer.from((await send('Page.captureScreenshot')).data,'base64'));
    const steps=await run(`(${play})()`);
    for (const s of steps) {
      assert.equal(s.text,cases.get(s.id).message,s.id);
      assert.equal(s.view,cases.get(s.id).state,s.id);
    }
    result.browser.push({width,steps});
    console.log(`Browser ${width}: ${steps.length} verified states`);
  }
  fs.writeFileSync(file('verification.json'),JSON.stringify(result,null,2)+'\n');
} finally {
  if(ws?.readyState===1) {await send('Browser.close').catch(()=>{});ws.close();}
  else proc.kill();
}
