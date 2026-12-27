"""Original, dry mono effects. No sample inputs. Times in ms, frequencies in Hz."""
from array import array
import csv
from hashlib import sha256
from math import exp, pi, sin, sqrt
from pathlib import Path
from random import Random
import sys
import wave

HERE = Path(__file__).resolve().parent
RATE = 48000
SAMPLES = RATE // 1000


class Foley:
    def __init__(self, key, ms):
        self.x = [0.] * (ms * SAMPLES)
        self.rng = Random('lamp-street:68:' + key)

    def knock(self, start, power, decay, modes):
        # Excite the inharmonic body modes together, with faster treble damping.
        for j, hz in enumerate(modes):
            fall = (1 + .37*j) / (decay*SAMPLES)
            for i in range(len(self.x) - start*SAMPLES):
                if i*fall > 9:
                    break
                self.x[i+start*SAMPLES] += power/(1+j*.61) * sin(2*pi*hz*i/RATE) * exp(-i*fall)

    def rub(self, start, power, length, low, high, attack=.18):
        # Noise between two one-pole cutoffs; skew the contact envelope.
        a, b = 1-exp(-2*pi*low/RATE), 1-exp(-2*pi*high/RATE)
        lo = hi = 0.
        for i in range(length*SAMPLES):
            p = i / (length*SAMPLES)
            n = self.rng.uniform(-1,1)
            lo += a*(n-lo)
            hi += b*(n-hi)
            e = min(p/attack,(1-p)/(1-attack))
            self.x[i+start*SAMPLES] += power*e*e*(hi-lo)

    def sparks(self, start, power, count, width):
        for i in range(count):
            self.rub(start+self.rng.randrange(width), power*self.rng.uniform(.4,1),
                     self.rng.randrange(3,13), 1800, 8200)

    def pcm(self, peak):
        # DC blocker and short edge fades; retain headroom for adjacent events.
        lp = 0.
        window = [min(1., i/40, (len(self.x)-1-i)/480) for i in range(len(self.x))]
        for i,v in enumerate(self.x):
            lp += .004*(v-lp)
            self.x[i] = (v-lp)*window[i]
        residual = sum(self.x)/sum(window)
        self.x = [v-residual*w for v,w in zip(self.x,window)]
        scale = 32767*peak/max(map(abs,self.x))
        pcm = array('h',(round(v*scale) for v in self.x))
        if sys.byteorder != 'little':
            pcm.byteswap()
        return pcm.tobytes()


def bank():
    f = Foley('Wheel',114)
    f.rub(0,.55,106,180,1700,.46)
    f.knock(4,.29,12,(204,682,1313))
    f.knock(43,.14,9,(292,933,1520))
    yield 'Wheel',3,.115,f,'木轮压轨'

    f = Foley('Dock',152)
    f.rub(0,1.2,52,300,3200)
    f.knock(2,.8,25,(152,377,851))
    f.knock(46,.44,18,(334,803,1909))
    yield 'Dock',2,.18,f,'轮挡合扣'

    f = Foley('Copper',338)
    f.knock(3,.21,70,(923,1732,3139,4971))
    f.rub(9,.46,261,480,3300,.24)
    f.sparks(34,.16,18,221)
    yield 'Copper',1,.245,f,'铜叶颤动，火芯燃起'

    f = Foley('Kite',301)
    f.rub(0,.75,102,860,6500,.21)
    f.knock(25,.24,18,(447,1599,3407))
    f.rub(45,.81,247,254,2260,.45)
    f.sparks(97,.21,16,141)
    yield 'Kite',1,.25,f,'纸翼翻面，火苗吹起'

    f = Foley('Grab',198)
    for t,level in [(0,.7),(21,.6),(48,1.)]:
        f.rub(t,level,51,1450,7400,.11)
        f.knock(t,.23*level,11,(591,2242,2988))
    f.rub(68,.74,126,530,3400,.69)
    yield 'Grab',0,.27,f,'爪勾布袋预警'

    f = Foley('Theft',231)
    f.rub(0,1.,137,1410,6350,.67)
    f.rub(56,1.1,154,181,1800,.26)
    f.knock(110,.52,18,(169,287,563))
    yield 'Theft',1,.255,f,'束口吞焰'

    f = Foley('Reclaim',263)
    f.knock(0,.48,18,(372,1196,2044))
    f.rub(6,1.,189,317,2810,.25)
    f.sparks(40,.46,26,190)
    yield 'Reclaim',1,.28,f,'扯破布袋，火星复燃'

    f = Foley('Seal',213)
    f.knock(0,.73,39,(124,295,594,1051))
    f.knock(35,.46,27,(268,748,1689))
    f.rub(1,.74,92,542,3800)
    yield 'Seal',1,.265,f,'铁罩落闩'

    f = Foley('Pounce',175)
    f.rub(0,1.2,113,690,6400,.51)
    f.knock(48,.45,11,(680,1863,4011))
    f.rub(60,.94,104,1560,6900,.43)
    yield 'Pounce',0,.29,f,'狸扑锁向，利爪刮地'

    f = Foley('Raise',243)
    for t in (0,51,87,113):
        f.knock(t,.39,26,(217,977,2163,3787))
        f.rub(t,.74,49,1240,6390)
    f.rub(6,.77,216,374,2619,.76)
    yield 'Raise',0,.29,f,'举罩锁向，棘轮加速'

    f = Foley('Open',216)
    f.knock(1,.35,39,(542,1308,2451,4128))
    f.rub(0,.94,191,562,3810,.13)
    yield 'Open',1,.244,f,'铰链松脱，露出背侧'

    f = Foley('Free',294)
    f.knock(1,.45,26,(293,746,2104))
    f.rub(3,1.1,226,340,2714,.36)
    f.sparks(30,.55,37,224)
    yield 'Free',1,.28,f,'罩内取火，火星迸开'


def render(dest):
    out = dest/'Sounds'
    out.mkdir(parents=True,exist_ok=True)
    with (dest/'bank.csv').open('w',encoding='utf8',newline='') as index:
        w = csv.writer(index,lineterminator='\n')
        w.writerow(['id','rank','ms','peak','rms','sha256','foley'])
        for key,rank,peak,f,title in bank():
            name = 'Lantern' + key
            path = out/(name+'.wav')
            with wave.open(str(path),'wb') as wav:
                wav.setparams((1,2,RATE,0,'NONE','not compressed'))
                wav.writeframes(f.pcm(peak))
            rms = peak*sqrt(sum(x*x for x in f.x)/len(f.x))/max(map(abs,f.x))
            w.writerow([name,rank,len(f.x)//SAMPLES,peak,round(rms,5),sha256(path.read_bytes()).hexdigest(),title])


if __name__ == '__main__':
    render(HERE)
