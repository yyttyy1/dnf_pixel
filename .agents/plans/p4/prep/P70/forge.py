"""Deterministic mono SFX: filtered air, friction and damped impact transients only."""
import csv
import io
import math
import random
import struct
import wave
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
RATE = 48000

# Each layer is (start ms, length ms, attack fraction, sweep from/to Hz, noise mix, strength).
# The broad filter follows the motion; the short resonator adds weight to a contact.
FIRE = (0, 115, .12, 650, 4700, .93, .8)
DRAW = (0, 147, .46, 3850, 470, .95, 1)
CLAW = (1, 62, .02, 520, 132, .32, .69)
STONE = (0, 142, .022, 173, 56, .20, .92)
GRIT = (9, 106, .03, 2700, 760, .97, .49)
SNAP = (1, 35, .04, 3600, 710, .74, .72)
CHIP = (0, 68, .02, 680, 334, .19, .68)
SFX = {
    'FoxCast': (3, (0, 82, .32, 520, 1800, .78, .9), (14, 29, .05, 1780, 1190, .62, .4)),
    'FoxOut': (2, FIRE, CLAW, SNAP),
    'FoxOutAir': (3, FIRE),
    'FoxBack': (2, DRAW, (41, 95, .04, 402, 95, .28, .8), (55, 35, .1, 2450, 780, .83, .55)),
    'FoxBackAir': (3, DRAW),
    'StoneCast': (3, (0, 95, .3, 160, 460, .59, .84), (47, 46, .14, 790, 319, .8, .7)),
    'StoneStep': (2, STONE, GRIT, CHIP, (42, 116, .03, 126, 67, .23, .56)),
    'StonePlant': (3, (0, 106, .13, 139, 72, .32, .62), (38, 70, .11, 1600, 350, .97, .55)),
    'StoneBlock': (1, STONE, SNAP, (2, 173, .01, 1308, 843, .38, .58), (36, 92, .05, 4295, 1732, .97, .37)),
    'Expire': (3, (0, 159, .13, 1300, 180, .98, 1)),
    'Cancel': (3, (0, 59, .3, 465, 135, .9, 1), (25, 42, .04, 782, 255, .61, .46)),
    'Open': (2, (0, 71, .028, 560, 231, .32, .75), (53, 90, .025, 584, 231, .43, .85)),
    'Swap': (2, (0, 154, .51, 370, 3700, .97, 1), (80, 58, .12, 894, 442, .62, .39)),
    'Volley': (0, (0, 80, .08, 1100, 3150, .59, .78), (97, 117, .04, 1630, 3020, .77, .93)),
    'Guard': (1, CHIP, (5, 95, .08, 853, 544, .48, .81), (30, 109, .09, 388, 222, .79, .53)),
    'Hurt': (1, CLAW, (0, 139, .045, 2325, 321, .93, .84)),
    'Lamp': (1, (0, 109, .06, 2922, 330, .63, .87), (34, 167, .15, 1540, 250, .92, .82), SNAP),
    'Near': (2, (0, 87, .017, 369, 161, .28, .89), (0, 43, .04, 2236, 1510, .86, .66)),
    'Far': (2, CHIP, (16, 111, .06, 944, 660, .6, .51)),
    'Clear': (1, (0, 70, .07, 317, 222, .35, .79), (34, 222, .19, 1550, 5280, .98, .62), SNAP),
    'Fail': (1, (0, 241, .025, 184, 49, .26, .89), (33, 145, .035, 2334, 295, .96, .72)),
}


def sound(name, rank, *layers):
    rng = random.Random('v12/'+name)
    ms = max(t+d for t,d,*_ in layers)
    out = [0.] * (ms*48)
    for start,duration,attack,lo,hi,air,level in layers:
        slow = fast = phase = 0.
        for n in range(duration*48):
            p = n/(duration*48-1)
            freq = lo * (hi/lo)**p
            phase += math.tau * freq / RATE
            k = math.tau * freq / RATE
            noise = rng.uniform(-1., 1.)
            slow += (noise-slow) * (1-math.exp(-.55*k))
            fast += (noise-fast) * (1-math.exp(-1.8*k))
            sample = (fast-slow) * 2.2/math.sqrt(k) * air + math.sin(phase)*(1-air)
            envelope = math.sin(math.pi*.5*p/attack)**2 if p < attack else ((1-p)/(1-attack))**2.6
            out[start*48+n] += level * envelope * sample
    # Six simultaneous new voices (including the two reserved alerts) stay below full scale.
    gain = [0.185, .145, .126, .095][rank] / max(map(abs,out))
    pcm = [round(x*gain*32767) for x in out]
    raw = io.BytesIO()
    with wave.open(raw, 'wb') as f:
        f.setparams((1,2,RATE,0,'NONE','not compressed'))
        f.writeframes(struct.pack('<%dh' % len(pcm), *pcm))
    return raw.getvalue(), ms


def render(dest, meta):
    (dest/'Sounds').mkdir(parents=True, exist_ok=True)
    header, _, tail = meta.read_text('utf8').partition('guid: ')
    tail = tail[tail.index('\n'):]
    with (dest/'bank.csv').open('w', newline='', encoding='utf8') as stream:
        table = csv.writer(stream,lineterminator='\n')
        table.writerow(['id','rank','ms','sha256'])
        for name, recipe in SFX.items():
            key = 'V12'+name
            data, ms = sound(key, *recipe)
            table.writerow([key,recipe[0],ms,sha256(data).hexdigest()])
            file = dest/'Sounds'/(key+'.wav')
            file.write_bytes(data)
            guid = sha256(('P70/'+key).encode()).hexdigest()[:32]
            file.with_suffix('.wav.meta').write_bytes((header+'guid: '+guid+tail).encode())


if __name__ == '__main__':
    render(HERE,HERE.parents[3]/'tmp/p4-prep-p38/Project/Assets/Resources/CampaignSounds/Hit.wav.meta')
