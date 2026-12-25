// Offline Edge + native keyboard events. Only the second run supplies a deterministic display clock.
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');
const {pathToFileURL} = require('node:url');
const {createHash} = require('node:crypto');
const {chromium} = require(require.resolve('playwright',{paths:[__dirname,
  path.join(require('node:os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node')]}));
const entry = path.join(__dirname,'index.html');
const snapshots = path.join(__dirname,'views');
fs.mkdirSync(snapshots,{recursive:true});
const report = {html:createHash('sha256').update(fs.readFileSync(entry)).digest('hex'),
  steps:[], actions:[], errors:[], external:[]};

async function verify(browser) {
  const page = await browser.newPage({offline:true,viewport:{width:1280,height:720}});
  page.on('request',req => {if (!/^(file|data):/.test(req.url())) report.external.push(req.url());});
  page.on('pageerror',e=>report.errors.push(e.message));
  const down = k=>page.keyboard.down(k), up = k=>page.keyboard.up(k), hit = k=>page.keyboard.press(k);
  const shot = name=>page.locator('main').screenshot({path:path.join(snapshots,name+'.png')});
  const state = ()=>page.evaluate(()=>({x:foot.x,y:foot.y,near:nearest()?.id,panel:panel?.row?.id,
    confirm:panel?.confirm,style,lamp,choice,inn,blocked,frame:actor.frame.id,face:actor.frame.face,
    pose:actor.frame.state,view:lens.frame(foot),line:document.querySelector('#details').textContent}));
  const start = async()=>{
    await page.goto(pathToFileURL(entry).href);
    await page.waitForFunction(()=>ready,undefined,{timeout:7000});
    assert.equal((await state()).near,'gate');
  };
  await start();
  await shot('01-gate');
  await down('Shift'); await down('ArrowUp');
  await page.waitForFunction(()=>foot.y<480,undefined,{timeout:9000});
  await up('ArrowUp'); await up('Shift');
  await page.waitForFunction(()=>actor.frame.state==='idle');
  report.realtime = await state();
  assert.equal(report.realtime.x,720);
  assert.equal(report.realtime.view.top,Math.round(report.realtime.y)-180);
  // Hook the game's animation callback, leaving the browser scheduler available to Playwright.
  await page.addInitScript(()=>{
    const nativeRAF = window.requestAnimationFrame.bind(window);
    window.requestAnimationFrame = fn=>{
      if (fn.name!=='animate') return nativeRAF(fn);
      window.frameCallback=fn; return 1;
    };
    window.t = 1;
    window.step = (dt=20)=>{window.frameCallback(window.t+=dt);};
  });
  const reset = async()=>{ await start(); await page.evaluate(()=>window.step()); };
  const advance = n=>page.evaluate(n=>{for(let i=0;i<n;i++) window.step();},n);
  await reset();
  const pixels = ()=>page.evaluate(()=>canvas.toDataURL());
  const combos = new Set([await pixels()]);
  for (const key of ['q','e','q','e']) {await hit(key); combos.add(await pixels());}
  assert.equal(combos.size,4);
  await hit('q'); await hit('e'); await hit('m'); await shot('02-map'); await hit('Escape');
  await down('Shift'); await down('ArrowUp'); await advance(138);
  await up('Shift'); await up('ArrowUp'); await hit('Escape');
  await down('ArrowRight'); await advance(30);
  assert.equal((await state()).pose,'walk');
  await down('Shift'); await advance(30);
  assert.equal((await state()).pose,'run');
  await shot('08-run');
  await up('ArrowRight'); await down('ArrowLeft'); await advance(54);
  assert.equal((await state()).face,-1); assert.equal((await state()).style,3);
  await shot('09-turn');
  await up('ArrowLeft'); await up('Shift'); await advance(35);
  assert.equal((await state()).pose,'idle');
  const visit = async(id,confirm=false)=>{
    assert.equal((await state()).near,id,JSON.stringify(await state()));
    await hit('z'); const s=await state(); assert.equal(s.panel,id); assert.equal(s.confirm,confirm);
    report.actions.push({id,x:s.x,y:s.y,choice:s.choice,confirm,text:s.line});
  };
  const go = async(axis,target,run=true,wall=false)=>{
    const before = await state(),sign = Math.sign(target-before[axis]);
    if (Math.abs(target-before[axis])<.55) return;
    const key = axis==='x' ? (sign>0?'ArrowRight':'ArrowLeft') : (sign>0?'ArrowDown':'ArrowUp');
    if (run) await down('Shift');
    await down(key);
    const count = await page.evaluate(({axis,target,sign})=>{
      let n=0;
      while ((target-foot[axis])*sign>.5 && !blocked && n++<2200) {
        window.step();
        if (!walkable(foot.x,foot.y)) throw Error('Outside mask');
        const {left,top,px,py}=lens.frame(foot);
        if (left<0 || left>896 || top<0 || top>504 || left+px!==Math.round(foot.x) || top+py!==Math.round(foot.y)) throw Error('Camera');
      }
      return n;
    },{axis,target,sign});
    await up(key); if(run) await up('Shift');
    const after = await state();
    assert.equal(!!after.blocked,wall,JSON.stringify({axis,target,after}));
    assert.ok(count<2200);
    report.steps.push({key,run,count,x:after.x,y:after.y,wall});
    await hit('Escape');
  };
  const x=(...args)=>go('x',...args),y=(...args)=>go('y',...args);
  await reset(); await visit('gate'); await hit('z');
  await hit('q'); await hit('e');
  await y(466); await x(100,true,true);
  assert.ok((await state()).x>=210);
  await shot('03-broken');
  await visit('bridge',true); await hit('Escape');
  assert.equal((await state()).choice,'unselected');
  await visit('bridge',true); await hit('z'); assert.equal((await state()).choice,'bridge');
  await x(190,false); await shot('04-bridge'); await x(118);
  assert.equal((await state()).view.left,0);
  await x(720); await y(393); await x(635,false); await y(364,false);
  await visit('notice_board'); await hit('z');
  await y(393,false); await x(748,false); await y(218);
  await x(408); await visit('dojo'); await hit('z');
  await x(850); await visit('workshop'); await hit('z');
  await x(1052); await visit('storage'); await hit('z');
  await y(235,false); await x(1165); await y(320); await x(1304);
  await visit('clock'); await hit('z'); assert.equal((await state()).choice,'bridge');
  assert.equal((await state()).view.left,896);
  await y(418); await x(1250); await y(497,false);
  await x(1308,false); await y(530,false); await x(1344,false); await y(559,false); await x(1353,false);
  await visit('cracked_wall'); await shot('05-clue'); await hit('z');
  await hit('l'); await hit('l'); assert.equal((await state()).near,undefined); await hit('l');
  assert.equal((await state()).near,'cracked_wall');
  await x(1344,false); await y(530,false); await x(1308,false); await y(497,false);
  await x(1240,false); await y(604); await x(1100);
  await visit('inn'); await hit('z'); assert.equal((await state()).inn,true);
  await x(720); await y(728); await hit('l'); await hit('l'); await shot('06-lamps');
  await reset(); assert.equal((await state()).choice,'unselected');
  await y(393); await x(748,false); await y(218); await x(1052);
  await y(235,false); await x(1165); await y(320); await x(1304);
  await visit('clock',true); await hit('z'); assert.equal((await state()).choice,'clock'); await shot('07-clock');
  await x(1170); await y(228); await x(748); await y(466); await x(100,true,true);
  await visit('bridge'); await hit('z'); assert.equal((await state()).choice,'clock');
  assert.equal(new Set(report.actions.map(a=>a.id)).size,9);
  assert.deepEqual(report.external,[]); assert.deepEqual(report.errors,[]);
  fs.writeFileSync(path.join(__dirname,'checks.json'),JSON.stringify(report,null,2)+'\n');
  console.log('Edge offline:',report.steps.length,'legs,',report.actions.length,'Z actions, both choices and 4 outfits.');
}

(async()=>{
  const browser = await chromium.launch({channel:'msedge',args:['--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND']});
  try {await verify(browser);} finally {await browser.close();}
})().catch(e=>{console.error(e,report.errors);process.exitCode=1;});
