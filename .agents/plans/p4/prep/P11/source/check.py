"""Read the published files independently. Never calls the rendering functions."""
import json
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from PIL import Image, ImageChops

OUT=Path(__file__).resolve().parents[1]
NEXT=OUT.parents[1]/'next'
J21=NEXT/'J21/Assets/Campaign/Runtime/Combat'
MODEL=NEXT.parents[2]/'art/production-v1/summoner-v01/C3/source/model.py'


def read(file):return json.loads(file.read_bytes())


def rgb(value):return '#'+bytes(value[:3]).hex()


def validate_time(index):
    # These are guardrails against a later input revision, not execution of C#.
    clocks=(J21/'SummonPact.cs').read_text(encoding='utf8')
    logic=(J21/'SummonBattle.cs').read_text(encoding='utf8')
    for s in ('Duration = 13 * 120, Renewal = 3 * 120, Confirm = 36',
              'WardTime = 108, PerfectTime = 18','holdAge[slot] = 1;',
              'if (!release && !down) holdAge[slot]++;','confirmed = !release;'):
        assert s in clocks,s
    for s in ('s.Hand = s.Cast = 40;', 's.Burst = 50;', 's.Attack[i] = 62;',
              'front && s.Ward > SummonPact.WardTime - SummonPact.PerfectTime',
              '"cast_and_summon" : "intercept"','"pursuit" : bash ? "bash" : "summon"',
              'Order("basic", "cast")','Order("rally", "cast")','Order("ward", "cast")'):
        assert s in logic,s
    assert logic.count('s.Cast = 60;')==2
    duration={'basic-cast':40,'ward-cast':108,'guard-perfect':30,'guard-success':24,'rally-cast':60}
    for action,outcomes in [('ember','summon pursuit renew'),('mist','cast_and_summon intercept renew'),
                            ('stone','summon bash renew')]:
        for out in outcomes.split(): duration[action+'-'+out]=60
    for action in ('rally','ember','mist','stone'):duration[action+'-hold']=35
    rows={r['key']:r for r in index['frames']}
    seen=set()
    ticks=0
    for name,end in duration.items():
        action,outcome=name.split('-')
        tracks=[]
        for direction,side in [('right',1),('left',-1)]:
            clip=name+'-'+direction
            data=index['clips'][clip]
            assert data['ticks']==end and data['side']==side
            cue=data['cue']
            if outcome=='hold':assert cue['kind'] is None and cue['fireTick'] is None
            else:
                event='summon.guard.success' if action=='guard' else 'summon.command.'+action
                assert (cue['kind'],cue['outcome'],cue['fireTick'])==(event,outcome,0)
            samples=[]
            for i,key in enumerate(data['frames']):
                r=rows[key]
                assert key==r['id']==f'summoner/battle/{clip}/{i:02}' and key not in seen
                seen.add(key)
                assert (r['clip'],r['side'],r['action'],r['outcome'])==(clip,side,action,outcome)
                assert r['tick']==len(samples) and r['durationTicks']>0
                for unit,ms in [('tick','ms'),('durationTicks','durationMs')]:
                    assert abs(r[ms]*.12-r[unit])<1e-10
                samples.extend([i]*r['durationTicks'])
            assert len(samples)==end
            if name=='ward-cast':assert samples[17]!=samples[18]
            if name=='rally-cast':assert samples[49]!=samples[50]
            tracks.append(samples)
            ticks+=len(samples)
        assert tracks[0]==tracks[1]
    assert len(seen)==len(index['frames']) and len(index['clips'])==2*len(duration)
    return ticks


def check():
    index=read(OUT/'index.json')
    ticks=validate_time(index)
    j48=read(NEXT/'J48/index.json')
    for k in ('weapons','width','height','ground','pivot'):assert index[k]==j48[k]
    colors=read(OUT/'palette.json')
    base=read(NEXT/'J55/palette.json')
    maps=colors['maps']['summoner']
    assert maps==base['maps']['summoner'] and colors['tones']==base['tones']
    masks=colors['masks']['summoner']
    parts=read(OUT/'parts.json')
    with Image.open(OUT/'parts.png') as im:sheet=im.copy()
    files=set()
    used=set()
    skin_count=Counter()
    visible={w['id']:[] for w in index['weapons'] if w['id']!='none'}

    @lru_cache(maxsize=64)
    def layer(path):
        file=OUT/path
        assert file.resolve().is_relative_to(OUT/'layers')
        files.add(path)
        with Image.open(file) as im:
            assert im.size==(256,192) and im.mode=='RGBA' and not any(im.getchannel(3).histogram()[1:255])
            return im.copy()

    def mask_check(path,exp):
        runs=masks['P11/'+path]
        expected=set()
        m=layer(path)
        x,y,w,h=m.getbbox()
        for b in range(y,h):
            for a in range(x,w):
                pixel=m.getpixel((a,b))
                if exp and exp.getpixel((a,b))[3]:continue
                if pixel[3] and rgb(pixel) in maps['original']:
                    expected.add(b*256+a)
                    skin_count[rgb(pixel)]+=1
        actual=[i for offset,n in zip(runs[::2],runs[1::2]) for i in range(offset,offset+n)]
        assert actual==sorted(expected),path

    def blank():return Image.new('RGBA',(256,192))
    for row in index['frames']:
        key=row['key']
        grip=tuple(row['gripMain']); gesture=tuple(row['gesture'])
        assert row['gripOff'] is None and row['gripMain']==row['joints']['nearHand']
        assert row['gesture']==row['joints']['farHand']==row['effect']['gesture']
        assert row['joints']['root']==index['ground']==row['effect']['ground']
        back=layer(row['body']); front=layer(row['hands'])
        channels={}
        rear,fore=blank(),blank()
        dst=rear
        for part in row['stack']:
            used.add(part)
            entry=parts['pieces'][part]
            assert entry['slot'] in ('Head','Expression','UpperBody','LowerBody','Weapon')
            name=entry['name']
            x,y,w,h=entry['rect']
            image=channels[name]=blank()
            image.paste(sheet.crop((x,y,x+w,y+h)),entry['xy'])
            if name=='focus': dst=fore
            else: dst.alpha_composite(image)
        assert rear.tobytes()==back.tobytes() and fore.tobytes()==front.tobytes(),key
        assert channels['palm'].getpixel(grip)==front.getpixel(grip) and front.getpixel(grip)[3],key
        assert not ImageChops.multiply(channels['gesture'].getchannel(3),channels['crown'].getchannel(3)).getbbox()
        assert channels['gesture'].getpixel(gesture)[3],key
        mask_check(row['body'],None)
        mask_check(row['hands'],channels['face'])
        versions=set(); outlines=set()
        for item,info in row['weapons'].items():
            gear=layer(info['image'])
            final=back.copy()
            final.alpha_composite(gear); final.alpha_composite(front)
            assert final.getpixel(gesture)==channels['gesture'].getpixel(gesture)
            assert final.getpixel(grip)==front.getpixel(grip)
            versions.add(sha256(final.tobytes()).digest())
            target=row['effect']['byWeapon'][item]
            if item=='none':
                assert gear.tobytes()==bytes(256*192*4) and target==row['gesture']
                assert info['tip']==info['teeth']==info['bow']==None
                assert final.tobytes()==Image.alpha_composite(rear,fore).tobytes()
                continue
            if item=='worn_staff':assert channels['focus'].tobytes()==gear.tobytes()
            x,y,u,v=gear.getbbox()
            assert 0<x<u<256 and 0<y<v<180 and gear.getpixel(grip)[3]==255,key
            assert target==info['tip']==info['bow']
            x,y=info['teeth']
            assert gear.crop((x-1,y-1,x+2,y+2)).getbbox(),key
            alpha=ImageChops.subtract(gear.getchannel(3),front.getchannel(3))
            assert alpha.getpixel(tuple(target))==255 and not alpha.getpixel(grip),key
            visible[item].append(alpha.histogram()[255])
            outlines.add(sha256(alpha.tobytes()).digest())
        assert len(outlines)==4 and len(versions)==5,key
    assert len(used)==len(parts['pieces'])
    assert files=={file.relative_to(OUT).as_posix() for file in (OUT/'layers').rglob('*.png')}
    assert set(masks)=={'P11/'+r[k] for r in index['frames'] for k in ('body','hands')}
    for source in skin_count:
        for name,row in maps.items():assert (row[source]==source)==(name=='original')
    mins={item:min(counts) for item,counts in visible.items()}
    assert min(mins.values())>=100
    report=dict(clips=len(index['clips']),ticksCovered=ticks,frames=len(index['frames']),
                layerPNGs=len(files),compositions=5*len(index['frames']),independentPieces=len(used),
                skinMaskPaths=len(masks),skinPixelsByColorAcrossFrames=skin_count,
                minVisibleStaffPixels=mins,hiddenBow=0,uncoveredGrip=0,gestureFaceOverlap=0,
                unarmedMatchesCleanBody=True,distinctEquipmentSilhouettes=4)
    sources=[J21/'SummonPact.cs',J21/'SummonBattle.cs',J21.parent/'Adventure/SummonArt.cs',
             NEXT/'J46/matrix.md',NEXT/'J46/contract.md',MODEL,NEXT/'J38/source/poses.py',
             NEXT/'J48/index.json',NEXT/'J48/source/staves.py',NEXT/'J55/palette.json',
             NEXT/'J55/apply.js',NEXT/'J55/build.py']
    print(report)
    for file,data in [('checks.json',report),('inputs.json',{
            p.relative_to(OUT.parents[3]).as_posix():sha256(p.read_bytes()).hexdigest() for p in sources})]:
        (OUT/file).write_text(json.dumps(data,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':check()
