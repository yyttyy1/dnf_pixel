"""Print dry, nonmusical Foley directly to mono 48 kHz PCM. No samples or libraries."""
from hashlib import sha256
from math import exp, pi, sin, sqrt
from pathlib import Path
from random import Random
from struct import pack
import wave

RATE = 48000
HERE = Path(__file__).resolve().parent


class Print:
    def __init__(self, name, length, rank, peak):
        self.name, self.length, self.rank, self.peak = name, length, rank, peak
        self.samples = [0.] * (48 * length)
        self.rand = Random('dnf_pixel/双影馆/1/' + name)

    def stroke(self, at, ms, level, low, high, rise=.24):
        # Moving band of friction between two rough surfaces.
        slow = fast = 0
        for i in range(48*ms):
            u = i / (48*ms)
            hz = low + (high-low)*u
            x = self.rand.uniform(-1, 1)
            fast += (1-exp(-2*pi*hz/RATE)) * (x-fast)
            slow += (1-exp(-pi*hz/RATE)) * (x-slow)
            env = sin(.5*pi*min(u/rise, (1-u)/(1-rise)))**1.5
            self.samples[48*at+i] += (fast-slow)*env*level*6

    def knock(self, at, ms, level, hz):
        # Inharmonic damped modes of a small struck object.
        for i in range(48*ms):
            u = i / (48*ms)
            angle = 2*pi*i*hz/RATE
            pulse = sin(angle*(1-.09*u)) + .41*sin(1.721*angle) + .22*sin(2.867*angle)
            self.samples[48*at+i] += level*pulse*min(1, i/29)*exp(-6*u)*(1-u)

    def scatter(self, at):
        self.stroke(at, 74, .67, 7200, 1210, .07)
        self.knock(at+1, 112, .74, 197)
        for _ in range(19):
            delay = self.rand.randrange(150)
            self.knock(at+delay, self.rand.randrange(24, 71), .36*exp(-delay/90), self.rand.randrange(1700, 5320))

    def write(self, folder):
        mean = sum(self.samples)/len(self.samples)
        faded = [(x-mean)*min(1, i/48, (len(self.samples)-1-i)/240) for i,x in enumerate(self.samples)]
        scale = self.peak*32767/max(map(abs, faded))
        pcm = [round(x*scale) for x in faded]
        path = folder / (self.name + '.wav')
        with wave.open(str(path), 'wb') as f:
            f.setparams((1, 2, RATE, len(pcm), 'NONE', 'not compressed'))
            f.writeframes(pack(f'<{len(pcm)}h', *pcm))
        rms = sqrt(sum(x*x for x in pcm)/len(pcm))/32767
        return f'{self.name},{self.rank},{self.length},{self.peak:.3f},{rms:.5f},{sha256(path.read_bytes()).hexdigest()}\n'


def print_bank(root):
    folder = root / 'Wav'
    folder.mkdir(exist_ok=True)
    bank = []

    def new(name, length, rank, peak):
        p = Print(name, length, rank, peak)
        bank.append(p)
        return p

    # Ink lifted by a brush; the lock pin snaps through its aperture.
    p = new('MirrorSample', 213, 1, .26)
    p.stroke(0, 163, .69, 1270, 4800, .66)
    p.stroke(71, 141, .56, 2590, 410)
    p.knock(128, 84, .27, 335)
    p = new('MirrorLock', 168, 0, .30)
    p.stroke(0, 40, .65, 4600, 830, .13)
    p.knock(2, 94, 1, 1162)
    p.knock(17, 146, .68, 2191)
    p.stroke(19, 148, .43, 1070, 4740)
    p = new('MirrorTurn', 117, 1, .28)
    for at in (0, 14, 32):
        p.knock(at, 31, .45, 634-5*at)
        p.stroke(at, 19, .43, 4580, 1720)
    p.knock(48, 68, 1, 248)

    # The reversal and break are one normalized print: never stack three full-scale clips.
    for name, length in [('Ray', 147), ('Rebound', 363), ('Break', 223)]:
        p = new('Mirror'+name, length, 1, .30)
        if name != 'Break':
            p.stroke(0, 98, .70, 610, 6480, .51)
            p.stroke(12, 134, .55, 2250, 445, .41)
        if name == 'Rebound':
            p.knock(68, 74, .66, 1013)
            p.stroke(72, 93, .94, 7110, 910)
        if name != 'Ray':
            p.scatter(140 if name == 'Rebound' else 0)
    p = new('MirrorMiss', 162, 1, .26)
    p.stroke(0, 81, .66, 1000, 3770, .72)
    p.knock(61, 100, .90, 134)
    p.stroke(64, 84, .60, 1600, 340)
    p = new('MirrorHit', 105, 2, .23)
    p.knock(0, 104, .98, 238)
    p.stroke(0, 50, .83, 2840, 510, .13)
    p = new('MirrorClear', 268, 1, .29)
    p.knock(0, 110, .88, 312)
    p.stroke(1, 99, .78, 5280, 680, .09)
    p.stroke(55, 212, .51, 490, 3520, .39)
    p = new('MirrorDefeat', 250, 1, .28)
    p.stroke(0, 203, .78, 3650, 311, .36)
    p.knock(70, 179, .83, 103)
    p.knock(116, 108, .48, 129)

    # Review uses a paper sleeve and a dry winding mechanism, never battle sounds.
    for opening in (True, False):
        p = new('UiMirrorOpen' if opening else 'UiMirrorClose', 110, 3, .13)
        p.stroke(0, 109, .84, 910 if opening else 4610, 4610 if opening else 910, .63 if opening else .35)
        p.knock(3 if opening else 73, 36, .44, 581)
    p = new('UiMirrorSeek', 54, 3, .08)
    p.knock(0, 44, .65, 1297)
    p.stroke(0, 53, .49, 3260, 811, .10)
    p = new('UiMirrorPlay', 81, 3, .12)
    p.knock(0, 58, .64, 792)
    p.stroke(9, 71, .58, 710, 2320)
    p = new('UiMirrorPause', 72, 3, .12)
    p.stroke(0, 56, .62, 2410, 510)
    p.knock(20, 51, .81, 412)
    rows = ''.join(p.write(folder) for p in bank)
    (root / 'bank.csv').write_bytes(('id,rank,ms,peak,rms,sha256\n'+rows).encode())


if __name__ == '__main__':
    print_bank(HERE)
