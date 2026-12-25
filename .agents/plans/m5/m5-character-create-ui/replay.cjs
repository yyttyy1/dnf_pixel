'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const {pathToFileURL} = require('node:url');
const {chromium} = require(require.resolve('playwright',{paths:[__dirname,
  path.join(require('node:os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node')]}));
const out = path.resolve(__dirname,'../../../tmp/m5-character-create-ui');
const steps = [], errors=[];
async function replay(page) {
  page.setDefaultTimeout(3500);
  page.on('pageerror',e=>errors.push(e.message));
  page.on('request',req=>{if (!req.url().startsWith(pathToFileURL(out).href + '/')) errors.push(req.url())});
  await page.goto(pathToFileURL(path.join(out,'index.html')).href);
  await page.evaluate(()=>{
    window.received=[];
    window.addEventListener('character-selected',e=>window.received.push(e.detail));
    const flag = key => () => { window.unwanted.push(key); throw Error(key); };
    window.unwanted=[];
    for (const key of ['setItem','removeItem','clear']) Storage.prototype[key]=flag(key);
  });
  const el = id => page.locator(id);
  const click = id => el(id).click();
  const key = k => page.keyboard.press(k);
  const pic = name => page.screenshot({path:path.join(out, name+'.png'), fullPage:true});
  const current = ()=>page.evaluate(()=>CharacterSelection.current());
  async function check(action,expected,count,notice) {
    const snapshot = await page.evaluate(()=>({
      screen:document.querySelector('#view').dataset.screen,
      count:document.querySelectorAll('[data-select]').length,
      status:document.querySelector('#status').textContent,
      focus:document.activeElement.id || document.activeElement.tagName,
      preset:document.querySelector('#hero').getAttribute('src')
    }));
    assert.equal(snapshot.screen,expected,action);
    if(count!=null) assert.equal(snapshot.count,count,action);
    if(notice) assert.match(snapshot.status,notice,action);
    steps.push({action,...snapshot});
  }
  await check('初始列表','list',1); assert.equal(await current(),null);
  await pic('list');
  await key('Tab'); await key('Tab'); await key('Enter');
  await check('键盘新建','edit');
  for (const [name, warning] of [['  ',/输入/],['坏\\名',/仅支持/],['1234567890123',/最多/],['秋霜',/已存在/]]) {
    await el('#name').fill(name); await key('Enter'); await check(`拦截 ${name}`,'edit',null,warning);
  }
  await el('#name').fill('  霜刃  ');
  await key('Shift+Tab'); await key('ArrowRight');
  assert.equal(await el('#hero').getAttribute('src'),'sleeve.png');
  await key('Tab'); await key('Enter');
  await check('去掉首尾空格，预览','review');
  assert.equal(await el('#heroName').textContent(),'霜刃');
  await key('Escape'); await check('返回编辑','edit');
  await key('Escape'); await check('取消不写档','list',1);
  await click('#new'); await el('#name').fill('  霜刃  ');
  for (const id of ['base','sleeve','sword','both']) {
    await click(`input[value=${id}]`);
    await page.evaluate(()=>document.querySelector('#hero').decode());
    assert.equal(await el('#hero').getAttribute('src'),id+'.png');
    await check('预览 '+id,'edit');
  }
  await pic('create');
  await click('button[type=submit]'); await click('#fail'); await click('#create');
  await check('写入失败保留确认页','review',null,/写入失败/); assert.equal(await current(),null);
  await click('#fail'); await click('#create'); await check('重试正常','selected');
  const saved=await current();
  assert.equal(saved.Name,'霜刃'); assert.equal(saved.ClassId,'swordsman'); assert.equal(saved.AppearancePresetId,'both');
  assert.ok(saved.CharacterId && saved.CharacterId !== saved.Name);
  assert.equal(await page.evaluate(()=>Object.isFrozen(CharacterSelection.current())),true);
  await key('Escape'); await check('返回后无重复创建','list',2);
  await click('[data-select="demo-01"]'); await check('切换已有角色','selected');
  await key('Escape'); await click(`[data-select="${saved.CharacterId}"]`); assert.deepEqual(await current(), saved);
  await key('Escape'); await click(`[data-remove="${saved.CharacterId}"]`);
  await check('删除二次确认','delete'); await key('Escape'); await check('取消删除','list',2);
  await click(`[data-remove="${saved.CharacterId}"]`); await click('#fail'); await click('#delete');
  await check('删除失败不丢选角','delete',null,/写入失败/);assert.deepEqual(await current(),saved);
  await click('#fail'); await click('#delete'); await check('删除后取消选角','list',1);assert.equal(await current(),null);
  await click('#archive'); await click('[data-restore]'); await check('恢复已删除角色','list',2);
  await click(`[data-select="${saved.CharacterId}"]`);assert.deepEqual(await current(),saved);
  assert.deepEqual(await page.evaluate(()=>received.map(c=>c?.Name??null)),['霜刃','秋霜','霜刃',null,'霜刃']);
  assert.deepEqual(await page.evaluate(()=>unwanted),[]);
  await page.setViewportSize({width:375,height:775});
  await key('Escape'); await click('#new'); await el('#name').fill('霜刃');
  await click('button[type=submit]'); await check('窄屏重名恢复','edit',null,/已存在/);
  assert.equal(await page.evaluate(()=>document.body.scrollWidth<=innerWidth),true);
  await pic('mobile'); await page.reload(); await check('刷新重置','list',1);
  assert.deepEqual(errors,[]);
}
(async()=>{
  const browser=await chromium.launch({channel:'msedge',headless:true});
  try {
    await replay(await browser.newPage({offline:true,viewport:{width:1152,height:720}}));
    fs.writeFileSync(path.join(__dirname,'replay.json'),JSON.stringify({isolated:true,engine:'Edge',steps,errors},null,2)+'\n');
    console.log(`${steps.length} steps passed, ${errors.length} browser errors`);
  } finally { await browser.close(); }
})().catch(e=>{console.error(e); process.exitCode=1;});
