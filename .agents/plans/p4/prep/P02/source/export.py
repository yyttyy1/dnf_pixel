"""Bake the two hand-cut sizes of the P02 route marks. Python + Pillow only."""
from pathlib import Path
from PIL import Image
import json

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
ROOT = PACK.parents[4]
OUT = PACK / 'art'
SIZES = (24, 16)
STATES = ('idle', 'near')
QUAY = 'bell_quay'
TOWN = 'dusk_town'

# Map-local interaction centres are not the art positions. Side boards are hung
# outboard; the home and summit boards sit beside rather than over the street.
SITES = [
    ('echo_road','悬铃棚','山道守门人',QUAY,'C1-04',(116,112),(-58,-10),[(160,112)]),
    ('echo_mine','吊斗房','铜矿督工',QUAY,'C2-04',(116,220),(-58,-10),[(160,220)]),
    ('echo_rift','潮尺亭','裂谷司闸',QUAY,'C3-04',(524,220),(58,-10),[(480,220)]),
    ('echo_court','月镜窗','深庭守晷人',QUAY,'C4-04',(524,112),(58,-10),[(480,112)]),
    ('summit','双钟院','抹平者',QUAY,'ENDGAME_TRIAL',(320,92),(-68,10),[(320,140),(296,140),(344,140)]),
    ('home_ring','回暮铃镇','南栈桥',QUAY,TOWN,(320,280),(64,-10),[(782,602)]),
    ('south_ring','去候钟埠','南街铜阵',TOWN,QUAY,(846,602),(68,-24),[(320,224),(296,224),(344,224)]),
]

# Normal codes run edge-on → grazing → face → shoulder → lip. Quantise the
# near-facing warm key one step higher through the midtones only.
MATERIALS = {
    'abcde': '6a3334 ad572a e99838 ffce65 fff1ad fffff0',  # polished brass
    'fghij': '492734 814034 c46c3a ed9451 ffd284 fff1ae',  # oxidised copper
    'klmno': '343045 51607b 839caa c4d8d0 fff5d8 fffff7',  # ivory / steel
    'pqrst': '302649 4e4581 7970b1 b6abef f8ebff ffffff',  # moon glass
    'uvwxy': '193e58 226081 1b979a 55d4be b7ffe1 fffce7',  # sea glass
    'ABCDE': '651e36 a8323c df4a3d ff8054 ffcc85 fff6bf',  # red lacquer
}

def rgba(html):
    return tuple(bytes.fromhex(html)) + (255,)

INK = rgba('1d1c2b')
DIR = ((-1,0), (1,0), (0,-1), (0,1))

def tiles():
    for block in (HERE / 'signs.txt').read_text('utf8').strip().split('@')[1:]:
        heading, *rows = block.strip().splitlines()
        size, name = heading.split()
        size = int(size)
        w, h = max(map(len,rows)), len(rows)
        assert w <= size - 4 and h <= size - 4
        model = {(x + (size-w)//2,y + (size-h)//2):c for y,row in enumerate(rows)
                 for x,c in enumerate(row) if c != '.'}
        for state in STATES:
            near = state == 'near'
            colour = {'#': INK}
            for codes, ramp in MATERIALS.items():
                for i, c in enumerate(codes):
                    colour[c] = rgba(ramp.split()[(0,2,3,4,5)[i] if near else i])
            cell = Image.new('RGBA', (size,size))
            for x,y in model:
                for dx,dy in DIR:
                    cell.putpixel((x+dx,y+dy), INK)
            for pos,c in model.items():
                cell.putpixel(pos, colour[c])
            if near:
                # Enamel corner catches are part of the focus silhouette.
                for k in range(1, 5 if size==24 else 4):
                    for x,y in [(k,1),(1,k)]:
                        for u,v in [(x,y),(size-x-1,size-y-1)]:
                            if cell.getpixel((u,v)) in ((0,0,0,0),INK):
                                cell.putpixel((u,v),rgba('ffdf78' if k>2 else 'ffffe5'))
            yield (size,name,state), cell

def export():
    OUT.mkdir(exist_ok=True)
    artwork = dict(tiles())
    manifest = dict(origin='top-left', units='pixels', mapSize={QUAY:[640,360],TOWN:[1536,864]},
                    atlas={},sites=[],frames=[],townUI={
                        'overview':dict(rect=[160,90,960,540],target=[689,466],size=24,
                                        labelOffset=[-58,-46],iconCenterInLabel=[18,19]),
                        'guide':dict(rect=[14,60,448,252],target=[260,235],size=16,
                                     iconCenterOffsets=[[28,-16],[-12,-16]],
                                     group=[314,132,900,450])})
    for i,(key,title,target,area,link,centre,offset,exits) in enumerate(SITES):
        rec = dict(id=key, label=title, name=target, map=area, destination=link,
                   interaction=centre, radiusExclusive=32 if area==QUAY else 40,
                   markerOffset=offset, markerCenter=[a+b for a,b in zip(centre,offset)],
                   landingMap=link if link in (QUAY,TOWN) else area, landings=exits)
        if i < 4: rec['echoIndex'] = i
        manifest['sites'].append(rec)
    for size in SIZES:
        folder = OUT / str(size)
        folder.mkdir(exist_ok=True)
        page = Image.new('RGBA', (size*len(SITES),size*len(STATES)))
        file = 'waymarks-%d.png' % size
        manifest['atlas'][size] = dict(file=file,dimensions=page.size, pivot=[size//2]*2,
                                      unityPivot=[.5,.5],ppu=32)
        for col, (key,*_) in enumerate(SITES):
            for row,state in enumerate(STATES):
                sprite = artwork[size,key,state]
                pos = (col*size,row*size)
                page.paste(sprite,pos)
                path = folder / (key+'_'+state+'.png')
                sprite.save(path)
                manifest['frames'].append(dict(id=key,state=state,size=size,
                    file=path.relative_to(OUT).as_posix(),rect=[*pos,size,size],
                    unityRect=[pos[0],page.height-pos[1]-size,size,size]))
        page.save(OUT/file)
    (OUT / 'waymarks.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

if __name__ == '__main__':
    export()
