'use strict';
const fs = require('node:fs'), vm = require('node:vm'), assert = require('node:assert/strict');
const path = require('node:path');
const SpatialReplay = require('./space.js');
const data = JSON.parse(fs.readFileSync(0,'utf8'));
const profiles = data.profiles;
const get = name => profiles.find(p=>p.id==='ss_'+name);
const coords = [-36,-1,0,4,16,32,44,66,88,88.01,89,104,116,144,164,195,210,268,269];
const targets = facing => coords.map(x=>({id:`p${x}`,x:facing*x}));
const snapshot = r => ({foot:r.x, probes:r.probes, contacts:r.contacts});
const close = (a,b) => assert.ok(Math.abs(a-b)<1e-7, `${a} vs ${b}`);
const traces = [], summary = {profiles:profiles.length, lunge:0, projectile:0, observedNativeBoxes:0,
  externalDistances:0, mirroredPairs:0, stepComparisons:0, interruptions:0, retries:0, legacyCComparisons:0};
const unbound = {externalDistances:[], externalWave:[], visualFootDifferences:[],
  common:['production movement curves, hit volumes, wall and depth policy',
          'detached wave entity, wall clipping and lifetime policy in game',
          'input branches, landing or immunity gates and actual result routing']};
const samples = {};
function probe(name, x, {depth=0, cut, wall=320, end=1600, facing=1}={}) {
  // Duplicate broad-phase entries for one target and another distinct, overlapping target.
  const points = ['one','one','two'].map(id=>({id,x:x*facing,depth}));
  const r = new SpatialReplay(data,get(name),{facing,left:-wall,right:wall,targets:points});
  if (cut!==undefined) r.advance(cut,true);
  r.advance(end);
  const grouped = id => r.contacts.filter(c=>c.target===id).map(({slot,ms})=>[slot,ms]);
  assert.deepEqual(grouped('one'),grouped('two'));
  return grouped('one');
}
const waveCases = [
  ['air_break_draw',-1,{},[]], ['air_break_draw',0,{},[['4/2',829]]],
  ['air_break_draw',88,{},[['4/2',829]]], ['air_break_draw',89,{},[['4/1',831]]],
  ['air_break_draw',268,{depth:18},[['4/1',1189]]], ['air_break_draw',269,{},[]],
  ['air_break_draw',210,{depth:-19},[]], ['air_break_draw',210,{cut:829},[]],
  ['air_break_draw',210,{cut:830},[['4/1',1073]]], ['air_break_draw',210,{wall:209},[]],
  ['air_break_draw',210,{wall:210},[['4/1',1073]]], ['air_break_draw',89,{wall:72},[]],
  ['ground_wave',0,{},[]], ['ground_wave',3,{cut:178},[]], ['ground_wave',3,{cut:179},[['2/1',186]]],
  ['ground_wave',195,{},[['2/1',698]]], ['ground_wave',196,{},[]], ['ground_wave',24,{wall:23},[]],
  ['ground_wave',24,{wall:24},[['2/1',242]]], ['ground_wave',24,{depth:19},[]]
];
for (const p of profiles) {
  const moves = p.events.filter(e=>e.kind==='lunge');
  const requests = p.events.filter(e=>e.kind!=='hitbox');
  const total = moves.reduce((v,e)=>v+e.dx,0);
  const native = p.events.length-requests.length;
  summary.observedNativeBoxes += native;
  for (const e of requests) {
    summary[e.kind]++;
    if (e.source==='EXTERNAL_TEST_ONLY') {
      const list = e.kind==='lunge' ? unbound.externalDistances : unbound.externalWave;
      list.push(`${p.id}/${e.slot}`);
    }
  }
  if (total!==p.visualFootDelta) unbound.visualFootDifferences.push({id:p.id,geometryPx:total,
    visualPx:p.visualFootDelta,source:moves[0].source});
  samples[p.id] = {name:p.name, native, total, requests};
  for (const bound of [320,38,9,0]) {
    const pair = [];
    for (const facing of [1,-1]) {
      // Leave the opposite wall distant. A backward motion must clamp to the rear wall.
      const sign = facing*(Math.sign(total)||1);
      const opts = {facing,left:sign<0?-bound:-320,right:sign>0?bound:320,targets:targets(facing)};
      const r = new SpatialReplay(data,p,opts).advance(1600);
      close(r.x, sign*Math.min(bound,Math.abs(total)));
      assert.equal(r.delivered.size,p.events.length);
      assert.equal(r.probes.length,native);
      assert.equal(r.wave,null);
      assert.equal(r.motion,null);
      for (const e of p.events) assert.equal(r.deliver(e,r.cast),false);
      pair.push(r);
      for (const step of [1,1000/120,137]) {
        const stepped = new SpatialReplay(data,p,opts);
        for (let i=0;i*step<1600;i++) {
          stepped.advance(i*step);
          assert.ok(stepped.x>=opts.left && stepped.x<=opts.right);
          if (stepped.wave) assert.ok(stepped.wave.x>=opts.left && stepped.wave.x<=opts.right);
        }
        assert.deepEqual(snapshot(stepped.advance(1600)),snapshot(r));
        summary.stepComparisons++;
      }
      traces.push({id:p.id,facing,bound,...snapshot(r)});
    }
    const [right,left] = pair;
    assert.deepEqual(right.contacts,left.contacts);
    for (const [i,h] of right.probes.entries()) {
      close(h.footX,-left.probes[i].footX);
      close(h.center,-left.probes[i].center);
    }
    summary.mirroredPairs++;
    if (bound===320) samples[p.id].bodyProbeFeet = right.probes.map(h=>Number(h.footX.toFixed(4)));
  }
  for (const e of requests) {
    const opts = {targets:targets(1)};
    const at = e.ms;
    const midpoint = e.kind==='lunge' ? (at+e.endMs)/2 : at+e.lifetimeMs/2;
    for (const cut of [Math.max(0,at-.01),at,midpoint]) {
      const r = new SpatialReplay(data,p,opts).advance(cut,true);
      assert.equal(r.delivered.has(e.slot),cut>at);
      assert.equal(r.deliver(e,r.cast),false);
      const frozen = r.x, oldCast = r.cast;
      const boxes = r.probes.length;
      r.advance(1600);
      assert.equal(r.probes.length,boxes);
      assert.equal(r.x,frozen);
      assert.equal(r.motion,null);
      assert.equal(r.wave,null);
      summary.interruptions++;
      r.retry();
      r.advance(midpoint);
      assert.ok(r.wave || r.motion);
      r.retry();
      assert.equal(r.cast,oldCast+2);
      assert.equal(r.deliver(e,oldCast+1),false);
      assert.equal(r.seen.size+r.delivered.size+r.contacts.length+r.probes.length,0);
      assert.equal(r.x,0);
      assert.equal(r.motion,null);
      assert.equal(r.wave,null);
      assert.deepEqual(snapshot(r.advance(1600)),snapshot(new SpatialReplay(data,p,opts).advance(1600)));
      summary.retries++;
    }
  }
}

for (const facing of [1,-1]) {
  for (const [id,x,opts,expected] of waveCases)
    assert.deepEqual(probe(id,x,{...opts,facing}),expected,`${id} x=${x}`);
  // A stationary target crosses two adjacent hitboxes, not all three.
  assert.deepEqual(probe('triple_slash',66,{facing}).map(([slot])=>slot),['1/2','2/2']);
  assert.deepEqual(probe('triple_slash',90,{facing}).map(([slot])=>slot),['2/2','3/2']);
  assert.equal(probe('dragon_dash',144,{facing}).length,1);
  assert.equal(probe('dragon_dash',146,{facing}).length,2);
  const target = {id:'moving',x:88*facing};
  const r = new SpatialReplay(data,get('air_break_draw'),{facing,targets:[target]}).advance(829);
  assert.equal(r.contacts.length,1);
  target.x = 210*facing;
  assert.equal(r.advance(1200).contacts.length,1);
  assert.equal(r.contacts[0].kind,'hitbox');
}
summary.waveBoundaryCases = waveCases.length*2;

// Independently inspect C's original replay in its shared domain: static targets inside the wall.
const legacy = vm.createContext({});
for (const file of ['options.js','replay.js'])
  vm.runInContext(fs.readFileSync(path.join(__dirname,'../batch-high',file),'utf8'),legacy);
const {options,inspect} = vm.runInContext('({options,inspect})',legacy);
for (const p of profiles.filter(p=>p.batch==='C')) {
  const old = options.find(v=>v.rule.skillId===p.id.replace(/^ss_/,'swordsman_'));
  for (const limit of [38,320]) for (const target of coords.filter(x=>x<=limit)) {
    for (const depth of [0,18,19]) for (const cut of [0,160,240,829,830,Infinity]) {
      const r = new SpatialReplay(data,p,{left:-320,right:limit,targets:[{x:target,id:'t',depth}]});
      if (cut!==Infinity) r.advance(cut,true);
      r.advance(1600);
      const expected = inspect(old,1600,{target,limit,depth,cut});
      const tag = `${p.id} ${target} ${limit} ${depth} ${cut}`;
      assert.equal(r.contacts.length,expected.contacts,tag);
      close(r.x,expected.actor.x);
      expected.events.filter(e=>e.hit).forEach((c,i)=>close(c.at,r.contacts[i].ms));
      summary.legacyCComparisons++;
    }
  }
}
summary.externalDistances = unbound.externalDistances.length;
assert.equal(summary.lunge,13);
assert.equal(summary.projectile,2);
assert.equal(summary.externalDistances,5);
assert.equal(summary.observedNativeBoxes,16);
fs.writeFileSync(path.resolve(__dirname,'../../../tmp/sword-spatial-preview/traces.json'),JSON.stringify(traces,null,2)+'\n');
console.log(JSON.stringify({scope:'Active-ms geometry only. No damage, hitstop, skills or entity registration.',
  bridge:data.bridge,summary,unbound,samples,waveCases}));
