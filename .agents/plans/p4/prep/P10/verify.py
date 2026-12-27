"""Read the shipped paths, compare with J16 and verify both hands and clocks offline."""
import sys
sys.dont_write_bytecode = True
from collections import Counter
from hashlib import sha256
from PIL import Image, ImageOps
from source import (J14, J16, J14_SIZE, SIZE, RES, DAY, REC, NEXT, OUT, C, delta, alpha, load,
                    empty, stack, take, shift, originals, read, table, json, crossing)
from view import (ROWS, TONES, WEAPONS, PALETTE, png, scene, person, pieces, ghost, sparkle)


def same(a,b,label):
    mismatch = delta(a,b)
    assert not mismatch.getbbox(), (label,mismatch.getbbox(),mismatch.histogram()[255])


def timing():
    refs=originals()
    assert len(ROWS)==len(set(r['key'] for r in ROWS))==87
    assert [r['source'] for r in ROWS]==refs
    for r,ref in zip(ROWS,refs,strict=True):
        assert r['key']==ref['key']
        for k in ('gripMain','gripOff','guard','tip','pommel','gesture'):
            p = ref.get(k)
            assert r[k]==([a+b-c for a,b,c in zip(p,r['foot'],ref['foot'])] if p else None)
    for j,n in enumerate((27,27,36)):
        rows = ROWS[8*j:8*j+8]
        for t in range(1,n):
            selected, = [r for r in rows if r['firstTick']<=t<=r['lastTick']]
            expected = [0,0,0,1,1]+[2]*4+[3]*3+[4]*4+[5]*3+[6]*((n-18)//2)
            assert selected['frame']==(expected[t-1] if t<=len(expected) else 7)
            assert selected['onHitStopTicks']==((5 if j==2 else 2) if 6<=t<=19 else 0)
        assert abs(sum(r['holdMs'] for r in rows)-(n-1)*1000/120)<.0001
    clips=read(RES/'j14/motions.json')['clips']
    assert len(clips)==12
    assert [r['slot'] for r in ROWS[24:]]==list(range(63))
    for m in clips:
        group=[r for r in ROWS[24:] if (r['skill'],r['segment'])==(m['skill'],m['segment'])]
        for ms in range(m['duration']):
            expected=m['start']+sum(t<=ms+.0001 for t in m['ms'])-1
            selected,=[r for r in group if r['ms']<=ms<r['ms']+r['holdMs']]
            assert selected['slot']==expected
    contacts=[(r['actionMs'],r['hitstopMs']) for r in ROWS[24:] if r['hitstopMs']]
    assert contacts==[(210,30),(390,40),(100,45),(440,85),(260,25),(420,25),(580,45)]
    return contacts


def atlas(sheet, n, size, cols):
    x,y=n%cols*size[0],n//cols*size[1]
    return sheet.crop((x,y,x+size[0],y+size[1]))


def legacy_cut(r, sheet, look):
    n = r['frame']
    group,time = r['source']['source'].split('/')
    tag = time.zfill(3)
    root = REC/group
    old = load(root/f'frames/{tag}.png' if group=='H9' else root/f'pixel/{tag}/Full.png')
    if look=='sleeve':
        mod=DAY/f'H11/parts/{group}/{tag}'
        old.paste(load(mod/'UpperBody.png'),mask=alpha(load(mod/'masks/UpperBody.png')))
    fx = r['fx']
    im=png(fx['back']).copy()
    if fx['ghost']: im.alpha_composite(ghost(old,fx['ghost']),tuple(fx['ghost']['offset']))
    im.alpha_composite(old)
    same(im,atlas(sheet,(r['crossing']-1)*8+n,SIZE,8),r['id'])


def legacy_j14(r,sheet,look,parts):
    pose,=[p for p in J14.tracks[r['skill'][10:]] if p[0]==r['actionMs']]
    _,l,z,x,h,tx,ty,bx,by,st=pose
    assert r['gripOff'] is None and r['gesture']==[128+bx,180-by]
    b=J14.body(look,l,z,(x,h),(tx,ty),(bx,by),st)
    bare=shift(stack(b['legs'],b['upper'],b['head'],b['face']))
    same(person(r,parts),bare,(r['id'],'unarmed'))
    # Old J14 painted over the palm outline, except the inner 4px disc.
    # Temporarily collapse the hand into body to test its original ordering.
    bg=png(r['fx']['back']).copy() if r['fx']['back'] else empty(J14_SIZE)
    def light(name):
        path=r['fx'][name]
        if path: bg.alpha_composite(png(path))
    bg.alpha_composite(bare,(-28,-2))
    light('front');light('overHands')
    if r['fx']['tipLight']: bg.alpha_composite(sparkle(r,r['tip']))
    bg.alpha_composite(b['weapon'])
    same(bg,atlas(sheet,r['slot'],J14_SIZE,6),(r['id'],look,'J16'))
    return bare


def source_check():
    with Image.open(REC/'H5/pixel/000/masks/Weapon.png') as mask:
        assert not C.multiply(mask,alpha(shift(J14.portrait))).getbbox()
    for g,leg in zip((7,8),J14.legs):
        same(load(REC/f'H{g}/pixel/000/Body.png').crop((98,141,158,180)),leg,'leg')
    for look in ('base','sleeve'):
        cut=load(RES/f'mobility/cut-{look}.png')
        skill=load(RES/f'j14/{look}.png')
        for r in ROWS:
            parts=pieces(r,look,'none')
            if 'crossing' in r:
                legacy_cut(r,cut,look)
                group,t=r['source']['source'].split('/')
                same(person(r,parts),crossing(int(group[1]),float(t))[0][look],r['id'])
            else: legacy_j14(r,skill,look,parts)


def inspect_sword(r,k,w):
    assert not sum(alpha(w).histogram()[1:255]) and w.size==SIZE
    if k=='none':
        assert not w.getbbox()
        return
    a=r['weapons'][k]
    assert a['mountMain']==r['gripMain'] and a['mountOff']==r['gripOff']
    assert a['guard']==r['guard'] and a['pommel']==r['pommel']
    for key in ('mountMain','mountOff','guard','pommel','tip'):
        if a[key] is not None: assert w.getpixel(a[key])[3]==255
    l,t,u,v=w.getbbox()
    assert l>0 and t>0 and u<256 and v<=180
    m=alpha(w).load()
    points={(x,y) for y in range(t,v) for x in range(l,u) if m[x,y]}
    todo=[tuple(a['guard'])]
    while todo:
        x,y=todo.pop()
        if (x,y) in points:
            points.remove((x,y))
            todo.extend((x+i,y+j) for i in range(-1,2) for j in range(-1,2))
    assert not points,(r['id'],k,'floating pixels')


def check_skin():
    masks=PALETTE['masks']['swordsman']
    paths={'P10/'+p for r in ROWS for p in [r['hands'],r['body'],*[v for pair in r['sleeves'].values() for v in pair.values()]]}
    assert paths==set(masks)
    total=0
    for path,spans in masks.items():
        name=path[4:]
        src=png(name)
        assert src.size==SIZE and not sum(alpha(src).histogram()[1:255])
        mask=bytearray(256*192)
        for start,n in zip(spans[::2],spans[1::2],strict=True):
            assert 0<=start<start+n<=len(mask) and not any(mask[start:start+n])
            mask[start:start+n]=bytes([255])*n
            total+=n
        for tone in TONES[1:]:
            alt=png(name,tone)
            assert alpha(src).tobytes()==alpha(alt).tobytes()
            assert delta(src,alt).tobytes()==mask, (tone,path)
    return total


def verify():
    stats=Counter()
    digest=sha256()
    concealed,overlap=[],[]
    for r in ROWS:
        name=r['id']
        fx=r['fx']
        for path in fx.values():
            if isinstance(path,str):
                assert png(path).size==tuple(r['source']['canvas'])
                stats['fxLayers']+=1
        for k in ('ghost','tipLight','overHands'):
            if fx.get(k):stats[k]+=1
        for k,a in r['weapons'].items():inspect_sword(r,k,png(a['image']))
        for look in ('base','sleeve'):
            bare=person(r,pieces(r,look,'none'))
            stats['unarmed']+=1
            for p in ('gripMain','gripOff'):
                if r[p] is not None:
                    assert bare.getpixel(r[p])[3]
                    if look=='base' and not png(r['hands']).getpixel(r[p])[3]:concealed.append([name,p])
            hashes=set()
            for k in WEAPONS:
                parts=pieces(r,look,k)
                im=person(r,parts)
                changed=delta(im,bare)
                assert not C.subtract(changed,alpha(parts[-1])).getbbox()
                assert not C.multiply(changed,alpha(parts[3])).getbbox()
                hashes.add(sha256(im.tobytes()).digest())
                tip=r['weapons'][k]['tip']
                full=scene(r,parts,tip)
                reflected=scene(r,parts,tip,True)
                same(reflected,ImageOps.mirror(full),(name,k,'flip'))
                digest.update(full.tobytes());digest.update(reflected.tobytes())
                stats['compositions']+=2
            if len(hashes)<5:overlap.append([name,look,len(hashes)])
    assert concealed==[['cut2_6','gripMain'],['cut2_6','gripOff'],['cut2_7','gripMain']]
    stats['poses']=len(ROWS)
    stats['skinPixels']=check_skin()
    stats['bodyAndWeaponLayers']=len(list((OUT/'parts').rglob('*.png')))
    report=dict(stats,contacts=timing(),j16Exact=174,concealedGrips=concealed,indistinguishable=overlap,digest=digest.hexdigest())
    source_check()
    (OUT/'verification.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print(report)


if __name__=='__main__':verify()
