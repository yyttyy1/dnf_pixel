"""Pixel finish, OpenRaster strips, atlas, per-frame sockets and 1:1 review loops."""
import io, json, zipfile, xml.etree.ElementTree as ET
from PIL import Image,ImageDraw
from motion import CAST, SLOTS, SOCKETS, REF, OUT, TMP, TICK, COUNT, pose

def ink(code):return tuple(bytes.fromhex(code+'ff'))

# Closed lids use each face's skin and ink. Positions are relative to the posed head.
LIDS={
    '01A': (11,27,[(29,33),(38,41)],'ffb679','211b31'),
    '02B': (14,26,[(25,28),(33,36)],'ffb679','211b31'),
    '04A': (19,28,[(26,30),(35,38)],'ffd4a2','3e2345'),
    '06B': (11,26,[(22,25),(30,34)],'ffd4a2','1b2033'),
}

def polish(tag,f,parts,info):
    # This separate transparent correction layer can be toggled in the ORA.
    layer=Image.new('RGBA',(64,64)); d=ImageDraw.Draw(layer)
    dx,dy,*_=pose(tag,f)['head']
    if tag in LIDS and f==LIDS[tag][0]:
        _,row,eyes,skin,dark=LIDS[tag]
        y=row+dy
        for a,b in eyes:
            a+=dx;b+=dx
            d.rectangle((a,y-1,b,y+2),fill=ink(skin))
            d.line((a,y,b,y),fill=ink(dark))
    if tag=='05B' and 5<=f<=12:
        # Dip the pupils behind the bronze half-rims without erasing the glint.
        face=parts['temples']
        for x in range(21+dx,36+dx):
            y=25+dy
            if face.getpixel((x,y)) in (ink('20192f'),ink('fffdf2')):d.point((x,y),ink('ffb679'))
    if tag=='02B' and f in (7,8,13,14):
        # A short after-vibration on the string just passed by the fingertip.
        x={7:14,8:13,13:17,14:16}[f]
        gold=parts['lyre'].getpixel((12,39))
        if gold[3]:d.line((x,39,x,41),fill=gold)
    if tag in ('03B','04A'):
        # Reflected pinprick on liquid and moving moonstone, constrained to the prop.
        if tag=='03B': flashes,slot,offset=(8,9,10),'bottle',(0,5)
        else: flashes,slot,offset=(9,10,11),'staff',(-1,-1)
        if f in flashes:
            a,b=info['sockets']['tip']
            x=round(a)+offset[0]+flashes.index(f)-1;y=round(b)+offset[1]
            if parts[slot].getpixel((x,y))[3]:
                brightest=max((c for _,c in parts[slot].getcolors() if c[3]),key=lambda c:sum(c))
                d.point((x,y),brightest)
    return layer

def save_ora(tag,strips,atlas):
    doc=ET.Element('image',w=str(atlas.width),h='64',version='0.0.3',name=tag)
    stack=ET.SubElement(doc,'stack')
    with zipfile.ZipFile(OUT/'layers'/f'{tag}.ora','w') as z:
        def write(name,content,compress=True):
            meta=zipfile.ZipInfo(name)
            meta.compress_type=zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED
            z.writestr(meta,content)
        def png(name,img):
            stream=io.BytesIO();img.save(stream,format='PNG');write(name,stream.getvalue())
        write('mimetype','image/openraster',False)
        for i,(slot,image) in enumerate(strips.items()):
            src=f'data/{i}.png';png(src,image)
            ET.SubElement(stack,'layer',name=slot,src=src,opacity='1.0',visibility='visible',x='0',y='0')
        write('stack.xml',ET.tostring(doc,encoding='utf8'))
        png('mergedimage.png',atlas)
        thumb=atlas.copy();thumb.thumbnail((256,256),Image.Resampling.NEAREST)
        png('Thumbnails/thumbnail.png',thumb)

def transparent_gif(path,frames):
    colors=sorted({c for frame in frames for _,c in frame.getcolors() if c[3]})
    assert len(colors)<255
    lut={c:i+1 for i,c in enumerate(colors)}
    palette=[0,0,0]+[v for col in colors for v in col[:3]]
    images=[]
    for im in frames:
        p=Image.new('P',im.size);p.putpalette(palette)
        p.putdata([lut.get(c,0) for c in im.get_flattened_data()]);images.append(p)
    images[0].save(path,save_all=True,append_images=images[1:],duration=TICK,loop=0,
                   transparency=0,background=0,disposal=2,optimize=False)

def export(tag):
    who,name,x,y,action,keys=CAST[tag]
    samples=json.loads((TMP/tag/'evaluated.json').read_text(encoding='utf8'))
    ids=[slot[0] for slot in SLOTS[tag]]
    strips={slot:Image.new('RGBA',(64*COUNT,64)) for slot in ['pixel finish']+ids}
    meta=dict(skin=tag,npc=who,name=name,worldFoot=[x,y],footEdge=[32,58],cell=[64,64],
              frameMs=TICK,repeat=True,durationMs=COUNT*TICK,action=action,keys=keys,
              socketUnits='pixel index; origin top left; round at display',
              socketParts={s:spec[0] for s,spec in SOCKETS[tag].items()},frames=[])
    base=Image.open(REF/'sprites'/f'{tag}.png').convert('RGBA')
    frames=[];atlas=Image.new('RGBA',(64*COUNT,64));tips=[];maxError=0
    dest=OUT/'frames'/tag
    dest.mkdir(exist_ok=True,parents=True)
    colorbank=set()
    for f,entry in enumerate(samples):
        parts={s:Image.frombytes('RGBA',(64,64),(TMP/tag/f'{f:02}-{s}.rgba').read_bytes()) for s in ids}
        if f==0:
            for part in parts.values():colorbank.update(c for _,c in part.getcolors())
        parts['pixel finish']=polish(tag,f,parts,entry)
        frame=Image.new('RGBA',(64,64))
        for slot in reversed(strips):
            frame.alpha_composite(parts[slot])
            if f<COUNT:strips[slot].paste(parts[slot],(64*f,0))
        if f in (0,COUNT): assert frame.tobytes()==base.tobytes(), (tag,f,'reference mismatch')
        if f==COUNT:
            assert entry['sockets']==samples[0]['sockets']
            for slot in ids:
                assert parts[slot].tobytes()==(TMP/tag/f'00-{slot}.rgba').read_bytes()
            continue
        assert all(c in colorbank and c[3] in (0,255) for n,c in frame.getcolors()), (tag,f,'palette')
        l,t,r,b=frame.getbbox();assert l>=1 and t>=1 and r<=63 and b==58, (tag,f,'bounds',frame.getbbox())
        assert frame.crop((0,57,64,64)).tobytes()==base.crop((0,57,64,64)).tobytes(),(tag,f,'sole')
        for s in ['boot.L','boot.R']+(['cane'] if tag=='03B' else []):
            assert parts[s].tobytes()==(TMP/tag/f'00-{s}.rgba').read_bytes()
        for socket,(u,v) in entry['sockets'].items():
            assert parts[SOCKETS[tag][socket][0]].getpixel((round(u),round(v)))[3], (tag,f,socket)
            maxError=max(maxError,((u-round(u))**2+(v-round(v))**2)**.5)
        tips.append(entry['sockets']['tip'])
        frames.append(frame);atlas.paste(frame,(64*f,0))
        frame.save(dest/f'{f:02}.png')
        meta['frames'].append(dict(index=f,ms=TICK,blenderFrame=f*3,sockets=entry['sockets'],bounds=frame.getbbox()))
    assert len(frames)==COUNT
    ranges=[round(max(axis)-min(axis),3) for axis in zip(*tips)]
    assert max(ranges)>=2
    assert frames[-1].tobytes()==frames[0].tobytes(),(tag,'last pose not held')
    meta['qa']=dict(propRange=ranges,maxSocketRoundError=round(maxError,3),
                    distinctiveComposites=len({frame.tobytes() for frame in frames}),
                    supportDrift=0,closure=72,closureEqualsFirst=True,firstEqualsApprovedStill=True)
    (OUT/'timing'/f'{tag}.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    atlas.save(OUT/'atlas'/f'{tag}.png')
    save_ora(tag,strips,atlas)
    transparent_gif(OUT/'review'/f'{tag}.gif',frames)
    print(tag,meta['qa'])

if __name__=='__main__':
    for folder in ('layers','timing','atlas','review'): (OUT/folder).mkdir(exist_ok=True)
    for tag in CAST:export(tag)
