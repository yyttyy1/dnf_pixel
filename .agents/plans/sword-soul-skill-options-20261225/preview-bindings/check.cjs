'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {createHash} = require('node:crypto');
const {chromium} = require(require.resolve('playwright', {paths:[__dirname,
  path.join(require('node:os').homedir(), '.cache/codex-runtimes/codex-primary-runtime/dependencies/node')]}));
const {sample, errors} = require('./observe.cjs');
const plan = path.dirname(__dirname);
const tmp = path.resolve(plan, '../../tmp/sword-preview-bindings');
const json = file => JSON.parse(fs.readFileSync(file, 'utf8'));
const preview = 'sword-soul-skill-preview/';
const files = {bridge:'event-bridge/report.json', motion:'motion-runtime/motion.json',
  runtime:'motion-runtime/runtime.js', fx:'fx-runtime/fx.js', preview:preview+'index.html',
  candidates:preview+'candidates.json', adapter:'preview-bindings/bind.js'};
const read = () => Object.fromEntries(Object.entries(files).map(([k,v]) =>
  [k,fs.readFileSync(path.join(plan,v),'utf8').replaceAll('\r\n','\n')]));
const data = read();
const sha = text => createHash('sha256').update(text).digest('hex');
const hashes = inputs => Object.fromEntries(Object.entries(inputs).map(([k,v]) => [files[k],sha(v)]));
const motion = JSON.parse(data.motion), bridge = JSON.parse(data.bridge);
const source = JSON.parse(data.candidates);
const active = source.candidates.filter(s => s.phases);
const atlas = JSON.parse(data.runtime.match(/const \{tracks,cells,png\}=(.*);/)[1]);
const styles = Object.fromEntries([...data.fx.matchAll(/(\w+):\s*\['(\w+)','(\w+)',(\d+),(\d+)\]/g)]
  .map(([,name,shape,palette,hz,ms]) => ['ss_'+name, {shape,palette,hz:+hz,ms:+ms}]));
const key = e => `${e.segmentIndex}:${e.index}`;
const isAV = e => e.type === 'sfx' || e.type === 'vfx';
const schedule = (skill,e) => {
  const p = skill.phases[e.segmentIndex-1];
  return +(p.startMs + e.at*p.durationMs).toFixed(5);
};

// Native routing labels are predictions, checked by counterfactual renders in observe.cjs.
// An explicit key in the comparison payload does NOT imply a native per-key resource.
function route(skill, e, ms) {
  const style = styles[skill.id];
  const at = skill.events.filter(other => Math.round(schedule(skill,other)) === ms);
  const cue = at.map(i => `${key(i)}:${i.type}`);
  const swing = at.some(i => i.type === 'hitbox');
  const ordinal = new Set(skill.events.filter(i => i.type === 'hitbox')
    .map(i => Math.round(schedule(skill,i))).filter(t => t < ms)).size;
  const info = {cue, entry:e.type === 'sfx' ? 'SwordFX.draw → soundBuffer → AudioBufferSourceNode.start'
    : 'SwordFX.draw → paint → CanvasRenderingContext2D.fillRect'};
  if (e.type === 'sfx') {
    if (e.ref === 'steel_ready') return {...info, route:'exact', kind:'metal', spanMs:206};
    if (/windup|prepare/.test(e.ref)) return {...info, route:'keyword', kind:'windup', spanMs:104};
    assert(swing, `no reference or companion cue for ${e.ref}`);
    return {...info, route:'shared-hitbox', kind:'swing', ordinal, spanMs:style.ms};
  }
  if (swing) {
    const life = style.shape === 'breaker' ? 300 : style.shape === 'shuttle' && ordinal < 5 ? 140 : 207;
    return {...info, route:'shared-hitbox', kind:style.shape, ordinal,
      spanMs:Math.min(skill.totalMs-ms,life), anchor:'current pose + target markers'};
  }
  const anchor = {field_boundary:'x,ground',dusk_crescent:'x,y',cross_joint:'x,y',silver_arc:'x,y',
    grip_release:'x,y',echo:'x,y',rain_marks:'targetX,ground',cross_mark:'targetX,targetY-58',
    converge:'targetX,targetY-58'}[e.ref];
  assert(anchor, `no detail brush for ${e.ref}`);
  const conditional = e.ref === 'grip_release';
  return {...info,route:conditional?'exact-on-hit':'exact',kind:e.ref,anchor,
    spanMs:Math.min(skill.totalMs-ms, e.ref === 'field_boundary' ? Infinity : 165)};
}

function describe(s) {
  const id = s.id, logged = bridge.skills[id], track = motion.groups.find(g=>g.group_id===id);
  assert.equal(logged.sourceId,s.sourceId,id);
  assert.equal(track.awakening,false,id);
  assert.deepEqual(track.states,s.phases,id);
  assert.equal(track.total_ms,s.totalMs,id);
  assert.deepEqual(track.events,s.events.map(e=>({ms:schedule(s,e),...e})),id);
  assert.equal(logged.events.length,s.events.length,id);
  assert.equal(new Set(s.events.map(key)).size,s.events.length,id);
  assert.equal(track.contacts.length,atlas.tracks[id].length,id);
  const segments = s.phases.map((p,i)=>{
    const {anim,startMs,durationMs} = p;
    const end = startMs+durationMs;
    assert(anim && durationMs>0 && end===(s.phases[i+1]?.startMs ?? s.totalMs),id);
    const poses = track.contacts.filter(([ms,hold])=>ms+hold>startMs &&
      (ms<end || ms===s.totalMs)).map(([ms,,pose])=>[ms,pose]);
    assert(poses.length && poses[0][0]<=startMs,anim);
    return {segmentIndex:i+1,id:p.id,anim,startMs,durationMs,poses};
  });
  const events = s.events.map(e=>{
    const ref = logged.events.find(r=>key(r)===key(e));
    const ms = schedule(s,e), previewMs = Math.round(ms);
    assert.equal(e.active,true,id);
    assert.equal(ref.type,e.type,id);
    assert.equal(ref.ref,e.ref??null,id);
    assert(Math.abs(ref.activeMs-ms)<0.0001 && ref.contactMs>=ref.activeMs,id);
    const {segmentIndex,index,type,activeMs,contactMs} = ref;
    const record = {segmentIndex,index,type,ref:ref.ref,at:e.at,activeMs,contactMs,previewMs};
    return isAV(e) ? {...record,...route(s,e,previewMs)} : record;
  });
  return {name:s.name,sourceId:s.sourceId,totalMs:s.totalMs,track:id,style:styles[id],segments,events};
}

function manifest() {
  const ids=active.map(s=>s.id).sort();
  assert.equal(ids.length,30);
  assert.equal(source.candidates.length,52);
  assert.equal(source.excluded.length,3);
  assert.deepEqual(motion.groups.map(g=>g.group_id).sort(),ids);
  for (const records of [bridge.skills,styles,atlas.tracks]) assert.deepEqual(Object.keys(records).sort(),ids);
  assert([sha(data.candidates),sha(data.candidates.replaceAll('\n','\r\n'))].includes(motion.source_sha256));
  for(const code of [data.fx,data.runtime])assert(data.preview.includes('<script>'+code+'</script>'),'inline runtime mismatch');
  const skills=Object.fromEntries(active.map(s=>[s.id,describe(s)]));
  const events=Object.values(skills).flatMap(s=>s.events);
  const counters=list=>Object.fromEntries([...new Set(list)].sort().map(v=>[v,list.filter(t=>t===v).length]));
  const summary={skills:ids.length,segments:active.flatMap(s=>s.phases).length,
    contacts:motion.groups.flatMap(g=>g.contacts).length,events:events.length,
    sfx:counters(events.filter(e=>e.type==='sfx').map(e=>e.route)),
    vfx:counters(events.filter(e=>e.type==='vfx').map(e=>e.route))};
  assert.equal(summary.segments,114);assert.equal(summary.contacts,452);
  assert.equal(summary.events,147);assert.equal(events.filter(isAV).length,85);
  assert.deepEqual(counters(events.map(e=>e.type)),{hitbox:47,sfx:45,vfx:40,lunge:13,projectile:2});
  return {schema:'preview-bindings-v1',inputsSHA256LF:hashes(data),summary,
    motion:'SwordPreview.mount → getState → drawImage; track=id, poses=[keyMs,atlasCell], anim=checked alias',
    fx:'SwordFX.create({id,skill}); shared-hitbox = fallback, keyword = generic windup, exact-on-hit = confirmed Hit only',
    time:'activeMs/contactMs from bridge; previewMs rounded without hitstop; spanMs nominal (voice may be stopped early)',
    skills};
}

async function run() {
  const expected=manifest();
  const file=path.join(__dirname,'bindings.json');
  const write=process.argv[2]==='--write';
  const registry=write ? expected : json(file);
  assert.deepEqual(registry,expected,'binding manifest drift; review inputs before --write');
  const url=pathToFileURL(path.join(plan,files.preview)).href;
  const browser=await chromium.launch({channel:'msedge',headless:true,args:['--mute-audio']});
  try {
    const page=await browser.newPage({offline:true,reducedMotion:'reduce'});
    const faults=[],requests=[];
    page.on('pageerror',e=>faults.push(e.message));
    page.on('request',r=>{if(r.url()!==url)requests.push(r.url());});
    await page.goto(url);
    await page.locator('#stage0[data-ready]').waitFor({timeout:8000});
    assert.deepEqual(await page.evaluate(()=>JSON.parse(document.getElementById('payload').textContent)),source);
    await page.addScriptTag({content:data.adapter});
    await page.evaluate(m=>{window.reviewed=window.SwordBindings(m);},registry);
    const negatives=await page.evaluate(errors,{skill:active[0],brokenAtlas:data.runtime.replace(atlas.png,'AAAA')});
    assert.equal(negatives.brokenAtlas,'EncodingError');
    for (const k of ['nativeUnknownIdSilent','nativeFXDisabled','deviceFailureSilent'])assert.equal(negatives[k],true,k);
    for (const k of ['unknownId','missingFX','missingMotion'])assert.match(negatives[k],/^Missing or mismatched preview binding:/);
    assert.match(negatives.missingTrack,/ss_missing/);
    const runs=[];
    for(const skill of active){
      const record=registry.skills[skill.id], {contacts}=motion.groups.find(g=>g.group_id===skill.id);
      const run=await page.evaluate(sample,{skill,record,contacts,cells:atlas.cells});
      assert.equal(run.measurements.length,record.events.filter(isAV).length);
      assert.equal(new Set(run.frames.map(f=>f[1])).size,record.segments.length);
      runs.push(run);
    }
    assert.deepEqual(faults,[]);assert.deepEqual(requests,[]);
    assert.deepEqual(hashes(read()),registry.inputsSHA256LF,'inputs changed during playback');
    const evidence={browser:browser.version(),summary:registry.summary,inputs:registry.inputsSHA256LF,
      negatives,requests,faults,runs};
    fs.mkdirSync(tmp,{recursive:true});
    fs.writeFileSync(path.join(tmp,'evidence.json'),JSON.stringify(evidence,null,2)+'\n');
    if(write)fs.writeFileSync(file,JSON.stringify(expected,null,2)+'\n');
    assert.deepEqual(json(file),expected);
    console.log('PASS isolated renderer observations (shared effects are not direct refs):',registry.summary);
  } finally {await browser.close();}
}
run().catch(e=>{console.error(e);process.exitCode=1;});
