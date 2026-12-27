"""Rebuild the original art in memory; test PNGs, UVs and J26 fixture composites."""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
import json, sys, re
from PIL import Image, ImageDraw, ImageOps, ImageChops
from Source import hall, layers

HERE=Path(__file__).resolve().parent
TEMP=HERE.parents[3]/'tmp'
BASE=TEMP/'p4-j26'
TMP=TEMP/'p4-prep-p64'
P48=HERE.parent/'P48'
PIN='e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
ART=HERE/'Art'
REVIEW=HERE/'Review'
WRITE='--build' in sys.argv
def digest(b): return sha256(b).hexdigest()


def export(path,value):
    if isinstance(value,Image.Image):
        b=BytesIO(); value.save(b,format='PNG'); value=b.getvalue()
    if WRITE: path.write_bytes(value)
    if path.suffix=='.png':
        fresh=Image.open(BytesIO(value)); old=Image.open(path)
        if (old.size,old.mode,old.tobytes())!=(fresh.size,fresh.mode,fresh.tobytes()):
            raise ValueError('PNG pixels drifted: '+str(path))
    elif value!=path.read_bytes().replace(b'\r\n',b'\n'):
        raise ValueError('File drift: '+str(path))


def inputs():
    src=TMP/'Inputs'; src.mkdir(parents=True,exist_ok=True)
    manifest=(BASE/'candidate.sha256').read_bytes()
    if digest(manifest)!=PIN: raise ValueError('Wrong J26 manifest')
    refs={p:h for h,p in (r.split('  ',1) for r in manifest.decode().splitlines())}
    lines=[PIN+'  J26/candidate.sha256']
    for name in ['roster/swordsman.png','J38/idle.png','summon/dojo.png']:
        p='Assets/Resources/P4/'+name
        raw=(BASE/'Project'/p).read_bytes()
        if digest(raw)!=refs[p]: raise ValueError('J26 drift: '+p)
        (src/Path(p).name).write_bytes(raw)
        lines.append(refs[p]+'  J26/Project/'+p)
    # P48 is still integrating rendering. Validate only map constants and input art.
    txt=(P48/'Runtime/MirrorFrame.cs').read_text(encoding='utf-8-sig').split('class MirrorHallMap')[1]
    fields={k:int(v) for k,v in re.findall(r'(\w+)\s*=\s*(\d+)',txt)}
    expected=dict(Left=144,Right=496,LeftScreen=216,RightScreen=424,Lane=244,BossX=320,
                  BossY=184,RadiusX=24,RadiusY=16,SpawnY=280,Hz=120,LockTick=60,RayTick=300,OpenTicks=180)
    if any(fields.get(k)!=v for k,v in expected.items()): raise ValueError('P48 coordinates drifted')
    constants=json.dumps(expected,sort_keys=True).encode()
    lines.append(digest(constants)+'  P48/MirrorHallMap.constants.json (canonical subset)')
    (src/'MirrorHallMap.constants.json').write_bytes(constants)
    artisan=(P48/'Art/Artisan.png').read_bytes()
    lines.append(digest(artisan)+'  P48/Art/Artisan.png')
    (src/'Artisan.png').write_bytes(artisan)
    export(HERE/'inputs.sha256',('\n'.join(lines)+'\n').encode())
    return src


def metadata():
    return dict(site='mirror_hall',base='MirrorHall.png',size=[640,360],origin='top-left',
                layers='MirrorLayers.png',atlasSize=[768,192],cell=[96,96],pivot=[48,80],
                ppu=32,filter='Point',rows=['left','right'],columns=layers.NAMES,
                feetBoundsInclusive=[56,184,584,312],lane=244,radius=[24,16],
                marks=[[144,244],[496,244]],screens=[[216,244],[424,244]],
                spawns=[[144,280],[496,280]],boss=[320,184],
                frames=[dict(name=key,side=side,rect=[96*i,96*j,96,96])
                        for j,side in enumerate(('left','right')) for i,key in enumerate(layers.NAMES)])


def crop(sheet,i,j):
    return sheet.crop((96*i,96*j,96*(i+1),96*(j+1)))


def validate(bg,sheet):
    assert bg.mode=='RGBA' and bg.size==(640,360) and bg.getextrema()[3]==(255,255)
    assert sheet.mode=='RGBA' and sheet.size==(768,192)
    ids=set()
    for i in range(8):
        a,b=crop(sheet,i,0),crop(sheet,i,1)
        assert ImageOps.mirror(a).tobytes()==b.tobytes()
        for c in (a,b):
            ids.add(digest(c.tobytes()))
            x,y,u,v=c.getbbox()
            assert 0<x<u<96 and 0<y<v<96 and c.getextrema()[3][0]==0
    assert len(ids)==16
    assert crop(sheet,4,0).getpixel((48,45))[3]>0
    assert not crop(sheet,6,0).crop((41,37,55,65)).getbbox()
    assert crop(sheet,7,0).getextrema()[3][1]<255
    for j in [0,1]:
        assert ImageChops.difference(crop(sheet,2,j),crop(sheet,3,j)).getbbox()
        assert crop(sheet,0,j).crop((22,66,75,95)).getbbox()
    return len(bg.getcolors(1000000))


def actors(src):
    sword=Image.open(src/'swordsman.png').convert('RGBA').resize((44,64),Image.Resampling.NEAREST)
    mage=Image.open(src/'idle.png').convert('RGBA').crop((0,0,256,192))
    mage=mage.resize((112,84),Image.Resampling.NEAREST)
    return [(sword,22,60),(mage,56,79)],Image.open(src/'Artisan.png').convert('RGBA')


def composite(bg,sheet,people,j,phase,seats=2):
    # Review fixture only: P48 owns the phase and ray rules and draws the actual HUD.
    out=bg.copy(); players,boss=people
    pose=[0,3+j,5,6][phase]
    out.alpha_composite(boss.crop((pose*80,0,(pose+1)*80,88)),(280,102))
    def put(i,side,x,y=244,opacity=1):
        piece=crop(sheet,i,side)
        if opacity<1: piece.putalpha(piece.getchannel('A').point(lambda a: round(a*opacity)))
        out.alpha_composite(piece,(x-48,y-80))
    mark=[144,496][j]; dial=640-mark; screen=[216,424][j]
    put(4,1-j,640-screen,opacity=.4)
    put([4,4,5,6][phase],j,screen)
    if phase!=3:
        put(0,j,mark,opacity=.55)
        put(3 if phase==2 else 2,1-j,dial)
        put(0 if phase==0 else 1,j,mark,280 if phase==0 else 244)
        if phase: put(7,j,mark)
    if phase in [1,2]:
        path=[(mark,244),(dial,244)]
        if phase==2: path.append((320,184))
        fx=Image.new('RGBA',out.size); d=ImageDraw.Draw(fx)
        d.line(path,'#fc3c373c',21); d.line(path,'#ff8055dc',3)
        out.alpha_composite(fx)
    for seat in range(seats):
        side=(j+seat)%2
        x=([256,384] if phase==3 else [144,496])[side]
        y=[280,244 if seat else 296,296,208][phase]
        pawn,px,py=players[seat]
        ImageDraw.Draw(out).ellipse((x-12,y-2,x+12,y+2),'#231932')
        out.alpha_composite(pawn,(x-px,y-py))
    return out


def review(bg,sheet,src):
    people=actors(src)
    board=Image.new('RGB',(1280,1440))
    for j in (0,1):
        for phase in range(4):
            pic=composite(bg,sheet,people,j,phase)
            board.paste(pic,(j*640,phase*360))
            if j==0 and phase==2:
                export(REVIEW/'Solo.png',composite(bg,sheet,people,j,phase,1))
        restored=composite(bg,sheet,people,j,0)
        assert restored.convert('RGB').tobytes()==board.crop((j*640,0,j*640+640,360)).tobytes()
    export(REVIEW/'Pairs.png',board)
    details=Image.new('RGB',(768,192),'#34324a')
    details.paste(sheet,mask=sheet.getchannel('A'))
    export(REVIEW/'Cells.png',details.resize((1536,384),Image.Resampling.NEAREST))
    details.crop((384,0,768,96)).resize((1536,384),Image.Resampling.NEAREST).save(TMP/'fracture.png')


def main():
    if not __debug__: raise RuntimeError('Do not disable Python assertions')
    src=inputs()
    export(ART/'MirrorHall.png',hall.build())
    export(ART/'MirrorLayers.png',layers.sheet())
    export(ART/'MirrorHall.json',(json.dumps(metadata(),indent=2)+'\n').encode())
    bg=Image.open(ART/'MirrorHall.png'); sheet=Image.open(ART/'MirrorLayers.png')
    colors=validate(bg,sheet)
    for fixture in ('seam','wrong row','occluded'):
        b,s=bg.copy(),sheet.copy()
        if fixture=='seam': b.putpixel((42,155),(0,0,0,0))
        if fixture=='wrong row': s.paste(crop(s,2,0),(192,96))
        if fixture=='occluded':
            s.putpixel((6*96+48,45),(255,255,255,255)); s.putpixel((6*96+47,141),(255,255,255,255))
        try: validate(b,s)
        except AssertionError: continue
        raise ValueError('False pass: '+fixture)
    review(bg,sheet,src)
    print(f'PASS J26 + P48 | 640x360 opaque: {colors} colors | 16 distinct RGBA cells, 8 mirrored pairs')
    print('PASS left/right x 4 phases, two fresh resets, solo composite; rejected seam, wrong row, blocked opening')
    for p in sorted(ART.iterdir()): print(digest(p.read_bytes()),p.name)


if __name__=='__main__': main()
