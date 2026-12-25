'use strict';
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const out=path.resolve(__dirname,'../../../tmp/m4-gm-window');
fs.mkdirSync(out,{recursive:true});
process.env.TMP=process.env.TEMP=out;
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,
  path.join(require('node:os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node')]}));
const url=pathToFileURL(path.join(__dirname,'index.html')).href;
const baseline=fs.readFileSync(path.join(__dirname,'../dev-chapters/results.txt'),'utf8');
const checks=[],errors=[];
async function smoke(page){
  page.setDefaultTimeout(4500);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
  page.on('request',r=>{if(r.url()!==url)errors.push(r.url())});
  await page.addInitScript(()=>{
    const reject=()=>{console.error('storage write');throw Error('storage write')};
    for(const k of ['setItem','removeItem','clear'])Storage.prototype[k]=reject;
    IDBFactory.prototype.open=reject;
  });
  const el=s=>page.locator(s),click=s=>el(s).click(),fill=(id,v)=>el('#'+id).fill(String(v));
  const key=k=>page.keyboard.press(k),txt=s=>el(s).innerText();
  const tab=n=>click(`[data-tab="${n}"]`),choose=id=>click(`[data-id="${id}"]`);
  const apply=()=>click('#apply'),accept=()=>click('#accept');
  const state=()=>page.evaluate(()=>structuredClone(player));
  const shot=async name=>{
    const clipped=await page.evaluate(()=>[...document.querySelectorAll('body,main,button,section,input,select,aside,dialog[open]')]
      .filter(el=>el.clientWidth && el.scrollWidth>el.clientWidth+1).map(el=>el.id||el.textContent.slice(0,12)));
    assert.deepEqual(clipped,[],`horizontal overflow ${name}: ${clipped}`);
    await page.screenshot({path:path.join(out,name+'.png'),fullPage:true});
  };
  await page.goto(url);
  assert.equal(await el('#choices button').count(),16);
  const fresh=await state();assert.deepEqual(fresh,{level:1,bag:{worn_sword:1},events:[],practice:null});
  await shot('home');
  await key('/');assert.equal(await page.evaluate(()=>document.activeElement.id),'query');
  await fill('query','C2-03');await el('#chapter').selectOption('2');await el('#route').selectOption('B');
  assert.equal(await el('#choices button').count(),1);
  assert.equal(await txt('[data-fork][aria-pressed=true]'),'C2-B 低轨泵房');
  await shot('fork');await apply();
  assert.equal(await page.evaluate(()=>document.activeElement.id),'cancel');await key('Escape');
  assert.deepEqual(await state(),fresh);await apply();await accept();
  assert.equal((await state()).practice.route,'C2-B 低轨泵房');
  assert.equal(await el('nav button:disabled').count(),5);await key('3');await shot('practice');
  await key('Escape');assert.deepEqual(await state(),fresh);await click('#clear');
  await fill('query','C5-99');assert.equal(await el('#apply').count(),0);await key('Enter');
  await click('#clear');await fill('query','月镜影');assert.equal(await el('#choices button').count(),3);
  await click('#clear');await fill('query','C1-');await key('ArrowDown');await key('Enter');
  assert.match(await txt('#modal'),/C1-02/);await key('Tab');await key('Enter');
  assert.equal((await state()).practice.id,'C1-02');await apply();assert.deepEqual(await state(),fresh);
  checks.push('chapter + branch filters, id/enemy search, no stale action on empty list, default cancel + Esc, keyboard confirm, practice lock + return');
  await key('2');await fill('lvl',91);await key('Enter');assert.deepEqual(await state(),fresh);
  await fill('lvl',90);await key('Enter');await accept();assert.equal((await state()).level,90);await shot('level');
  await tab(2);assert.equal(await el('#choices button').count(),31);
  await el('#kind').selectOption('equipment');assert.equal(await el('#choices button').count(),20);
  await fill('query','断门锋');await fill('qty',23);await apply();await click('#cancel');
  assert.equal((await state()).bag.gatebreaker_edge,undefined);
  await apply();await accept();assert.equal(await txt('#occupied'),'24 / 24');
  const full=await state();await fill('qty',1);await apply();assert.match(await txt('#message'),/整批未发放/);
  assert.deepEqual(await state(),full);await shot('refused');await click('#clear');
  await el('#kind').selectOption('material');assert.equal(await el('#choices button').count(),11);
  await choose('bell_cord');for(const n of [0,10000,'2.5','-1','1e1','']){
    await fill('qty',n);await apply();assert.deepEqual(await state(),full);
  }
  await fill('qty',9999);await apply();await accept();assert.equal(await txt('#materials'),'9999');
  await click('#bag');assert.match(await txt('#modal'),/暮铃铜丝绳/);await key('Escape');await shot('items');
  await tab(1);await choose('1');await apply();await accept();
  assert.deepEqual((await state()).bag,{...full.bag,bell_cord:9999});
  checks.push('levels 91 rejected, 90 and 1 applied, 20 equipment + 11 materials, cancelled batch, exact capacity, overflow, invalid quantities and separate stack at full capacity');
  await tab(4);
  for(const id of ['hidden.lamplighter','C2-H1','C3-H1','C4-H1']){
    await choose(id);await apply();await accept();assert.ok((await state()).events.includes(id));
  }
  await apply();await accept();assert.equal(await txt('#discovered'),'3 / 4');await shot('events');
  const before=await state();await click('#reset');await key('Escape');assert.deepEqual(await state(),before);
  await click('#reset');await accept();assert.deepEqual(await state(),fresh);
  checks.push('4 discovery flags toggled, no reward; cancelled reset and confirmed reset');
  await tab(3);
  const totals=()=>el('#totals .pair').evaluateAll(rows=>Object.fromEntries(rows.map(r=>[r.children[0].textContent,r.children[1].textContent])));
  const expected=s=>Object.fromEntries(s.trim().split('，').map(kv=>kv.split(' ')));
  const fights=[...baseline.matchAll(/PASS \d+ ticks: (C\d-\d+) (C\d-[AB])? · 首胜 1 次 · 种子 411：([^\r\n]+)/g)];
  assert.equal(fights.length,22);
  for(const [,id,fork,items] of fights){
    await choose(id);if(fork)await click(`[data-fork="${fork}"]`);
    await apply();assert.deepEqual(await totals(),expected(items),`${id} ${fork||''}`);
    await click('#repeat');await apply();assert.deepEqual(await totals(),{'已领无掉落':'×1'});
    await click('#first');
  }
  await choose('C1-01');await fill('count',100);await apply();
  const hundred=expected(baseline.match(/首胜 100 次 · 种子 411：([^\r\n]+)/)[1]);
  assert.deepEqual(await totals(),hundred);await shot('drops');
  await apply();assert.deepEqual(await totals(),hundred);
  for(const [seed,count] of [['9223372036854775807',2],['-9223372036854775809',1],['0',0],['0',101],['hello',1]]){
    await fill('seed',seed);await fill('count',count);await apply();
    assert.equal(await el('#message.bad').count(),1);assert.equal(await el('#totals').count(),0);
  }
  for(const seed of ['9223372036854775807','-9223372036854775808']){
    await fill('seed',seed);await fill('count',1);await apply();assert.equal((await totals()).经验,'×60');
  }
  assert.deepEqual(await state(),fresh);
  checks.push('22 first-win totals vs dev-chapters/results.txt, 22 repeat checks, seed 411 x100 twice, signed 64-bit endpoints, overflow and count limits, no player change');
  await page.setViewportSize({width:390,height:844});await tab(0);await shot('narrow');
  await tab(2);await choose('dial_compass');await fill('qty',1);await apply();await accept();
  assert.equal((await state()).bag.dial_compass,1);await shot('narrow-items');
  await page.reload();assert.deepEqual(await state(),fresh);
  checks.push('390px narrow screen, fresh on reload; no browser errors, external requests or detected storage writes');
}
(async()=>{
  const browser=await chromium.launch({channel:'msedge',headless:true});
  try{
    const page=await browser.newPage({viewport:{width:1280,height:720},offline:true});
    await smoke(page);assert.deepEqual(errors,[]);
    const result=`Edge ${browser.version()} / offline file://\n`+checks.map(c=>'PASS '+c).join('\n')+'\n';
    fs.writeFileSync(path.join(out,'results.txt'),result);console.log(result);
  }finally{await browser.close()}
})().catch(e=>{console.error(e,errors);process.exitCode=1});
