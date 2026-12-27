// Read the delivered samples, not measurements from the audio generators.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';

export const digest = data => createHash('sha256').update(data).digest('hex');
const decibels = x => x > 0 ? +(20 * Math.log10(x)).toFixed(2) : null;
const round = x => +x.toFixed(6);

export function inspectWave(path) {
  const wav = readFileSync(path);
  const text = i => wav.toString('ascii', i, i + 4);
  const u16 = i => wav.readUInt16LE(i);
  const u32 = i => wav.readUInt32LE(i);
  assert(text(0) === 'RIFF' && text(8) === 'WAVE', 'invalid RIFF/WAVE header');
  assert.equal(u32(4) + 8, wav.length, 'RIFF length');
  const chunks = new Map();
  for (let i = 12; i < wav.length;) {
    const key = text(i);
    const n = u32(i + 4);
    assert(i + n + 8 <= wav.length, `truncated ${key}`);
    if (['fmt ', 'data'].includes(key)) assert(!chunks.has(key), `duplicate ${key}`);
    chunks.set(key, { i: i + 8, n });
    i += 8 + n + (n % 2);
  }
  assert(chunks.get('fmt ')?.n >= 16 && chunks.get('data')?.n, 'missing format or empty data');
  const p = chunks.get('fmt ').i;
  const fmt = u16(p) === 0xfffe && chunks.get('fmt ').n >= 40 ? u16(p + 24) : u16(p);
  const channels = u16(p + 2), rate = u32(p + 4), align = u16(p + 12), bits = u16(p + 14);
  const bytes = bits / 8;
  assert((fmt === 1 && [8,16,24,32].includes(bits)) || (fmt === 3 && bits === 32), `unsupported format ${fmt}/${bits}`);
  assert([1,2].includes(channels) && rate >= 8000 && rate <= 192000, 'unexpected channels or sample rate');
  assert.equal(align, channels * bytes, 'block align');
  assert.equal(u32(p + 8), rate * align, 'bytes/sec');
  const { i, n } = chunks.get('data');
  const pcm = wav.subarray(i, i + n);
  const frames = n / align;
  assert(Number.isInteger(frames) && frames > 1, 'bad frame count');
  const scale = 2 ** (bits - 1);
  const read = fmt === 3 ? j => pcm.readFloatLE(j) : bits === 8 ? j => (pcm[j]-128)/scale : j => pcm.readIntLE(j, bytes)/scale;
  const clip = fmt === 3 ? 1 : 1 - 1/scale;
  let minActive = frames, maxActive = -1;
  const tracks = [];
  for (let ch = 0; ch < channels; ch++) {
    const first = read(ch * bytes);
    let last = first, sum = 0, energy = 0, peak = 0, clipped = 0, edgeDelta = 0;
    for (let f = 0, j = ch * bytes; f < frames; f++, j += align) {
      const x = read(j), a = Math.abs(x);
      if (!Number.isFinite(x)) throw new Error(`non-finite sample ${f}`);
      peak = Math.max(peak, a);
      if (x >= clip || x <= -1) clipped++;
      if (a > .001) { minActive = Math.min(minActive, f); maxActive = Math.max(maxActive, f); }
      if (f < rate * .01 || f >= frames - rate * .01) edgeDelta = Math.max(edgeDelta, Math.abs(x - last));
      sum += x;
      energy += x*x;
      last = x;
    }
    const jump = Math.abs(first-last);
    tracks.push({ peak: round(peak), peakDbfs: decibels(peak), rmsDbfs: decibels(Math.sqrt(energy/frames)),
      offset: round(sum/frames), clipped, first: round(first), last: round(last),
      seam: round(jump), maxStepAtEdges10ms: round(edgeDelta), seamOutlier: jump > Math.max(.01, edgeDelta * 1.5) });
  }
  return { sha256: digest(wav), pcmHash: digest(pcm), format: fmt === 3 ? 'float' : 'pcm', bits, rate, channels, frames,
    seconds: round(frames/rate), leadMs: Math.round(1000*minActive/rate), tailMs: Math.round(1000*(frames-1-maxActive)/rate), tracks };
}
