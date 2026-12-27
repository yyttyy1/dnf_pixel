"""Read the actual PCM; metrics are dBFS and ms, not perceived loudness."""
from pathlib import Path
from math import sqrt, log10
from array import array
import wave, sys

def db(gain):
    return 20 * log10(max(1e-8, gain) / 32768)

base = Path(__file__).resolve().parents[4] / 'tmp/p4-foleyaction'
print('cue          ms   peak    RMS  max50  corr   DC    tail<-55')
for style in 'abc':
    files = sorted((base/style).glob('*.wav'))
    assert {p.stem for p in files} == set('swing hit hurt combo enemy death clear'.split())
    for path in files:
        with wave.open(str(path),'rb') as audio:
            assert audio.getparams()[:3] == (2, 2, 44100)
            n = audio.getnframes()
            x = array('h', audio.readframes(n))
        if sys.byteorder != 'little': x.byteswap()
        assert len(x) == 2*n and not any(x[:2]+x[-2:])
        peak = db(max(map(abs,x)))
        assert -3.2 < peak < -2.9, path
        l,r = x[::2],x[1::2]
        el,er = sum(a*a for a in l),sum(a*a for a in r)
        corr = sum(a*b for a,b in zip(l,r))/sqrt(el*er)
        rms = db(sqrt((el+er)/len(x)))
        dc = db(max(abs(sum(l)),abs(sum(r)))/n)
        loud = db(sqrt(max(sum(v*v for v in x[j:j+4410]) for j in range(0,len(x),882))/4410))
        tail = next(i for i,v in enumerate(reversed(x)) if abs(v)>58)/88.2
        print(f'{style}/{path.stem:<6} {n/44.1:6.0f} {peak:6.2f} {rms:6.1f} {loud:6.1f} {corr:5.2f} {dc:5.0f} {tail:7.1f}')
