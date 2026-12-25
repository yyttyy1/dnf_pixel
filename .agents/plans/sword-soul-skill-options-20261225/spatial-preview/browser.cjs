'use strict';
const assert = require('node:assert/strict'), path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(require.resolve('playwright',{paths:[__dirname,
  path.join(require('node:os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node')]}));
const out=path.resolve(__dirname,'../../../tmp/sword-spatial-preview');
const url=pathToFileURL(path.resolve(__dirname,'index.html')).href;
const errors=[];
(async()=>{
  const browser=await chromium.launch({channel:'msedge',headless:true});
  try {
    for (const width of [970,340]) {
      const page=await browser.newPage({viewport:{width,height:900},offline:true});
      page.setDefaultTimeout(4000);
      page.on('pageerror',e=>errors.push(e.message));
      page.on('request',req=>{if(!req.url().startsWith('file:'))errors.push(req.url());});
      await page.goto(url);
      const set=(selector,n)=>page.locator('#'+selector).evaluate((el,value)=>{
        el.value=value;
        el.dispatchEvent(new Event('input',{bubbles:true}));
      },n);
      const profiles=await page.locator('#skill option').evaluateAll(rows=>rows.map(el=>el.value));
      assert.equal(profiles.length,12);
      for (const id of profiles) {
        await page.selectOption('#skill',id);
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
        assert.ok(await page.locator('#log .done').count()>0);
      }
      const result=()=>page.textContent('#result');
      await page.selectOption('#skill','ss_air_break_draw');
      assert.match(await result(),/本体.*1 次/);
      await set('target',210);
      assert.match(await result(),/波.*1 次/);
      await page.selectOption('#cut','at');
      assert.equal(await result(),'未接触');
      await page.selectOption('#cut','after');
      await set('time',1000);
      assert.match(await page.textContent('#state'),/波仍在飞行/);
      await page.click('#flip');
      assert.match(await page.textContent('#distance'),/波前 -173.5/);
      await page.screenshot({path:path.join(out,`wave-${width}.png`),fullPage:true});
      await set('wall',180);
      assert.equal(await result(),'墙外');
      await page.click('#retry');
      assert.equal(await page.locator('#log .done').count(),0);
      await page.click('#play');
      await page.waitForFunction(()=>Number(document.getElementById('time').value)>10);
      await page.click('#play');
      assert.equal(await page.textContent('#play'),'播放');
      await page.selectOption('#cut','none');
      await page.selectOption('#skill','ss_instant_slash');
      await set('wall',38);
      await page.locator('#log button').last().click();
      assert.equal(await page.textContent('#distance'),'脚点 -38 px');
      await page.close();
    }
  } finally { await browser.close(); }
  assert.deepEqual(errors,[]);
  console.log(JSON.stringify({widths:[970,340],errors}));
})().catch(err=>{console.error(err);process.exitCode=1;});
