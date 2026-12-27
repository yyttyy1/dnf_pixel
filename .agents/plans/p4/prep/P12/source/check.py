"""Read the exported RGBA layers independently of the motion drawing sources."""
from hashlib import sha256
import json
from PIL import Image,ImageChops
from probe import OUT,NEXT,AGENTS,WORK,probe
from sample import BOOK,PALETTE,BY_KEY,select,snapshot,read,tint,layer,compose,pick


def simulation():
    samples,inputs=probe()
    for test,stem,n in [('jump','jump-normal',67),('wind','jump-wind',96),
                        ('blink','blink-cast',26),('hurt','hurt-ground',44)]:
        for i,r in enumerate(samples[test]):
            assert select(r)==((stem,i) if i<n else (None,0)),(test,i)
            view=snapshot(r)
            if i<n:
                assert view['tick']==i and view['draw']==(r['X'],r['Y']-r['JumpHeight'])
                assert view['key']==pick(stem,1,i)['key']
                if test=='blink':
                    assert r['Phased']==(5<=i<12)==(not view['visible'])
                    assert view['foot']==view['portals'][int(i>=7)]
    assert all(snapshot(r) is None for r in samples['wind-only'])
    assert [i for i,r in enumerate(samples['blink-stone']) if not r['HurtMs']]==list(range(5,12))
    for i,r in enumerate(samples['blink-stone']):
        view=snapshot(r)
        if 5<=i<12:
            assert not view['visible'] and r['Phased'] and len(view['portals'])==2
        else:
            assert not r['Blink'] and view['visible'] and not view['portals'] and select(r)==('hurt-ground',0)
    for test,start in [('air',24),('late',52)]:
        for i,r in enumerate(samples[test][start:start+44]):
            assert select(r)==('hurt-air' if i+start<67 else 'hurt-ground',i)
            assert snapshot(r)['draw']==(r['X'],r['Y']-r['JumpHeight'])
    for i,r in enumerate(samples['turn'][:67]):
        assert snapshot(r)['key']==pick('jump-normal',1 if i<26 else -1,i)['key']
    for test in ('blink','jump','wind','hurt','air','down'):
        before,after=samples['retry-'+test]
        assert snapshot(before) and snapshot(after) is None and before['RunId']!=after['RunId']
        if test=='down':
            assert before['IsJumping'] and snapshot(before)['draw']==(before['X'],before['Y'])
            assert select(before)==('down-defeated',0)
    for seq in samples.values():
        expected=[snapshot(row) for row in seq]
        assert expected==[snapshot(row) for row in reversed(seq)][::-1]
    for path in (AGENTS/'art/production-v1/summoner-v01/C3/source/model.py',NEXT/'J38/source/poses.py',
                 NEXT/'J48/source/staves.py',NEXT/'J48/index.json',NEXT/'J55/palette.json'):
        inputs[path.relative_to(AGENTS).as_posix()]=sha256(path.read_bytes()).hexdigest()
    write('inputs.json',inputs)
    return dict(samples=sum(map(len,samples.values())),runs=len(samples),blinkPass=[5,6,7,8,9,10,11],
                blinkInterrupted=19,transferTick=7,airborne=[67,96],hurtTicks=44,retries=6,
                traceSHA256=sha256((WORK/'probe/samples.jsonl').read_bytes()).hexdigest())


def write(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')


def art():
    model=json.loads((NEXT/'J48/index.json').read_bytes())
    for field in ('weapons','ground','pivot','width','height'): assert BOOK[field]==model[field]
    palette=json.loads((NEXT/'J55/palette.json').read_bytes())
    assert PALETTE['tones']==palette['tones'] and PALETTE['maps']['summoner']==palette['maps']['summoner']
    tones=PALETTE['maps']['summoner']
    colors={tuple(bytes.fromhex(h[1:]))+(255,) for h in tones['original']}
    masks=PALETTE['masks']['summoner']
    assert set(masks)=={'P12/'+r[slot] for r in BY_KEY.values() for slot in ('body','hands')}
    assert len(BY_KEY)==len(BOOK['frames'])==120 and len(BOOK['clips'])==12
    seen=set()
    for clip,track in BOOK['clips'].items():
        clock=0
        for n,key in enumerate(track['frames']):
            r=BY_KEY[key]
            assert key==r['id']==f'summoner/battle/{clip}/{n:02}' and key not in seen
            seen.add(key)
            assert clock==r['tick'] and r['durationTicks']>0 and r['dy']==r['dx']==0
            assert abs(r['ms']*.12-clock)<1e-7 and abs(r['durationMs']*.12-r['durationTicks'])<1e-7
            assert (r['side'],r['action'],r['outcome'])==(track['side'],track['action'],track['outcome'])
            clock+=r['durationTicks']
        assert clock==track['ticks']
    assert seen==set(BY_KEY)
    atoms=read('parts.json')
    with Image.open(OUT/atoms['image']) as atlas: sheet=atlas.copy()
    used,files=set(),set()
    visible={w['id']:[] for w in BOOK['weapons'] if w['id']!='none'}
    minSlit=999
    skinCount=0
    def blank(): return Image.new('RGBA',(256,192))
    def png(path):
        files.add(path)
        m=layer(path)
        assert m.size==(256,192) and m.mode=='RGBA' and not any(m.getchannel(3).histogram()[1:255])
        return m
    for key,r in BY_KEY.items():
        parts={}
        for i in r['stack']:
            piece=atoms['pieces'][i]
            used.add(i)
            x,y,w,h=piece['rect']
            m=blank()
            m.paste(sheet.crop((x,y,x+w,y+h)),piece['xy'])
            parts[piece['name']]=m
        mask=png(r['aperture']).getchannel(3) if r['aperture'] else Image.new('L',(256,192),255)
        reconstructed={'body':blank(),'hands':blank()}
        slot='body'
        for name,m in parts.items():
            if name=='focus':slot='hands'
            else: reconstructed[slot].alpha_composite(m)
        assert list(parts).index('palm')==list(parts).index('focus')+1
        assert parts['nearBoot'].getbbox()[3]==r['joints']['nearSole'][1]
        assert parts['farBoot'].getbbox()[3]==r['joints']['farSole'][1]
        assert r['gripMain']==r['joints']['nearHand'] and r['gripOff'] is None
        assert r['gesture']==r['joints']['farHand']==r['effect']['gesture']
        assert r['joints']['root']==r['effect']['ground']==BOOK['ground']
        grip=tuple(r['gripMain'])
        for slot,m in reconstructed.items():
            source=png(r[slot])
            assert Image.composite(m,blank(),mask).tobytes()==source.tobytes(),key
            assert tint(r[slot],'original').tobytes()==source.tobytes()
            exp=parts['expression'].load()
            a,b,c,d=source.getbbox() or (0,0,0,0)
            pix=source.load()
            expected={256*y+x for y in range(b,d) for x in range(a,c)
                      if pix[x,y] in colors and not (slot=='hands' and exp[x,y][3])}
            runs=masks['P12/'+r[slot]]
            actual=[i for offset,n in zip(runs[::2],runs[1::2]) for i in range(offset,offset+n)]
            assert actual==sorted(expected),key
            skinCount+=len(actual)
            for tone in tones:
                m=tint(r[slot],tone)
                assert m.getchannel(3).tobytes()==source.getchannel(3).tobytes()
                if tone!='original':
                    diff=ImageChops.difference(m,source).convert('RGB')
                    dr,dg,db=diff.split()
                    changed=ImageChops.lighter(ImageChops.lighter(dr,dg),db)
                    assert changed.histogram()[0]==256*192-len(actual)
                    assert all(changed.getpixel((i%256,i//256)) for i in actual)
        b,f=layer(r['body']),layer(r['hands'])
        if r['visible']:
            assert f.getpixel(grip)==parts['palm'].getpixel(grip) and f.getpixel(grip)[3]==255,key
            assert max((m.getbbox() or (0,0,0,0))[3] for m in (b,f))<=180,key
        else: assert not b.getbbox() and not f.getbbox()
        versions=set()
        for item,w in r['weapons'].items():
            m=png(w['image'])
            if item=='worn_staff': assert m.tobytes()==Image.composite(parts['focus'],blank(),mask).tobytes()
            assert w['tip']==w['bow'] and r['effect']['byWeapon'][item]==(w['tip'] or r['gesture'])
            out=compose(r,item)
            versions.add(sha256(out.tobytes()).digest())
            assert out.getpixel(grip)==f.getpixel(grip)
            if item=='none' or not r['visible']:
                assert m.tobytes()==blank().tobytes() and out.tobytes()==Image.alpha_composite(b,f).tobytes()
                if item=='none': assert w['tip']==w['teeth']==None
                continue
            assert m.getpixel(grip)[3]==255 and m.getbbox()[3]<180,(item,key)
            count=ImageChops.subtract(m.getchannel(3),f.getchannel(3)).histogram()[255]
            if r['aperture']:
                minSlit=min(minSlit,count)
                assert count>=40,(item,key,count)
            else:
                assert count>=100,(item,key,count)
                assert m.getpixel(tuple(w['bow']))[3]==255,(item,key)
                x,y=w['teeth']
                assert m.crop((x-1,y-1,x+2,y+2)).getbbox()
                visible[item].append(count)
        assert len(versions)==(5 if r['visible'] else 1),key
    assert files=={p.relative_to(OUT).as_posix() for p in (OUT/'layers').rglob('*.png')}
    assert used==set(range(len(atoms['pieces'])))
    return dict(clips=len(BOOK['clips']),frames=len(BY_KEY),files=len(files),pieces=len(used),
                composites=len(BY_KEY)*5,skinApplications=len(BY_KEY)*2*len(tones),skinPixels=skinCount,
                apertureMinVisiblePixels=minSlit,minVisiblePixels={item:min(v) for item,v in visible.items()})


if __name__=='__main__':
    checks=dict(simulation=simulation(),art=art())
    write('checks.json',checks)
    print(checks)
