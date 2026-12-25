'use strict';
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,
  path.join(require('node:os').homedir(),'.cache/codex-runtimes/codex-primary-runtime/dependencies/node')]}));
const {read,sha,manifest,fx}=require('./build.cjs');
const observe=require('./observe.cjs');
const tmp=path.resolve(__dirname,'../../../tmp/sword-cue-fix');
const output=path.join(tmp,'evidence.json');
const inputs=()=>Object.fromEntries([...Object.keys(manifest.inputsSHA256LF),'preview-bindings/bindings.json',
  ...['build.cjs','fx.js','sample-data.js','sample.html','check.cjs','observe.cjs'].map(n=>'cue-fix/'+n)]
  .map(file=>[file,sha(read(file))]));
async function run(){
  const before=inputs();
  const skills=JSON.parse(read('sword-soul-skill-preview/candidates.json')).candidates.filter(s=>s.phases);
  const browser=await chromium.launch({channel:'msedge',headless:true,args:['--mute-audio']});
  try{
    const page=await browser.newPage({offline:true,reducedMotion:'reduce'});
    const requests=[],errors=[],runs=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('request',r=>requests.push(r.url().split('/').at(-1)));
    await page.goto(pathToFileURL(path.join(__dirname,'sample.html')).href);
    const screenshots=[];
    fs.mkdirSync(tmp,{recursive:true});
    for(let i=0;i<5;i++){
      await page.selectOption('select',{index:i});
      await page.waitForFunction(n=>document.querySelector('#tag').textContent.includes(n+' ms'),[309,309,846,897,181][i],{timeout:5000});
      const image=await page.locator('#stage canvas').screenshot({path:path.join(tmp,'case'+i+'.png')});
      screenshots.push(sha(image));
    }
    assert.equal(new Set(screenshots).size,5);
    await page.getByRole('button',{name:'开关声音'}).click();
    assert(await page.evaluate(()=>player.getState().playing&&player.getState().sound));
    await page.getByRole('button',{name:'开关特效'}).click();
    assert(await page.evaluate(()=>!player.getState().effects&&player.getState().sound));
    await page.evaluate(()=>{player.destroy();window.revised=SwordFX;});
    await page.addScriptTag({content:read('fx-runtime/fx.js')});
    await page.evaluate(input=>{
      window.baseline=SwordFX;window.SwordFX=revised;window.full=SwordBindings(input);
    },manifest);
    for(const skill of skills)runs.push(await page.evaluate(observe,{skill,record:manifest.skills[skill.id]}));
    const all=runs.flatMap(r=>r.measurements),ticks=runs.flatMap(r=>r.report);
    const summary={skills:runs.length,sfx:all.filter(e=>e.type==='sfx').length,vfx:all.filter(e=>e.type==='vfx').length,
      sharedFixed:all.filter(e=>e.was==='shared-hitbox').length,keywordFixed:all.filter(e=>e.was==='keyword').length,
      ticks:ticks.length,combined:ticks.filter(t=>t.events.length>1).length,retries:runs.reduce((sum,r)=>sum+r.retries,0)};
    assert.deepEqual(summary,{skills:30,sfx:45,vfx:40,sharedFixed:60,keywordFixed:15,ticks:85,combined:32,retries:150});
    const groups=Object.groupBy(ticks.filter(t=>t.events.length>1),t=>t.events.toSorted().join('+'));
    assert.deepEqual(Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,v.length])),{
      'hitbox+sfx+vfx':28,'hitbox+projectile+sfx+vfx':1,'hitbox+vfx':2,'lunge+sfx':1});
    assert.equal(sha(fx),before['cue-fix/fx.js']);
    assert.deepEqual(errors,[]);
    assert.deepEqual(requests.sort(),['bind.js','fx.js','runtime.js','sample-data.js','sample.html']);
    assert.deepEqual(before,inputs(),'sources changed');
    const evidence={browser:browser.version(),inputs:before,summary,screenshots,requests,errors,runs};
    fs.writeFileSync(output,JSON.stringify(evidence,null,2)+'\n');
    assert.deepEqual(JSON.parse(fs.readFileSync(output,'utf8')),evidence);
    console.log('PASS cues / offline preview',summary);
  }finally{await browser.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1;});
