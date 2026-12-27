"""Original one-shot foley. No imported samples. Run with --write to bake or without to check."""
import array
import hashlib
import io
import json
import math
from pathlib import Path
import random
import sys
import wave

HERE = Path(__file__).resolve().parent
BANK = HERE/'Bank'
RATE = 48000


class Foley:
    def __init__(self, key, ms):
        self.samples = [0.] * (ms * 48)
        self.rng = random.Random('mist-crossing/foley-v1/' + key)

    def shell(self, offset, length, hz, to, gain, attack=1):
        # A bent resonant mode under changing tension, not a pitched note sequence.
        phase = self.rng.random() * math.tau
        for i in range(length * 48):
            u = i / (length * 48)
            phase += math.tau / RATE * (to + (hz - to) * math.exp(-5 * u))
            env = min(1, i / (48 * attack)) * math.exp(-5.8 * u)
            self.samples[offset*48+i] += gain * env * math.sin(phase)

    def air(self, offset, length, low, high, gain, crest=.08):
        # Difference of two low-pass responses, then soften the top octave.
        a, b = (1 - math.exp(-math.tau * f / RATE) for f in (low, high))
        lo = hi = state = 0.
        for i in range(length * 48):
            noise = 2 * self.rng.random() - 1
            lo += a * (noise - lo)
            hi += b * (noise - hi)
            state += b * (hi - lo - state)
            u = i / (length * 48)
            env = (u / crest)**1.3 if u < crest else ((1-u)/(1-crest))**2.4
            self.samples[offset*48+i] += state * env * gain / math.sqrt(b-a)

    def timber(self, start, pitch, gain):
        self.air(start, 35, 740, 6200, .71 * gain)
        for scale, amp in [(1, .76), (2.47, .42), (4.32, .19)]:
            self.shell(start, 96, pitch*scale, pitch*scale*.84, amp * gain)

    def prism(self, start, spread, gain):
        self.air(start, 39, 2300, 9300, gain * .49)
        for hz, amp in [(1619, .67), (2651, .29), (4289, .15)]:
            self.shell(start, spread, hz, hz*1.023, amp*gain)

    def surf(self, start, length, crest, gain):
        self.air(start, length, 72, 483, gain, crest)
        self.air(start, length, 535, 2630, gain*.47, min(.92, crest+.1))
        for _ in range(18):
            at = int(self.rng.triangular(0, length-42, crest*(length-42)))
            self.air(start+at, self.rng.randrange(14, 41), 1520, 6400, gain*.15)

    def render(self, rank):
        v = self.samples
        # AC coupling, smooth peak control, then a short cosine fade on both edges.
        dc = 0
        for i, x in enumerate(v):
            dc += .004 * (x-dc)
            v[i] = x - dc
        scale = 1.9 / max(map(abs, v))
        for i, x in enumerate(v):
            fade = min(1, i/38, (len(v)-i-1)/384)
            v[i] = math.tanh(scale*x) * (.5 - .5 * math.cos(math.pi*fade))
        level = 32767 * 10**((-10.5, -13, -15)[rank]/20) / max(map(abs, v))
        pcm = array.array('h', (round(level*x) for x in v))
        if sys.byteorder != 'little':
            pcm.byteswap()
        data = io.BytesIO()
        with wave.open(data, 'wb') as out:
            out.setparams((1, 2, RATE, 0, 'NONE', 'not compressed'))
            out.writeframes(pcm.tobytes())
        return data.getvalue()


def sounds():
    f = Foley('Wick', 143)
    f.air(0, 105, 1740, 8400, .95)
    f.prism(15, 128, .52)
    yield 'Wick', '择灯 · 苇芯擦燃', 1, f

    f = Foley('Flash', 154)
    f.timber(0, 532, .55)
    f.prism(3, 150, 1)
    f.air(24, 67, 1740, 7560, .76)
    yield 'Flash', '短闪 · 弹盖截浪', 1, f

    f = Foley('Beam', 402)
    f.prism(4, 374, .73)
    f.air(0, 402, 360, 2430, .9, .32)
    f.shell(10, 384, 420, 1043, .63, 65)
    yield 'Beam', '长照 · 透雾亮灯', 1, f

    f = Foley('FerryLamp', 485)
    f.timber(0, 363, .44)
    f.air(12, 470, 424, 4160, .67, .18)
    f.prism(82, 402, .9)
    f.shell(83, 360, 865, 838, .47)
    yield 'FerryLamp', '首航收录 · 渡口航灯', 1, f

    f = Foley('Spent', 109)
    f.timber(0, 218, .41)
    f.air(4, 105, 476, 2239, .63)
    yield 'Spent', '错过时机 · 空扣', 2, f

    f = Foley('Haul', 296)
    for k, i in enumerate((0, 52, 93, 127, 156, 181)):
        f.air(i, 97, 436, 2980, .47+.06*k)
        f.shell(i, 108, 302+k*69, 574+k*76, .44)
    yield 'Haul', '举钳 · 绞盘收缆', 0, f

    f = Foley('Taut', 204)
    f.air(0, 103, 1620, 6230, .9)
    f.shell(1, 203, 1026, 357, 1.06)
    f.shell(1, 191, 1831, 831, .5)
    yield 'Taut', '锁索 · 绷紧', 0, f

    f = Foley('Snap', 245)
    for i in (0, 9, 24):
        f.air(i, 50, 1300, 7140, .81)
        f.shell(i, 202, 727, 105, .48)
    f.air(51, 182, 350, 2230, .62)
    yield 'Snap', '断缆 · 散股回弹', 1, f

    f = Foley('Claw', 174)
    f.timber(0, 323, .91)
    f.timber(13, 169, .69)
    f.air(7, 157, 150, 1312, .81)
    yield 'Claw', '双钳闭合', 2, f

    f = Foley('Wings', 305)
    for i in (0, 84, 143, 192, 232):
        f.air(i, 73, 497, 4350, .93, .41)
        f.air(i+5, 62, 106, 821, .71)
    yield 'Wings', '蛾翼 · 振翅追光', 0, f

    f = Foley('Swoop', 219)
    f.air(0, 219, 951, 5120, 1, .31)
    f.shell(0, 210, 2198, 608, .73, 29)
    yield 'Swoop', '锁扑 · 压翅', 0, f

    f = Foley('Pounce', 222)
    f.surf(0, 205, .06, .85)
    f.shell(3, 201, 252, 70, .96)
    yield 'Pounce', '扑落 · 湿重拍击', 2, f

    f = Foley('Husk', 236)
    f.timber(0, 490, .8)
    for i in (28, 83, 116, 143):
        f.air(i, 92, 1340, 6680, .9-i/238)
    yield 'Husk', '诱扑落空 · 轻壳滚落', 1, f

    f = Foley('Oar', 272)
    f.timber(0, 206, .68)
    f.shell(3, 265, 226, 695, .71, 33)
    f.air(4, 267, 252, 1932, .83, .48)
    yield 'Oar', '压舷 · 木桨吃水', 0, f

    f = Foley('Pin', 196)
    f.timber(0, 509, .94)
    f.timber(36, 429, .87)
    f.shell(26, 164, 1260, 1104, .58)
    yield 'Pin', '锁桨 · 卡榫双扣', 0, f

    f = Foley('Swell', 344)
    f.surf(0, 344, .13, 1)
    f.shell(0, 287, 243, 72, .76, 7)
    yield 'Swell', '一相首浪 · 单峰拍舷', 1, f

    f = Foley('Turn', 418)
    f.timber(0, 212, .89)
    f.air(0, 395, 175, 2100, .79, .35)
    f.shell(1, 343, 925, 137, .83, 13)
    f.timber(218, 167, .77)
    yield 'Turn', '换相 · 反桨扭船', 1, f

    f = Foley('Break', 397)
    f.surf(0, 240, .1, 1)
    f.surf(112, 285, .12, .87)
    f.shell(111, 245, 318, 81, .74, 7)
    yield 'Break', '二相首浪 · 两重碎沫', 1, f

    f = Foley('Gap', 267)
    f.air(0, 267, 1597, 4991, .8, .38)
    f.shell(0, 240, 576, 1771, .91, 20)
    f.surf(80, 183, .21, .74)
    yield 'Gap', '露出缺口 · 风穿水墙', 0, f

    f = Foley('Recede', 462)
    f.surf(0, 387, .55, .98)
    f.shell(0, 366, 92, 469, .83, 59)
    f.air(164, 298, 819, 4210, .97, .22)
    f.shell(203, 240, 286, 113, .59)
    yield 'Recede', '折返浪 · 吸水回卷', 1, f

    f = Foley('Loose', 192)
    f.surf(0, 183, .08, .59)
    f.timber(29, 389, .63)
    yield 'Loose', '喘息 · 桨落甲板', 1, f


def bake(write=False):
    catalog = {}
    for name, title, rank, f in sounds():
        name = 'Mist'+name
        data = f.render(rank)
        pcm = array.array('h', data[44:])
        if sys.byteorder != 'little':
            pcm.byteswap()
        rms = round(10*math.log10(sum(q*q for q in pcm)/len(pcm)/32768**2), 2)
        peak = round(20*math.log10(max(map(abs, pcm))/32768), 2)
        assert name not in catalog and pcm[0] == pcm[-1] == 0
        assert -33 < rms < -14 and -16 < peak < -10 and len(pcm)%48 == 0, (name, peak, rms)
        catalog[name] = dict(title=title, ms=len(pcm)//48, rank=rank, peak=peak, rms=rms,
                             sha256=hashlib.sha256(data).hexdigest())
        path = BANK/(name+'.wav')
        if write:
            path.write_bytes(data)
        assert path.read_bytes() == data, name
    assert len(set(v['sha256'] for v in catalog.values())) == len(catalog)
    path = HERE/'bank.json'
    if write:
        path.write_bytes((json.dumps(catalog, indent=2, ensure_ascii=False)+'\n').encode())
    assert catalog == json.loads(path.read_bytes())
    print('PASS',len(catalog),'unique PCM16 mono 48000 Hz WAVs')


if __name__ == '__main__':
    bake('--write' in sys.argv)
