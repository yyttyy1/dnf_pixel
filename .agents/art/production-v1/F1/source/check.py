"""Independent checks on exported sheets, timing and APNG frames."""
import hashlib,math
from PIL import Image,ImageOps
from anchors import OUT,ROOT,read,save,table

def movie(name):
    durations=[]; hashes=[]
    with Image.open(OUT/'review'/f'{name}.apng') as im:
        for i in range(im.n_frames):
            im.seek(i)
            timestamps=im.info['duration']
            durations.append(timestamps)
            hashes.append(hashlib.sha256(im.tobytes()).hexdigest())
    return durations,hashes

def layers(k,spec):
    sheets=[Image.open(OUT/spec[name]) for name in ('back','front')]
    assert all(im.mode=='RGBA' for im in sheets)
    lit=[]; worst=0; margins=[]
    for r in spec['poses']:
        if r['rect'] is None: continue
        x,y,w,h=r['rect']
        a,b=[im.crop((x,y,x+w,y+h)) for im in sheets]
        assert (w,h)==(256,192)
        alpha=Image.alpha_composite(a,b).getchannel('A')
        l,t,rr,bb=alpha.getbbox()
        margins.append(min(l,t,w-rr,h-bb))
        assert margins[-1]>0
        for grip in ('off','main'):
            u,v=map(round,r[grip])
            assert not b.crop((u-5,v-5,u+6,v+6)).getbbox(),(k,r['ms'],grip)
        for direction in (1,-1):
            u,v=r['tip']
            if direction<0:
                u=w-u
                alpha=ImageOps.mirror(alpha)
            dist=min(math.hypot(i+.5-u,j+.5-v) for i in range(int(u)-2,int(u)+3)
                     for j in range(int(v)-2,int(v)+3) if alpha.getpixel((i,j))>0)
            assert dist<=1,(k,r['ms'],dist)
            worst=max(worst,dist)
        lit.append(r['ms'])
    assert lit[-1]<=spec['segments'][-1]['start']
    return dict(active=len(lit),first=lit[0],last=lit[-1],margin=min(margins),max_tip_distance=round(worst,4))

def run():
    for path,digest in read(OUT/'inputs.json').items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,path
    ticks=table(OUT/'ticks.csv')
    checks={}
    for k,s in read(OUT/'timing.json')['actions'].items():
        stats=checks[k]=layers(k,s)
        d,hashes=movie(k+'-native')
        assert d==[r['hold'] for r in s['poses'] if r['hold']>0]
        assert sum(d)==s['end']
        assert movie(k+'-slow')==([t*4 for t in d],hashes)
        if s['stop']:
            i=next(i for i,r in enumerate(s['poses']) if r['ms']==s['event'])
            d[i]+=s['stop']
            assert movie(k+'-hit')==(d,hashes)
        for contact in [0,1]:
            rows=[r for r in ticks if r['action']==k and int(r['hit'])==contact]
            paused=sum(float(r['paused']) for r in rows)
            assert rows and abs(paused-contact*s['stop'])<.001
            frozen=[r for r in rows if r['freeze']=='1']
            for r in frozen:
                assert r['segment']=='strike' and float(r['ms'])+s['segments'][1]['start']==s['event']
            if contact:
                stats.update(frozen_ticks=[int(r['tick']) for r in frozen],pause_ms=round(paused,4))
    d,h=movie('combo'); assert sum(d)==570 and movie('combo-slow')==([ms*4 for ms in d],h)
    save('checks.json',checks)
    print(checks)

if __name__=='__main__': run()
