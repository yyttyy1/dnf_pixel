"""Read back disk exports and compare with IdleV2, the source swatches and Item.csv."""
from hashlib import sha256
from itertools import combinations
from math import dist
from PIL import ImageOps
from review import slot,stage,tiny,zoom
from build import *

EXPECTED = {'worn_sword':('旧制短剑','common'), 'watchman_blade':('巡林人短刃','common'),
            'tempered_blade':('暮铁长剑','rare'), 'gatebreaker_edge':('断门锋','epic')}
def digest(p):return sha256(p.read_bytes()).hexdigest()
def alpha(im):return im.getchannel('A')
def pixels(m):return m.histogram()[255]
def check(im,size=SIZE):
    assert im.mode=='RGBA' and im.size==size
    a=alpha(im)
    assert {k for _,k in a.getcolors()}=={0,255}
    x,y,r,b=a.getbbox()
    assert min(x,y,size[0]-r,size[1]-b)>=1
    assert ImageOps.mirror(a).getbbox()==(size[0]-r,y,size[0]-x,b)
    return (x,y,r,b)

def single_piece(im):
    a=alpha(im)
    pts={(x,y) for y in range(im.height) for x in range(im.width) if a.getpixel((x,y))}
    work=[pts.pop()]
    while work:
        x,y=work.pop()
        for i in (-1,0,1):
            for j in (-1,0,1):
                if (x+i,y+j) in pts:
                    pts.remove((x+i,y+j));work.append((x+i,y+j))
    assert not pts,'detached cluster'

def changed(a,b):
    return sum(pa!=pb for pa,pb in zip(a.get_flattened_data(),b.get_flattened_data(),strict=True))

def main():
    assert list(ROWS)==list(ART)==list(EXPECTED)
    assert POSE['slot']==38 and POSE['hold_ms']==700 and ANCHORS['Grip_Main']==[111,149]
    assert ANCHORS['Guard']==[114,154] and ANCHORS['Grip_Off'] is None
    assert {r['Id'] for r in csv.DictReader(TABLE.open(encoding='utf-8-sig')) if r['Slot']=='weapon'}==set(EXPECTED)
    for folder in ('png','held','masks','parts'):
        extras={'reveal'} if folder=='parts' else set()
        assert {p.stem for p in (OUT/folder).glob('*.png')}==set(ART)|extras
    base=cell('base.png')
    raw=Image.open(SOURCE).convert('RGBA')
    padded=new(); padded.alpha_composite(raw,(64,64))
    assert not changed(base,padded)
    old=cell('masks/Weapon.png')
    body=base.copy(); body.paste((0,0,0,0),(0,0,*SIZE),old)
    patch=Image.open(OUT/'parts/reveal.png')
    assert not C.subtract(alpha(patch),old).getbbox()
    body.alpha_composite(patch)
    # The hand cutout is the intersection of this local window and the original arm.
    hand=Image.new('L',SIZE)
    hand.paste(cell('masks/UpperBody.png').crop((104,138,117,155)),(104,138))
    page=Image.open(OUT/'checks/overview.png').convert('RGB')
    comparison=Image.open(OUT/'checks/compare.png').convert('RGB')
    original=dist(ANCHORS['Guard'],ANCHORS['Tip'])
    report=dict(inputs={p.relative_to(ROOT).as_posix():digest(p) for p in
                        [TABLE,U1,SOURCE,DAY/'manifest.json',DAY/'base.png',DAY/'masks/Weapon.png',DAY/'masks/UpperBody.png']},
                original=POSE, original_guard_tip_px=round(original,2),
                old_sword_mask=pixels(old), reveal_px=pixels(alpha(patch)),items={},pairs=[])
    rows=[];sprites={}
    for i,key in enumerate(ART):
        row=ROWS[key]
        assert (row['Name'],row['Rarity'])==EXPECTED[key] and row['Kind']=='equipment'
        icon_path=OUT/f'png/{key}.png'
        icon=Image.open(icon_path); blade=Image.open(OUT/f'parts/{key}.png')
        mask=Image.open(OUT/f'masks/{key}.png'); full=Image.open(OUT/f'held/{key}.png')
        bounds=check(icon,(24,24)); check(blade); area=check(full)
        single_piece(icon); single_piece(blade)
        for img in (icon,blade):
            assert all(c in SWATCH.values() or c[3]==0 for n,c in img.getcolors())
        for img,blocks in [(icon,ART[key][:1]),(blade,ART[key][1:4])]:
            expected=Image.new('RGBA',img.size)
            for block in blocks:paint(expected,block,(0,0) if img is icon else OFF)
            assert not changed(expected,img)
        assert mask.mode=='L' and mask.size==SIZE and mask.tobytes()==C.subtract(alpha(blade),hand).tobytes()
        assert not C.multiply(mask,hand).getbbox()
        hold=tuple(ANCHORS['Grip_Main']);guard=tuple(ANCHORS['Guard'])
        tip,pommel=map(point,ART[key][-2:])
        assert alpha(blade).getpixel(hold)==hand.getpixel(hold)==255 and not mask.getpixel(hold)
        for anchor in [guard,tip,pommel]:assert mask.getpixel(anchor)==255,(key,anchor)
        # Independent reconstruction from the actual padded image, not the layer renderer.
        expected=body.copy(); expected.paste(blade,mask=mask)
        assert not changed(expected,full)
        assert not C.multiply(C.subtract(old,C.lighter(alpha(patch),mask)),alpha(full)).getbbox()
        length=dist(guard,tip)
        assert length>original
        x,y,r,b=area
        assert x>88 and y>68 and r<168 and b<192
        # Verify the art and the 1x icons in the actual review images, including the old frames.
        xx=270+i*250
        assert page.crop((xx,173,xx+240,545)).tobytes()==zoom(stage(full),3).convert('RGB').tobytes()
        frame=Image.open(OLD/f"png/frame_{row['Rarity']}.png")
        assert frame.size==(32,32) and not alpha(frame).crop((4,4,28,28)).getbbox()
        for cx,prev in [(311,True),(400,False)]:
            y0=117+182*i+71
            assert comparison.crop((cx-16,y0,cx+16,y0+32)).tobytes()==slot(key,prev).convert('RGB').tobytes()
        mini=tiny(full)
        assert changed(mini,tiny(base))>0
        sprites[key]=(icon,mini)
        report['items'][key]=dict(name=row['Name'],quality=row['Rarity'],tip=tip,pommel=pommel,
               guard_tip_px=round(length,2),full_bounds=area,mirrored_bounds=ImageOps.mirror(full).getbbox(),
               visible_weapon_px=pixels(mask),hidden_by_hand_px=pixels(alpha(blade))-pixels(mask),
               old_orphan_px=0,hand_conflict_px=0,rebuild_difference_px=0,
               changed_at_native_px=changed(full,base),changed_at_town_px=changed(mini,tiny(base)))
        rows.append([key,row['Name'],row['Kind'],row['Slot'],row['Rarity'],f'png/{key}.png',24,
                    ' '.join(map(str,bounds)),pixels(alpha(icon)),digest(icon_path)])
    for ka,kb in combinations(ART,2):
        (a,town_a),(b,town_b)=sprites[ka],sprites[kb]
        def gray(img):
            back=Image.new('RGBA',img.size,PALETTE['well']);back.alpha_composite(img)
            return back.convert('L')
        diff=C.difference(gray(a),gray(b))
        diffs=dict(icons_shape_px=changed(alpha(a),alpha(b)),icons_luma_ge32_px=sum(diff.histogram()[32:]),
                   town_pose_px=changed(town_a,town_b))
        assert min(diffs.values())>0
        report['pairs'].append(dict(a=ka,b=kb,**diffs))
    with (OUT/'manifest.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f);w.writerow('Id Name Kind Slot Rarity File Size Bounds Pixels SHA256'.split());w.writerows(rows)
    report['output_sha256']={p.relative_to(OUT).as_posix():digest(p) for p in sorted(OUT.rglob('*'))
                            if p.suffix in ('.png','.aseprite','.csv')}
    (OUT/'checks/report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
    print('OK 4 IDs; 4 icons and held blades; no cropped pixels, grip conflicts or old orphans; 6 pairs')
    print([(k,v['guard_tip_px'],v['changed_at_town_px']) for k,v in report['items'].items()])
    print({k:min(q[k] for q in report['pairs']) for k in diffs})

if __name__=='__main__':main()
