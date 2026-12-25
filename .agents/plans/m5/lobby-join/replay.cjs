'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {execFileSync} = require('node:child_process');
const {chromium} = require(require.resolve('playwright', {paths:[__dirname,
  path.join(require('node:os').homedir(), '.cache/codex-runtimes/codex-primary-runtime/dependencies/node')]}));
const out = path.resolve(__dirname, '../../../tmp/m5-lobby-join');
const localUrl = pathToFileURL(out).href + '/';

async function run(browser, width, keyboard) {
  const page = await browser.newPage({viewport:{width, height:820}, offline:true});
  page.setDefaultTimeout(2500);
  const errors = [], steps = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', req => {if (!req.url().startsWith(localUrl)) errors.push(req.url());});
  await page.addInitScript(() => {
    window.changes = [];
    window.addEventListener('character-selected', e => window.changes.push(e.detail));
    for (const fn of ['setItem','removeItem','clear']) Storage.prototype[fn] = () => { throw Error(`Unexpected Storage.${fn}`); };
  });
  const el = s => page.locator(s);
  const key = k => page.keyboard.press(k);
  const active = s => el(s).evaluate(node => document.activeElement === node);
  const current = () => page.evaluate(() => window.CharacterSelection.current());
  const screenshot = name => page.screenshot({path:path.join(out, `${name}-${width}.png`), fullPage:true});
  async function tabTo(s) {
    for (let i = 0; i < 22; i++) {
      if (await active(s)) return;
      await key('Tab');
    }
    throw Error('Not reachable with Tab: ' + s);
  }
  async function press(s) {
    if (!keyboard) return el(s).click();
    await tabTo(s);
    await key(await el(s).getAttribute('type') === 'checkbox' ? 'Space' : 'Enter');
  }
  async function input(s, text) {
    if (!keyboard) return el(s).fill(text);
    await tabTo(s);
    await key('Control+a');
    await key('Backspace');
    await page.keyboard.insertText(text);
  }
  async function step(action, expected, notice) {
    const state = await page.evaluate(() => {
      const $ = id => document.getElementById(id);
      const room = !$('rooms').hidden;
      const screen = room ? $('rooms').querySelector('section:not([hidden])').dataset.view :
        $('home').hidden ? $('view').dataset.screen : 'home';
      const status = room ? screen === 'error' ? $('errorMessage').textContent : $('notice').textContent :
        screen === 'home' ? $('selectionInfo').textContent : $('status').textContent;
      const ids = [...document.querySelectorAll('[id]')].map(e => e.id);
      const focus = document.activeElement;
      return {screen, status, focus:focus.id || focus.tagName, width:document.documentElement.scrollWidth,
        unique:new Set(ids).size === ids.length, focused:!!focus.closest('main:not([hidden])') && !!focus.offsetWidth,
        character:CharacterSelection.current()?.Name ?? null};
    });
    assert.equal(state.screen, expected, action + ' ' + JSON.stringify(state));
    if (notice) assert.match(state.status, notice, action);
    assert(state.unique && state.width <= width, 'Layout: ' + JSON.stringify(state));
    if (keyboard) assert(state.focused, 'Lost focus: ' + JSON.stringify(state));
    steps.push({action, screen:state.screen, character:state.character, focus:state.focus, status:state.status});
  }
  async function seat(character, host) {
    const local = el('#seats [data-character]');
    assert.equal(await local.getAttribute('data-character'), character.CharacterId);
    assert((await local.textContent()).includes(character.Name));
    assert.equal(await el('#roomPortrait').getAttribute('src'), character.AppearancePresetId + '.png');
    assert.equal(await el('#changePlayer').isVisible(), false);
    for (const s of ['#edit','#startRoom']) assert.equal(await el(s).isVisible(), host);
    assert.deepEqual(await current(), character);
  }
  await page.goto(localUrl + 'index.html');
  await step('空选不能入房', 'home', /请先选择/);
  assert(await el('#play').isDisabled());
  await press('#goRoster');
  await press('#new');
  await step('打开创角', 'edit');
  for (const [name, message] of [['  ', /输入角色名/], ['秋霜', /已存在/], ['A/B', /仅支持/]]) {
    await input('#name', name); await press('#creator [type=submit]');
    await step('拦截 ' + name, 'edit', message);
  }
  await input('#name','霜桥');
  if (keyboard) { await key('Shift+Tab'); await key('ArrowLeft'); }
  else await press('[value=both]');
  await screenshot('create');
  await press('#creator [type=submit]');
  await press('#fail'); await press('#create');
  await step('创建失败不产生选角', 'review', /写入失败/);
  assert.equal(await current(), null);
  await press('#fail'); await press('#create');
  await step('重试成功并选中', 'selected', /加入名册/);
  const saved = await current();
  assert.equal(saved.Name, '霜桥'); assert.equal(saved.AppearancePresetId, 'both');
  assert(await page.evaluate(() => Object.isFrozen(CharacterSelection.current())));
  await press('#enterRooms');
  await step('以新角色进入同窗房间列表', 'room-list');
  assert.equal(await el('[data-join]').count(), 3);
  assert(await el('[data-join="LAN-0003"]').isDisabled());
  await screenshot('list');
  await press('#openCreate'); await input('#roomName','取消建房');
  if (keyboard) await key('Escape'); else await press('#cancelCreate');
  await step('取消不创建房间', 'room-list', /取消创建/);
  await press('summary'); await press('#failConnection');
  await press('#openCreate'); await press('#submitCreate');
  await step('空房间名', 'error', /输入房间名/);
  await press('#errorRetry'); await input('#roomName','暮铃镇小队'); await press('#submitCreate');
  await step('连接失败可恢复', 'error', /连接失败/);
  await press('#errorRetry');
  assert.equal(await el('#roomName').inputValue(),'暮铃镇小队');
  await press('#submitCreate'); await step('重试建房，房主编号对应选角', 'lobby', /房间已创建/);
  await seat(saved, true);
  assert(await el('#startRoom').isDisabled());
  await press('#peer'); await press('#peerReady'); await press('#toggleReady');
  await step('队友加入，双人准备', 'lobby');
  assert(await el('#startRoom').isEnabled());
  await screenshot('ready');
  await press('#edit'); await press('#submitCreate');
  await step('房主改房清空准备', 'lobby', /重新准备/);
  assert(await el('#startRoom').isDisabled());
  await press('#toggleReady'); await press('#peerReady'); await press('#startRoom');
  await step('确认开始只达演示终点', 'started');
  await press('#startedBack'); await step('关闭自建房', 'room-list', /房间已关闭/);
  assert.equal(await el('#seats .seat').count(), 0);
  assert.equal(await el('[data-join]').count(), 3);
  await press('#changePlayer'); await step('退出后换角', 'list');
  await press('[data-select="demo-01"]'); await press('#enterRooms');
  const second = await current(); assert.equal(second.Name, '秋霜');
  assert.notEqual(second.CharacterId, saved.CharacterId);
  await press('[data-join="LAN-0002"]');
  if (keyboard) await key('Escape'); else await press('#cancelPassword');
  await step('取消密码房加入', 'room-list', /已取消/);
  await press('[data-join="LAN-0002"]'); await input('#joinPassword','0000'); await press('#passwordForm .primary');
  await step('密码错误', 'error', /密码错误/);
  await press('#errorRetry'); await input('#joinPassword','1234'); await press('#passwordForm .primary');
  await step('重试加入，客机无开始/改房入口', 'lobby', /已加入房间/);
  await seat(second, false);
  await press('#toggleReady'); await press('#toggleReady');
  await step('客机可取消准备', 'lobby', /取消准备/);
  await press('#leaveRoom'); await step('客机退出', 'room-list', /已退出/);
  assert.equal(await el('#seats .seat').count(), 0);
  await press('[data-join="LAN-0001"]'); await press('#peer');
  await step('房主关闭后通知客机', 'error', /房主已关闭/);
  await press('#errorBack'); await step('返回可操作列表', 'room-list');
  assert.equal(await el('[data-join]').count(),2);
  await press('#changePlayer'); await press('[data-remove="demo-01"]');
  if (keyboard) await key('Escape'); else await press('#back');
  await step('取消删除不丢选角', 'list'); assert.deepEqual(await current(),second);
  await press('[data-remove="demo-01"]'); await press('#fail'); await press('#delete');
  await step('删除失败保护', 'delete', /写入失败/); assert.deepEqual(await current(), second);
  await press('#fail'); await press('#delete');
  await step('删除选中角色后同步清空', 'list', /已移至/);
  assert.equal(await current(),null); assert.equal(await el('#roomIdentity').textContent(), '');
  await press('#rosterBack'); await step('主菜单禁用合作', 'home', /请先选择/);
  assert(await el('#play').isDisabled());
  await press('#goRoster'); await press('#archive'); await press('[data-restore]');
  await step('恢复后需主动重选', 'list', /已恢复/); assert.equal(await current(), null);
  await press('[data-select="demo-01"]'); await press('#back'); await press('#rosterBack');
  await step('同编号恢复至主菜单', 'home', /秋霜/);
  assert.deepEqual(await page.evaluate(() => window.changes), [saved,second,null,second]);
  await press('#play'); await press('#openCreate'); await input('#roomName', '山门夜行'); await press('#submitCreate');
  await seat(second, true);
  await press('#leaveRoom'); await step('手动关闭房间', 'room-list', /已关闭/);
  if (keyboard) await key('Escape'); else await press('#toHome');
  await step('房间列表返回主菜单', 'home');
  await page.reload(); await step('刷新清空临时选角', 'home');
  assert.equal(await current(),null); assert.equal(await el('[data-select]').count(),1);
  await press('#goRoster'); await press('[data-remove="demo-01"]'); await press('#delete');
  await step('删除唯一角色后空名册', 'list');
  assert.equal(await el('#heroName').textContent(), '剑士预览');
  assert.equal(await el('[data-select]').count(), 0);
  await press('#new'); await input('#name','钟楼剑士一二三四五六七八');
  await press('#creator [type=submit]'); await press('#create');
  await press('#enterRooms'); await step('12 字角色名可读', 'room-list');
  await press('#openCreate'); await input('#roomName','0123456789ABCDEF'); await press('#submitCreate');
  await step('16 位房间名满长', 'lobby');
  assert.equal(await el('#lobbyTitle').textContent(),'0123456789ABCDEF');
  await screenshot('long');
  assert.deepEqual(errors,[]);
  await page.close();
  return {width, mode:keyboard ? 'keyboard' : 'mouse', steps, errors};
}

(async () => {
  execFileSync('python',['-B','-X','utf8',path.join(__dirname, 'build.py')]);
  const browser = await chromium.launch({channel:'msedge',headless:true});
  try {
    const cases = [await run(browser,1140,true), await run(browser,390,false)];
    fs.writeFileSync(path.join(__dirname, 'replay.json'), JSON.stringify({browser:'Edge', offline:true, cases},null,2) + '\n');
    for (const c of cases) console.log(`${c.width}: ${c.mode} ${c.steps.length} checks passed, ${c.errors.length} errors`);
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode=1; });
