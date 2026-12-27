// Original one-shot UI foley. Node only, no sampled sounds or external assets.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const output = fileURLToPath(new URL('../../../../tmp/p4-foleyui/', import.meta.url));
const rate = 44100;
const frames = ms => Math.round(ms * rate / 1000);
const tau = 2 * Math.PI;
const gain = db => 10 ** (db / 20);
const db = v => 20 * Math.log10(Math.max(v, 1e-8));
const ramp = u => 0.5 - 0.5 * Math.cos(Math.PI * Math.max(0, Math.min(1, u)));

// Center-frequency band-pass, or 2-pole low/high pass. In-place, zero initial state.
function filter(x, type, hz, q = Math.SQRT1_2) {
  const w = tau * hz / rate, c = Math.cos(w), a = Math.sin(w) / (2 * q);
  const [b0, b1, b2] = type === 'band' ? [a, 0, -a] : type === 'low'
    ? [(1 - c) / 2, 1 - c, (1 - c) / 2] : [(1 + c) / 2, -1 - c, (1 + c) / 2];
  let u = 0, v = 0;
  for (let i = 0; i < x.length; i++) {
    const y = (b0 * x[i] + u) / (1 + a);
    u = b1 * x[i] + 2 * c * y + v;
    v = b2 * x[i] - (1 - a) * y;
    x[i] = y;
  }
}

function synth(id, ms) {
  const x = new Float64Array(frames(ms));
  let seed = 1;
  for (const ch of id) seed = Math.imul(seed ^ ch.charCodeAt(0), 16777619);
  const random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 2 ** 32);

  // Ratios, amplitudes and damping differ between materials. Bend only at the attack.
  function hit(at, hz, level, decay, modes, bend = 0, attack = 0.65) {
    const offset = frames(at);
    for (const [ratio, amount, sustain] of modes) {
      const f = hz * ratio;
      if (f > 7500) continue;
      const fall = decay * sustain;
      const n = Math.min(frames(fall * 9), x.length - offset);
      const phase = random() * tau;
      for (let i = 0; i < n; i++) {
        const t = i * 1000 / rate;
        const angle = tau * f * (t + bend * 4 * (1 - Math.exp(-t / 4))) / 1000;
        x[offset + i] += amount * level * ramp(t / attack) * Math.exp(-t / fall) * Math.sin(angle + phase);
      }
    }
  }

  // Friction/impact exciter with adjustable rise and release. No white noise in final mix.
  function rub(at, len, hz, q, level, rise = 0.12) {
    const offset = frames(at);
    const y = Float64Array.from({ length: frames(len) }, () => 2 * random() - 1);
    filter(y, 'band', hz, q);
    const scale = level * Math.sqrt(3 * (1 + q * rate / (Math.PI * hz)));
    for (let i = 0; i < y.length && i + offset < x.length; i++) {
      const u = i / y.length;
      x[offset + i] += y[i] * scale * (u < rise ? ramp(u / rise) : ramp((1 - u) / (1 - rise)));
    }
  }

  function finish(cutoff, peakDb) {
    filter(x, 'high', 100);
    filter(x, 'low', cutoff);
    filter(x, 'low', cutoff);
    const end = x.length - 1;
    let peak = 0;
    for (let i = 0; i <= end; i++) {
      x[i] *= ramp(i / frames(0.4)) * ramp((end - i) / frames(Math.min(22, ms * 0.2)));
      peak = Math.max(peak, Math.abs(x[i]));
    }
    if (!(peak > 0)) throw new Error(`No signal: ${id}`);
    // Gentle transient compression for short percussive sounds.
    const pcm = Buffer.alloc(44 + 2 * x.length);
    pcm.write('RIFF', 0); pcm.writeUInt32LE(pcm.length - 8, 4); pcm.write('WAVEfmt ', 8);
    pcm.writeUInt32LE(16, 16); pcm.writeUInt16LE(1, 20); pcm.writeUInt16LE(1, 22);
    pcm.writeUInt32LE(rate, 24); pcm.writeUInt32LE(rate * 2, 28);
    pcm.writeUInt16LE(2, 32); pcm.writeUInt16LE(16, 34);
    pcm.write('data', 36); pcm.writeUInt32LE(pcm.length - 44, 40);
    const scale = 32767 * gain(peakDb) / Math.tanh(1.1);
    x.forEach((v, i) => pcm.writeInt16LE(Math.round(scale * Math.tanh(1.1 * v / peak)), 44 + 2 * i));
    return pcm;
  }

  return { hit, rub, random, finish };
}

// A: ceramic body, off-center bronze rim and a soft mallet. Pinching the rim
// shortens its decay; paired, slightly split modes add shimmer to longer strikes.
function glaze({ hit, rub }) {
  function bowl(at, hz, vol, decay) {
    hit(at, hz, vol, decay, [[1, 1, 1], [1.012, .18, .78], [1.64, .34, .55], [2.78, .2, .24], [4.16, .08, .12]], .019, 1.3);
    hit(at, hz * .47, vol * .43, 6, [[1, 1, 1], [1.93, .6, .62]], .24);
    rub(at, 8, 1820, 1.3, vol * .14);
  }
  function rim(at, hz, vol, decay) {
    hit(at, hz, vol, decay, [[1, .8, .9], [2.035, .41, .61], [2.049, .22, .5], [2.52, .37, .53], [3.83, .11, .3]], .009, .95);
    rub(at, 10, 2560, 1.4, vol * .14);
  }
  return {
    hover() { bowl(0, 790, 1, 8); },
    confirm() { bowl(0, 690, .8, 15); rim(34, 1024, 1, 36); },
    cancel() { bowl(0, 761, .78, 11); bowl(37, 482, .94, 17); },
    error() { bowl(0, 395, 1, 11); bowl(60, 361, .78, 14); rim(61, 390, .34, 13); },
    open() { rub(0, 95, 882, 1.45, .12, .54); bowl(6, 475, .73, 25); rim(70, 725, .87, 44); },
    tab() { rub(0, 37, 1250, 1.25, .15); bowl(14, 826, .92, 12); },
    buy() { rim(0, 1180, .74, 29); rim(23, 912, .6, 19); bowl(75, 697, .56, 16); rim(88, 1340, .78, 38); },
    equip() { rub(0, 52, 1970, 2.2, .13, .68); rim(13, 899, .55, 13); bowl(49, 422, 1, 21); rim(52, 842, .56, 28); },
    quest() { bowl(0, 532, .8, 22); rim(65, 784, 1, 52); bowl(68, 1066, .4, 36); },
    mail() { rim(0, 1038, .78, 34); bowl(106, 778, .83, 43); rim(108, 1551, .23, 26); },
    save() { bowl(0, 577, .8, 15); rim(24, 1161, .5, 23); },
  };
}

// B: springy slip of paper, granular edge noise and the weight of a wooden seal.
function paper({ hit, rub, random }) {
  function stamp(at, hz, vol, fall = 10) {
    hit(at, hz, vol, fall, [[1, 1, 1], [1.49, .39, .77], [2.8, .57, .45], [4.68, .39, .32]], .31, .52);
    rub(at, 17, hz * 2, 1.4, .22 * vol);
    rub(at + 1, 7, 2340, 1, .13 * vol);
  }
  function page(at, len, vol, reverse = false) {
    rub(at, len, 622, 1.3, .18 * vol, .42);
    rub(at, len, 1850, 1, .14 * vol, reverse ? .2 : .71);
    for (let i = 0; i < len / 4; i++) {
      const u = (i + random()) * 3.5 / len;
      const hz = 990 + 1510 * (reverse ? 1 - u : u) + random() * 380;
      rub(at + u * len, 3 + random() * 10, hz, 2.1, vol * (.035 + .12 * random()) * Math.sin(Math.PI * u));
    }
    hit(at + len * .54, reverse ? 289 : 427, vol * .32, len * .097, [[1, 1, 1], [2.18, .5, .54]], .52);
  }
  return {
    hover() { page(0, 26, .56); stamp(2, 527, .66, 5); },
    confirm() { page(0, 30, .67); stamp(24, 320, 1, 13); stamp(54, 580, .35, 6); },
    cancel() { stamp(0, 448, .75, 6); page(5, 85, .92, true); stamp(76, 283, .38, 8); },
    error() { stamp(0, 228, 1, 13); stamp(68, 213, .9, 14); rub(68, 46, 470, .92, .11); },
    open() { stamp(0, 317, .48); page(3, 122, 1); page(48, 117, .67); stamp(141, 390, .76, 11); },
    tab() { page(0, 58, 1); stamp(39, 518, .52, 6); },
    buy() { stamp(0, 548, .62); stamp(32, 700, .58); page(40, 58, .73); stamp(96, 404, 1, 14); stamp(119, 812, .36); },
    equip() { page(0, 63, .82, true); stamp(46, 501, .57, 7); stamp(73, 302, 1, 14); },
    quest() { page(0, 109, .86); stamp(84, 392, .72); stamp(145, 588, 1, 19); },
    mail() { stamp(0, 680, .67, 13); page(46, 106, .97); stamp(147, 479, .91, 16); stamp(177, 572, .4, 8); },
    save() { page(0, 42, .74); stamp(28, 254, .93, 13); rub(44, 36, 970, 1.3, .067); },
  };
}

// C: a steel catch, sliding teeth and a heavy, damped stop.
function iron({ hit, rub }) {
  function pawl(at, hz, vol, fall = 11) {
    hit(at, hz, vol, fall, [[1, .57, 1], [2.37, .8, .81], [3.54, .34, .43], [4.85, .26, .39]], .043, .39);
    rub(at, 7, 2540, 1.2, vol * .26);
  }
  function lock(at, hz, vol, decay = 17) {
    hit(at, hz, vol, decay, [[1, 1, .74], [1.85, .55, .65], [3.78, .52, .55], [5.32, .26, 1.12]], .45);
    rub(at, 21, 700, 1.1, vol * .25);
    pawl(at + 3, hz * 3.14, vol * .64, decay);
  }
  function rack(at, len, count, vol, reverse = false) {
    rub(at, len, 1290, 1.8, .14 * vol, .52);
    rub(at, len, 2860, 3, .045 * vol, .4);
    for (let i = 0; i < count; i++) {
      const u = i / count, p = reverse ? 1 - u : u;
      pawl(at + len * (reverse ? u ** 1.24 : u ** .85), 443 + 240 * p, vol * (.26 + .4 * p), 5);
    }
  }
  return {
    hover() { pawl(0, 522, .68, 5); lock(7, 213, .6, 5); },
    confirm() { pawl(0, 658, .75); lock(29, 226, 1, 17); },
    cancel() { lock(0, 210, .79, 11); rack(20, 57, 3, .94, true); },
    error() { lock(0, 148, .96); rack(19, 55, 6, .6, true); lock(82, 139, 1, 13); },
    open() { pawl(0, 628, .68); rack(13, 92, 5, .92); lock(109, 188, .96, 21); },
    tab() { rack(0, 31, 2, .66); pawl(34, 553, .8, 9); },
    buy() { pawl(0, 805, .79, 21); pawl(37, 1019, .6, 19); lock(76, 268, .89); pawl(92, 866, .58, 27); },
    equip() { rack(0, 90, 3, .78); lock(91, 158, 1, 29); pawl(124, 511, .46, 16); },
    quest() { lock(0, 211, .74, 16); rack(22, 69, 4, .78); lock(96, 279, 1, 23); pawl(112, 822, .46, 30); },
    mail() { pawl(0, 762, .83, 27); pawl(16, 782, .4, 15); lock(112, 234, .73); pawl(129, 617, .58, 33); },
    save() { rack(0, 42, 3, .67); lock(46, 185, .93, 14); },
  };
}

// Peak dBFS and per-material length in ms. Keep repeated navigation quiet.
const cues = {
  hover:   [-17,  52,  47,  47],
  confirm: [ -6, 226, 100, 130],
  cancel:  [ -7, 135, 121, 107],
  error:   [ -7, 137, 142, 160],
  open:    [ -6, 311, 203, 238],
  tab:     [-10,  83,  76,  84],
  buy:     [ -6, 290, 172, 230],
  equip:   [ -6, 202, 149, 266],
  quest:   [ -6, 340, 247, 263],
  mail:    [ -6, 348, 232, 302],
  save:    [ -9, 145, 104, 129],
};
const verify = process.argv.includes('--check');
for (const [index, material] of [glaze, paper, iron].entries()) {
  const group = 'abc'[index], dir = resolve(output, group);
  if (!verify) mkdirSync(dir, { recursive: true });
  for (const [name, [peak, ...lengths]] of Object.entries(cues)) {
    const id = `${group}/${name}`, file = resolve(dir, `${name}.wav`);
    const voice = synth(id, lengths[index]);
    material(voice)[name]();
    const pcm = voice.finish([4700, 4200, 4500][index], peak);
    if (!verify) writeFileSync(file, pcm);
    if (!readFileSync(file).equals(pcm)) throw new Error(`Mismatch: ${file}`);
    const samples = new Int16Array(pcm.buffer, pcm.byteOffset + 44, (pcm.length - 44) / 2);
    const measured = db(Math.max(...samples.map(Math.abs)) / 32767);
    const rms = db(Math.sqrt(samples.reduce((s, v) => s + v * v, 0) / samples.length) / 32767);
    if (Math.abs(measured - peak) > .01 || samples[0] || samples.at(-1) || rms < -45) {
      throw new Error(`Invalid level or boundary: ${id}`);
    }
    console.log(`${id.padEnd(10)} ${lengths[index]} ms  peak ${measured.toFixed(1)}  RMS ${rms.toFixed(1)} dBFS`);
  }
}
