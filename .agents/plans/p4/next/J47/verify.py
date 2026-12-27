"""Read exported files back, recomposite by slot, and measure pixels. No game imports."""
from hashlib import sha256
import json
from PIL import ImageOps, ImageChops as C
from build import OUT, SIZE, I1, H7, IDLE, POSES, NAMES, SLEEVES, read, load, alpha, diff, stack, idle_body, cell

def compose(body,cuff,weapon,hands,behind,flip=False):
    layers=[body,cuff['back'],cuff['front'],hands]
    layers.insert(0 if behind else 2,weapon)
    return stack(*[ImageOps.mirror(i) if flip else i for i in layers])

def assets(f):
    def png(path):
        im=load(OUT/path)
        assert im.mode=='RGBA' and im.size==SIZE and not sum(alpha(im).histogram()[1:255]),path
        return im
    sleeves={k:{z:png(file) for z,file in pair.items()} for k,pair in f['sleeves'].items()}
    swords={k:png(item['image']) for k,item in f['weapons'].items()}
    return png(f['body']),sleeves,swords,png(f['hands'])

def px(m):return m.histogram()[255]
def same(a,b,where):
    delta=C.difference(a,b) if a.mode=='L' else diff(a,b)
    assert not delta.getbbox(),(where,delta.getbbox(),px(delta))

def verify():
    index=read(OUT/'index.json')
    script=(OUT/'index.js').read_text('utf-8').strip()
    assert json.loads(script.removeprefix('window.J47 = ').removesuffix(';'))==index
    assert index['ground']==[128,179.5] and index['pivot']==[128,192] and index['ppu']==32
    frames=index['frames'];timeline=frames[1:]
    assert len(timeline)==36 and timeline[0]['ms']==0 and timeline[-1]['ms']==520
    assert all(a['ms']+a['holdMs']==b['ms'] for a,b in zip(timeline,timeline[1:]))
    assert sum(f['holdMs'] for f in timeline)==520
    assert [(f['ms'],f['hitstopMs']) for f in timeline if f['hitstopMs']]==[(249,70)]
    records=[];holds=0;empty_foreground=[];axis_checks=0;mirror_count=0;signature=sha256()
    for frame,pose in zip(frames,[None]+POSES,strict=True):
        tag=frame['id'];t=frame['ms'];behind=frame['weaponBehind']
        assert behind==(pose is not None and t<=205)
        base,sleeves,weapons,hands=assets(frame)
        assert not weapons['none'].getbbox()
        if not hands.getbbox():empty_foreground.append(t)
        assert set(weapons)==set(NAMES)|{'none'} and set(sleeves)==set(SLEEVES)
        if pose:
            a={**pose['joints'],**pose['measured']}
            assert t==pose['time_ms'] and frame['holdMs']==pose['hold_ms']
            bare=load(H7/f'pixel/{t:03}/Body.png')
        else:
            a=IDLE['anchors'];bare=idle_body()[0]['base']
            patch=load(I1/'parts/reveal.png')
            assert not C.subtract(alpha(patch),cell('masks/Weapon')).getbbox()
        assert [frame['gripMain'],frame['gripOff']]==[a['Grip_Main'],a['Grip_Off']]
        assert all(xy==a[key] for key,xy in frame['feet'].items())
        outfits={}
        for sk,cuff in sleeves.items():
            views={}
            for wk,w in weapons.items():
                im=compose(base,cuff,w,hands,behind);views[wk]=im
                reflected=compose(base,cuff,w,hands,behind,True)
                same(reflected,ImageOps.mirror(im),(tag,sk,wk,'mirror'))
                mirror_count+=1;signature.update(im.tobytes());signature.update(reflected.tobytes())
            outfits[sk]=views
            if sk=='base':same(views['none'],bare,(tag,'remove sword'))
            if not pose and sk=='base':
                for wk in NAMES:
                    same(views[wk],load(I1/f'held/{wk}.png'),(tag,wk,'I1'))
                    same(weapons[wk],load(I1/f'parts/{wk}.png'),(tag,wk,'I1 raw'))
                    same(C.subtract(alpha(weapons[wk]),alpha(hands)),load(I1/f'masks/{wk}.png'),(tag,wk,'I1 mask'))
            # The only pixels changed by equipping are on the new weapon. The
            # complete body (including covered knees/boots) comes back on removal.
            for wk,im in views.items():
                changed=diff(im,views['none'])
                assert not C.subtract(changed,alpha(weapons[wk])).getbbox(),(tag,sk,wk)
                assert not C.multiply(changed,alpha(hands)).getbbox(),(tag,sk,wk,'finger')
                if wk!='none' and t in (0,249,520):assert changed.getbbox()
        replacements={};widths={}
        for wk,w in weapons.items():
            sleeve_delta=diff(*(v[wk] for v in outfits.values()))
            assert sleeve_delta.getbbox() and not C.multiply(sleeve_delta,alpha(hands)).getbbox()
            assert not C.subtract(sleeve_delta,diff(*(v['none'] for v in outfits.values()))).getbbox()
            if not behind:assert not C.multiply(sleeve_delta,alpha(w)).getbbox()
            assert not sleeve_delta.crop((0,160,256,192)).getbbox()
            if wk=='none':continue
            meta=frame['weapons'][wk];assert meta['guard']==a['Guard']
            flipped=ImageOps.mirror(w)
            for xy in (a['Grip_Main'],a['Grip_Off'],meta['tip'],meta['guard'],meta['pommel']):
                if xy is None:continue
                x,y=xy
                assert w.getpixel((x,y))[3]==255 and flipped.getpixel((255-x,y))==w.getpixel((x,y))
                axis_checks+=1
            for point in (a['Grip_Main'],a['Grip_Off']):
                if point is None:continue
                assert bare.getpixel(point)[3]==255
                if t in (0,249):assert hands.getpixel(point)[3]==255
                holds+=1
            left,top,right,bottom=w.getbbox();assert left>0 and top>0 and right<256 and bottom<192
            widths[wk]=right-left
            replacements[wk]=px(diff(outfits['base'][wk],bare))
        if tag in ('i00','x249'):
            assert len({alpha(weapons[k]).tobytes() for k in NAMES})==4
        records.append(dict(id=tag,weaponChangedPx=replacements,widthPx=widths,
                            sleeveChangedPx=px(diff(outfits['base']['none'],outfits['sleeve']['none']))))
    assert empty_foreground==[340,350,356,362,368,373]
    report=dict(poses=len(frames),png=len(list((OUT/'parts').rglob('*.png'))),combinations=mirror_count,
                mirrorPairs=mirror_count,durationMs=520,hitMs=249,hitDurationMs=590,
                restoredBareBodies=len(frames),idleI1Exact=4,gripChecks=holds,weaponPointChecks=axis_checks,
                guardInFrontOfBothHandsMs=empty_foreground,rgbaDigest=signature.hexdigest(),frames=records)
    (OUT/'verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf-8')
    print({k:v for k,v in report.items() if k!='frames'})

if __name__=='__main__':verify()
