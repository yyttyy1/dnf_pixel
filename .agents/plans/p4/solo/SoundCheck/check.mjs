// node .agents/plans/p4/solo/SoundCheck/check.mjs
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync, existsSync, readdirSync, statSync } from 'node:fs';
import { join, resolve, basename } from 'node:path';
import { pathToFileURL } from 'node:url';
import { setTimeout as delay } from 'node:timers/promises';
import assert from 'node:assert/strict';
import { runBrowser, until } from './browser.mjs';
import { auditCatalog } from './audit.mjs';
import { digest } from './wave.mjs';

const root = resolve(import.meta.dirname, '../../../../..');
const desk = join(root, process.argv.includes('--preview') ? '.agents/tmp/p4-sounddesk/preview' : 'Builds/暮铃镇-视听选稿台');
const base = pathToFileURL(join(desk, 'index.html')).href;
const scratch = join(root, '.agents/tmp/p4-soundcheck');
mkdirSync(scratch,{recursive:true});
const out = mkdtempSync(join(scratch, 'qa-'));
const report = { base, started:new Date().toISOString(), failures:[], review:[], playbacks:[], previews:[] };
const signatures = () => Object.fromEntries(readdirSync(desk,{recursive:true}).sort()
  .filter(name=>statSync(join(desk,name)).isFile()).map(name=>[name.replaceAll('\\','/'),digest(readFileSync(join(desk,name)))]));
console.log(out);

function compare(previous) {
  assert(/^qa-[a-z0-9_-]{6}$/i.test(previous),'expected a local qa-XXXXXX directory');
  const prior = JSON.parse(readFileSync(join(scratch,previous,'report.json'),'utf8'));
  assert(prior.ok && prior.playbacks.length===102 && prior.restored===35 && prior.playbacks.filter(e=>e.loopAt>0).length===36,'incomplete baseline');
  const changed=Object.keys(report.files).filter(name=>prior.files[name] && prior.files[name]!==report.files[name]);
  const added=Object.keys(report.files).filter(name=>!prior.files[name]);
  const removed=Object.keys(prior.files).filter(name=>!report.files[name]);
  const same=Object.keys(prior.files).length-changed.length-removed.length;
  const townOnly=changed.every(n=>/^assets\/south-[abc]\.png$/.test(n)) &&
    removed.every(n=>n==='comparison.html') && added.every(n=>/\.txt$|\.md$/i.test(n));
  return {previous, same, changed, added, removed, townOnly, baseline:digest(JSON.stringify(prior.files))};
}

async function verify({ call, evaluate, click, capture, navigate }) {
  const viewport = (width,height) => call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor:1, mobile:false });
  const esc = async () => {
    for (const type of ['keyDown','keyUp']) await call('Input.dispatchKeyEvent', { type, key:'Escape', code:'Escape', windowsVirtualKeyCode:27 });
  };
  const ready = () => until('file:// catalog', () => evaluate(url=>location.href===url && document.readyState==='complete' && !!window.catalog?.items, base));
  await viewport(1366,768);
  await call('Page.addScriptToEvaluateOnNewDocument', { source:`
    window.qaMedia=[];
    for (const type of ['playing','ended','error']) document.addEventListener(type, e=>{
      const a=e.target;
      if (a instanceof HTMLMediaElement) window.qaMedia.push({ id:a.id, type, src:a.currentSrc, loop:a.loop,
        time:a.currentTime, seconds:a.duration, muted:a.muted, volume:a.volume, error:a.error?.message });
    },true);` });
  await navigate(base);
  await ready();
  await capture('desk');
  const items = await evaluate(()=>window.catalog.items);
  const townOnly = report.diff?.townOnly;
  if (!townOnly) {
    auditCatalog(base, items, report);
    console.log('Local WAVs:',report.waves.length, 'unique:',report.uniquePcm);
  } else {
    assert.equal(items.length,35);
    assert.equal(new Set('abc'.split('').map(letter=>report.files[`assets/south-${letter}.png`]).filter(Boolean)).size,3,'three distinct town images');
  }
  const readPicks = () => evaluate(()=>JSON.parse(localStorage.getItem('dusk.desk.picks.v1')));
  assert.equal(await readPicks(),null,'profile must start empty');
  await click('[data-pick="b"]');
  assert.equal((await readPicks())[items[0].id],'b','pick B');
  await click('[data-pick="c"]');
  assert.equal((await readPicks())[items[0].id],'c','change B→C');
  await click('[data-pick="c"]');
  assert.deepEqual(await readPicks(),{},'unpick C');

  const media = id => evaluate(key=>{
    const a=document.getElementById(key);
    return { paused:a.paused, time:a.currentTime, volume:a.volume, src:a.currentSrc, loop:a.loop, ended:a.ended };
  },id);
  const stopped = async () => {
    await click('#stop');
    await until('both audio elements stopped', async ()=>(await media('music')).paused && (await media('foley')).paused);
  };
  const picture = async (selector, src) => {
    const url = new URL(src,base).href;
    const dims = await until(`${selector} decoded ${src}`,()=>evaluate((sel,expected)=>{
      const el=document.querySelector(sel);
      if (el.currentSrc===expected && el.complete && el.naturalWidth>0 && el.getClientRects().length) return [el.naturalWidth, el.naturalHeight];
    },selector,url));
    report.previews.push({selector,src,dims});
  };
  const picks = {};
  let currentGroup = '';
  for (const [index,item] of items.entries()) {
    const {group,id,versions} = item;
    if (townOnly && group!=='town') continue;
    if (currentGroup!==group) {
      await click(`[data-group="${group}"]`);
      currentGroup=group;
    }
    if (group!=='town') {
      await click(`[data-item="${id}"]`);
      await picture('#art',item.art);
    }
    for (const v of versions) {
      const key = `${group}/${id}/${v.id}`;
      const expected = new URL(v.src,base).href;
      const before = await evaluate(()=>window.qaMedia.length);
      await click(`[data-play="${v.id}"]`);
      if (group==='town') {
        await picture('#preview',v.src);
        await click('#zoom');
        await picture('#fullImage',v.src);
        await capture(`town-${v.id}`);
        await esc();
        await until('close picture',()=>evaluate(()=>!document.querySelector('#fullImage').getClientRects().length));
        continue;
      }
      const player = group==='music' ? 'music' : 'foley';
      const event = await until(`play ${key}`,()=>evaluate((n,src,which)=>
        window.qaMedia.slice(n).find(e=>e.id===which && e.type==='playing' && e.src===src),before,expected,player));
      assert.equal(event.loop, group==='music', `${key} unexpected loop setting`);
      assert(!event.muted && event.volume>0 && event.seconds>0, `inaudible ${key}`);
      assert(Math.abs(event.seconds-v.duration)<.1,`duration ${key}`);
      const record = { key,...event };
      report.playbacks.push(record);
      if (group==='music') {
        // Move to the tail using the native element, then let the browser itself wrap.
        await evaluate(()=>{ const m=document.getElementById('music'); m.currentTime=m.duration-.16; });
        record.loopAt = await until(`wrap ${key}`,async()=>{
          const m=await media('music');
          return !m.paused && m.src===expected && m.time>0 && m.time<1.5 && m.time;
        });
      } else if (v.id==='c' && ['swing','walk','hover'].includes(id)) {
        record.ended = await until(`natural stop ${key}`,async()=>(await media('foley')).ended);
      }
    }
    picks[id] = 'abc'[index%3];
    await click(`[data-pick="${picks[id]}"]`);
    console.log(group,id,'ABC');
  }
  if (townOnly) {
    assert.equal(report.previews.length,6,'three decoded previews and full images');
    assert.deepEqual(await readPicks(),picks,'town selection');
    report.checkedTown = true;
    return;
  }
  assert.equal(report.playbacks.length,102);
  report.mediaErrors = await evaluate(()=>window.qaMedia.filter(e=>e.type==='error'));
  assert.deepEqual(report.mediaErrors,[]);
  assert.deepEqual(await readPicks(),picks,'selection storage');
  await click('[data-group="music"]');
  await click('[data-item="town"]');
  await click('[data-play="a"]');
  await until('music progress',async()=>(await media('music')).time>.25);
  await click('#musicVolume',.7);
  await click('#foleyVolume',.35);
  const levels = report.volume = {music:(await media('music')).volume, foley:(await media('foley')).volume};
  assert(levels.music>.55 && levels.music<.85 && levels.foley>.2 && levels.foley<.5,'gain controls');
  await click('#pause');
  const paused=await media('music');
  await delay(160);
  assert(paused.paused && Math.abs((await media('music')).time-paused.time)<.03,'pause');
  await click('#seek',.25);
  const seek=(await media('music')).time;
  assert(seek>1,'seek');
  await click('#pause');
  await until('resume',async()=>(await media('music')).time>seek+.05);
  const beforeSwitch=await media('music');
  await click('[data-play="b"]');
  const target = items.find(i=>i.id==='town').versions.find(v=>v.id==='b');
  const switched = await until('preserve time on A→B',async()=>{
    const m=await media('music');
    return !m.paused && m.src===new URL(target.src,base).href && Math.abs(m.time-(beforeSwitch.time%target.duration))<1 && m;
  });
  report.switch={ beforeSwitch,switched };
  await click('#replay');
  await until('replay from start',async()=>{ const m=await media('music'); return !m.paused && m.time<1; });
  await click('[data-group="action"]');
  await click('[data-item="clear"]');
  await click('[data-play="a"]');
  await until('music and effect overlap',async()=>!(await media('music')).paused && !(await media('foley')).paused);
  await capture('mix');
  await stopped();
  report.afterStop = { music:await media('music'),foley:await media('foley') };
  assert(report.afterStop.music.time<.03 && report.afterStop.foley.time<.03,'stop should rewind both');
  assert.deepEqual(await readPicks(),picks,'auditions must not overwrite picks');
  report.mediaErrors = await evaluate(()=>window.qaMedia.filter(e=>e.type==='error'));
  assert.deepEqual(report.mediaErrors,[]);
  await click('#list');
  await click('#note');
  const note='试听备注：青石路与木路。';
  await call('Input.insertText',{text:note});
  const summary=await until('note in summary',async()=>{const s=await evaluate(()=>document.querySelector('#summary').value);return s.includes(note) && s;});
  for(const item of items) {
    const chosen=item.versions.find(v=>v.id===picks[item.id]);
    const named=chosen.song ? `《${chosen.song}》` : '';
    assert(summary.split('\n').includes(`${item.title}：${chosen.id.toUpperCase()} · ${chosen.label}${named}`),`summary ${item.title} ${chosen.label}`);
  }
  await capture('summary');
  await click('#export');
  const file=await until('download complete',()=>report.downloads.find(x=>x.state==='completed'));
  assert.equal(file.name,basename(file.name));
  assert(/\.txt$/i.test(file.name));
  const downloaded=join(out,file.name);
  await until('download on disk',()=>existsSync(downloaded));
  const bytes=readFileSync(downloaded);
  assert.equal(bytes.subarray(0,3).toString('hex'),'efbbbf','UTF-8 BOM');
  assert.equal(new TextDecoder('utf-8',{fatal:true}).decode(bytes).replaceAll('\r\n','\n').trim(),summary.trim(),'download vs preview');
  report.exported={name:file.name, sha256:digest(bytes), picks};
  await esc();
  await navigate();
  await ready();
  assert.deepEqual(await readPicks(),picks,'picks after reload');
  await click('#list');
  const restored=await evaluate(()=>document.querySelector('#summary').value);
  assert.equal(restored,summary,'restored picks and note');
  report.restored = Object.keys(picks).length;
}

try {
  report.files = signatures();
  report.fileListHash = digest(JSON.stringify(report.files));
  if (process.argv.includes('--compare')) {
    report.diff = compare(process.argv[process.argv.indexOf('--compare')+1]);
    console.log(report.diff);
  }
  await runBrowser(out, report, verify);
  assert.deepEqual(signatures(),report.files,'desk changed during test');
} catch (e) { report.failures.push(e.stack); }
if (report.browserErrors?.length) report.failures.push(...report.browserErrors);
report.ok = !report.failures.length;
report.finished = new Date().toISOString();
writeFileSync(join(out,'report.json'),JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({ passed:report.ok, played:report.playbacks.length, previews:report.previews.length, review:report.review.length, failures:report.failures },null,2));
if (!report.ok) process.exitCode=1;
