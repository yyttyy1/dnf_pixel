import { readdirSync, readFileSync, realpathSync, statSync } from 'node:fs';
import { sep, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { inspectWave, digest } from './wave.mjs';

const inventory = {
  music:'town quay field1 field2 field3 field4 boss finale echo mist festival home',
  action:'swing hit hurt combo enemy death clear', steps:'walk run wood dirt',
  ui:'hover confirm cancel error open tab buy equip quest mail save', town:'south'
};
export function auditCatalog(base, items, report) {
  assert(Array.isArray(items), 'catalog.items is not an array');
  const root = realpathSync(fileURLToPath(new URL('.',base)));
  const fail = msg => report.failures.push(msg);
  const sizes = report.groups = {};
  const ids = new Set(), sources = new Set(), waveFiles = new Set(), pcm = new Map();
  const samples = report.waves = [], pictures = report.images = [];
  for (const item of items) {
    assert(/^[a-z0-9_-]+$/i.test(item.id) && !ids.has(item.id), `invalid or duplicate id ${item.id}`);
    ids.add(item.id);
    const { id, group, title, versions } = item;
    assert(Object.hasOwn(inventory,group), `unknown group ${group}`);
    assert(title && versions?.length, `empty title or versions ${id}`);
    sizes[group] = (sizes[group] ?? 0) + 1;
    assert.deepEqual(versions.map(v=>v.id).sort(), ['a','b','c'],id);
    for (const { id:version, src, label, duration } of versions) {
      const key = `${group}/${id}/${version}`;
      assert(label && src && /^[a-z0-9_-]+$/i.test(version), `invalid version ${key}`);
      const url = new URL(src,base);
      assert(url.protocol==='file:' && !url.host && url.href.startsWith(new URL('.',base).href), `non-local src: ${src}`);
      const path = realpathSync(fileURLToPath(url));
      assert(path.startsWith(root+sep) && statSync(path).isFile(), `not in desk: ${src}`);
      const file = relative(root,path).replaceAll('\\','/');
      if (sources.has(file)) fail(`duplicate asset: ${file}`);
      sources.add(file);
      if (group==='town') {
        pictures.push({key, title, label, file, sha256:digest(readFileSync(path))});
        continue;
      }
      waveFiles.add(file);
      try {
        assert(/\.wav$/i.test(file), 'not wav');
        const wave = inspectWave(path);
        samples.push({key, group, title, label, file, ...wave});
        if (pcm.has(wave.pcmHash)) fail(`${key}: duplicate samples of ${pcm.get(wave.pcmHash)}`);
        pcm.set(wave.pcmHash,key);
        if (duration != null && Math.abs(wave.seconds - Number(duration)) > .1) fail(`${key}: duration ${duration} vs ${wave.seconds}`);
        for (const [ch,t] of wave.tracks.entries()) {
          if (t.peak < .001 || t.rmsDbfs==null || t.rmsDbfs < -65) fail(`${key} ch${ch}: silent or nearly silent`);
          if (t.clipped) fail(`${key} ch${ch}: ${t.clipped} clipped samples`);
          if (t.seamOutlier && group==='music') fail(`${key} ch${ch}: seam jump ${t.seam}`);
          // Loops need matching edges; one-shots should also begin and end close to zero.
          const highEdge = group!=='music' && Math.max(Math.abs(t.first), Math.abs(t.last)) > .02;
          if (Math.abs(t.offset) > .02 || highEdge || t.rmsDbfs < -40)
            report.review.push({key, ch, ...t});
        }
      } catch (e) { fail(`${key}: ${e.message}`); }
    }
  }
  for (const [name,list] of Object.entries(inventory)) {
    if (name==='town' && !sizes.town) { report.review.push('town group not included'); continue; }
    assert.deepEqual(items.filter(i=>i.group===name).map(i=>i.id).sort(), list.split(' ').sort(), name);
  }
  const onDisk = readdirSync(root,{recursive:true}).filter(x=>/\.wav$/i.test(x)).map(x=>x.replaceAll('\\','/'));
  if (onDisk.length!==102 || samples.length!==102) fail(`WAV count: disk ${onDisk.length}, readable ${samples.length}`);
  for (const name of onDisk) if (!waveFiles.has(name)) fail(`extra WAV: ${name}`);
  report.uniquePcm = pcm.size;
  report.levels = {};
  for (const group of ['music','action','steps','ui']) {
    const tracks = samples.filter(x=>x.group===group).flatMap(x=>x.tracks);
    const span = field => [Math.min(...tracks.map(t=>t[field])), Math.max(...tracks.map(t=>t[field]))];
    report.levels[group] = { channels:tracks.length, peakDbfs:span('peakDbfs'), rmsDbfs:span('rmsDbfs'),
      clipped:tracks.reduce((n,t)=>n+t.clipped,0), maxAbsStart: Math.max(...tracks.map(t=>Math.abs(t.first))),
      maxAbsEnd: Math.max(...tracks.map(t=>Math.abs(t.last))), maxSeamStep:span('seam')[1] };
  }
}
