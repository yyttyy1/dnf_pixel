"""Audition only. Pick short windows of P67 events without any music or other game audio."""
from array import array
from pathlib import Path
import csv
import math
import wave

HERE = Path(__file__).resolve().parent
rows = list(csv.DictReader((HERE/'timeline.csv').read_text().splitlines()))
mix = array('h',[0])*(48000*19)
for group, tick, seconds, length in [('west-lamps',1394,0,3), ('east-lamps',1394,2,4),
                                     ('east-dodge',12433,5,6), ('west-lamps',11311,10,6),
                                     ('east-lamps',11997,14,6), ('east-lamps',12525,18,1)]:
    seq = [r for r in rows if r['group']=='swordsman-'+group and int(r['tick'])>=tick
           and r['id'].startswith('Mist')][:length]
    assert len(seq)==length
    print(seconds, [r['id'] for r in seq])
    for r in seq:
        i = seconds*48000 + (int(r['tick'])-tick)*400 + 2400
        if r['id']=='MistFlash':
            for j in range(240):
                mix[i-240+j] = round(mix[i-240+j]*(239-j)/239)
            for j in range(7000):
                mix[i+j] = 0
        with wave.open(str(HERE.parent/'Bank'/(r['id']+'.wav'))) as f:
            pcm = array('h',f.readframes(f.getnframes()))
        for j,v in enumerate(pcm):
            mix[i+j] += v
print('peak dBFS', round(20*math.log10(max(map(abs,mix))/32768),2))
with wave.open(str(HERE/'mist-demo.wav'),'wb') as out:
    out.setparams((1,2,48000,0,'NONE','not compressed'))
    out.writeframes(mix.tobytes())
