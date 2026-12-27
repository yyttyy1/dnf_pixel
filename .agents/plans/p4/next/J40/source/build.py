"""Build J40 overlay files, packed runtime atlas and static plates from the J16 candidate."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import hashlib, io, itertools, json, zipfile
import xml.etree.ElementTree as ET
from functools import lru_cache
from strokes import W, H, knot, copper_awning, sail, star_ruler, table, ring

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / 'Assets/Resources/TownV02'
ART = ROOT / 'art'
LAYERS = ART / 'layers'
PREVIEW = ROOT / 'preview'
BASE = ROOT.parents[3] / 'tmp/p4-j16/Project/Assets/Resources/TownV02'
PREP = ROOT.parents[1] / 'prep'
for folder in (PACK, LAYERS, ART/'legend', PREVIEW):
    folder.mkdir(parents=True,exist_ok=True)

GROUPS = [
    ('route',knot,('standard','bridge','clock'),(560,680),(603,714)),
    ('chapter2',copper_awning,('wind','pump'),(816,74),(821,133)),
    ('chapter3',sail,('east','west'),(76,458),(106,527)),
    ('chapter4',star_ruler,('morning','evening'),(808,498),(860,502)),
    ('ending',table,('keep','shift','full'),(444,516),(492,564)),
    ('ring',ring,('stone','copper','joined'),(798,554),(846,602)),
]
ACTIVE = ('route_bridge','chapter2_pump','chapter3_west','chapter4_evening','ending_full','ring_joined')
ATLAS = PACK/'chapter_decor.bytes'
LANDMARKS = {'shift': (659,95), 'copper': (659,95), 'ferry':(88,510), 'well':(488,468), 'gate':(656,680)}
ROUTES = ('普通','修桥','修钟')
LABELS = ('高坡风井','低轨泵房','东泄口','西泄口','晨星台','暮星台')


def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def export():
    layers,rows = {},[]
    atlas=Image.new('RGBA',(384,384))
    for group,stroke,kinds,(x,y),anchor in GROUPS:
        for kind in kinds:
            n=len(rows)
            name=group+'_'+kind
            im=stroke(kind)
            bounds=im.getbbox()
            assert bounds and x<=bounds[0]<bounds[2]<=x+96 and y<=bounds[1]<bounds[3]<=y+96,(name,bounds)
            p=LAYERS/(name+'.png')
            im.save(p,optimize=True)
            layers[name]=im
            atlas.paste(im.crop((x,y,x+96,y+96)),(96*(n%4),96*(n//4)))
            rows.append(dict(id=name, frame=n, worldOffset=[x,y], worldAnchor=anchor, alphaBounds=bounds,
                file='layers/'+p.name, sha256=digest(p)))
    atlas.save(ATLAS,format='PNG',optimize=True)
    legends=[]
    for size,state in itertools.product((16,24),('idle','near')):
        p=ART/'legend'/f'south_ring_{size}_{state}.png'
        p.write_bytes((PREP/'P02/art'/str(size)/f'south_ring_{state}.png').read_bytes())
        legends.append(dict(file='legend/'+p.name,size=size,state=state,sha256=digest(p)))
    (ART/'manifest.json').write_text(json.dumps(dict(canvas=[W,H],origin='top left, bounds exclusive right & bottom',
        atlas=ATLAS.relative_to(ROOT).as_posix(),sha256=digest(ATLAS),cell=[96,96],columns=4,rows=4,layers=rows,
        legend=dict(owner='P02 via J42',town=[914,578],overviewTarget=[689,466],guideFlag=[260,235],files=legends)),
        ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return layers


def openraster(layers):
    root=ET.Element('image',w=str(W),h=str(H),name='J40 暮铃镇',version='0.0.1')
    stack=ET.SubElement(root,'stack',name='章饰 · 每一类只开启一幅')
    merged=Image.new('RGBA',(W,H))
    with zipfile.ZipFile(ART/'J40-town-states.ora','w') as out:
        def put(name,buf): out.writestr(zipfile.ZipInfo(name),buf)
        put('mimetype',b'image/openraster')
        for name in reversed(layers):
            ET.SubElement(stack,'layer',name=name,src=f'data/{name}.png',x='0',y='0',opacity='1.0',
                visibility='visible' if name in ACTIVE else 'hidden')
            put(f'data/{name}.png',(LAYERS/(name+'.png')).read_bytes())
        for name in ACTIVE: merged.alpha_composite(layers[name])
        data=io.BytesIO()
        merged.save(data,format='PNG',optimize=True)
        put('mergedimage.png',data.getvalue())
        put('stack.xml',ET.tostring(root,encoding='utf-8',xml_declaration=True))


@lru_cache(None)
def png(path): return Image.open(path).convert('RGBA')


def plate(layers,route='bridge',bits=('pump','west','evening'),after=4,hidden=0,ended=False,ready=True,fx=None,sign=False):
    # Fixtures are fully closed through `after`; hidden is an ordered prefix of the four addenda.
    def old(id): return png(BASE/f'town_{id}.bytes')
    im=old('base').copy()
    if route=='bridge': im.alpha_composite(old('bridge_open'))
    im.alpha_composite(old('clock_ringing' if route=='clock' else 'clock_stopped'))
    if after: im.alpha_composite(old('lamp_gate_on'))
    if hidden: im.alpha_composite(old('lamps_all_on'))
    if after: im.alpha_composite(old('inn_open'))
    if hidden: im.alpha_composite(old('lamplighter_rescued'))
    for n,id in enumerate(('route_'+route,'chapter2_'+bits[0],'chapter3_'+bits[1],'chapter4_'+bits[2]),1):
        if after>=n: im.alpha_composite(layers[id])
    if ended: im.alpha_composite(layers['ending_'+('keep' if hidden==0 else 'full' if hidden==4 else 'shift')])
    joined=after>=4 and ready
    im.alpha_composite(layers['ring_'+('joined' if joined else 'copper' if after>=3 else 'stone')])
    def j09(id): im.alpha_composite(png(BASE/'Rumors'/(id+'.bytes')),LANDMARKS[id.split('_')[0]])
    if after>=2: j09('shift_lit' if hidden>=2 else 'shift')
    if after>=3: j09('ferry_lit' if hidden>=3 else 'ferry_rope')
    if after>=4: j09('well_lit' if hidden>=4 else 'well')
    if after>=2: j09('copper')
    if after>=4: j09('gate')
    if joined and fx is not None:
        x,y=(fx%8)*80,(fx//8)*80
        im.alpha_composite(png(PREP/'P01/quay.png').crop((x,y,x+80,y+80)),(806,542))
    if joined and sign: im.alpha_composite(png(ART/'legend/south_ring_24_idle.png'),(902,566))
    return im


@lru_cache(None)
def font(size): return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)


def start(width,height,title):
    im=Image.new('RGB',(width,height),'#191a2c')
    d=ImageDraw.Draw(im)
    d.text((20,11),title,font=font(24),fill='#ffdc87')
    return im,d


def crop(sheet,im,x,y,w,h,left,top,z=2):
    sheet.paste(im.crop((x,y,x+w,y+h)).resize((w*z,h*z),Image.Resampling.NEAREST),(left,top))


def matrix(layers):
    for idx,route in enumerate(GROUPS[0][2]):
        sheet,d=start(1344,2060,f'暮铃镇  /  {ROUTES[idx]}路    ·    四章交付后，终局前    /    镇口、工坊、渡口、南街  ×  8')
        for i,bits in enumerate(itertools.product(*(g[2] for g in GROUPS[1:4]))):
            im=plate(layers,route,bits,sign=True)
            left,top=16+(i%2)*664,56+(i//2)*500
            text='    /    '.join(LABELS[j*2+GROUPS[j+1][2].index(v)] for j,v in enumerate(bits))
            d.text((left,top),f'{i+1:02d}    '+text,font=font(18),fill='#ece6cc')
            crop(sheet,im,550,666,156,103,left,top+34)
            crop(sheet,im,779,87,156,103,left+320,top+34)
            crop(sheet,im,64,450,156,120,left,top+246)
            crop(sheet,im,780,499,156,120,left+320,top+246)
        sheet.save(PREVIEW/f'matrix-{route}.png')


def delayed(layers):
    sheet,d=start(1400,1210,'交班后再回镇    /    同一角色，分四次补遗    ·    井边交班桌随卷末刷新')
    for i,text in enumerate(('初次交班  ·  留门','救回点灯人  ·  灯下交班','补挂第七班  ·  灯下交班','救回苇七  ·  灯下交班','补无名星位  ·  满座')):
        im=plate(layers,hidden=i,ended=True)
        y=55+i*230
        d.text((20,y+45),text,font=font(18),fill='#f2e2c9')
        d.text((20,y+78),f'归灯  {i} / 4',font=font(16),fill='#87e5c5')
        for x,w,left,top in ((248,90,1340,508),(436,122,670,85),(688,120,88,491),(936,213,405,472)):
            crop(sheet,im,left,top,w,110,x,y)
    sheet.save(PREVIEW/'delayed-addendum.png')


def ring_plate(layers):
    sheet,d=start(1236,834,'南街  /  磨石、露铜、合纹    ·    亮阵和路标沿用 P01 / P02')
    for i,(state,label) in enumerate(((dict(after=0,route='standard'),'初入 · 磨石'),(dict(after=3),'裂谷交付 · 露铜'),
            (dict(ready=False),'深庭交付 · 未获准'),(dict(sign=True),'可用 · 无动态'),(dict(sign=True,fx=8),'可用 · 待机 08'),(dict(sign=True,fx=46),'确认 · 离开 46'))):
        im=plate(layers,**state)
        left,top=18+400*(i%3),58+383*(i//3)
        d.text((left,top),label,font=font(18),fill='#fff4d7')
        crop(sheet,im,768,480,194,170,left,top+32)
    sheet.save(PREVIEW/'south-ring.png')


def main():
    layers=export()
    openraster(layers)
    matrix(layers)
    delayed(layers)
    ring_plate(layers)
    full=plate(layers,hidden=4,ended=True,fx=8,sign=True)
    full.save(PREVIEW/'full-resolution-overlay.png')
    sheet,d=start(1280,720,'暮铃镇  /  西泄口 · 低轨泵房 · 暮星台 · 满座    /    街区图 960 × 540')
    town=plate(layers,hidden=4,ended=True).resize((960,540),0)
    town.alpha_composite(Image.new('RGBA',town.size,(22,29,42,91)))
    sheet.paste(town,(160,90))
    x,y=689-58,466-50
    d.rectangle((x,y,x+115,y+37),fill='#1b2334',outline='#f2c469',width=2)
    sheet.paste(png(ART/'legend/south_ring_24_idle.png'),(x+6,y+7),png(ART/'legend/south_ring_24_idle.png'))
    d.text((x+36,y+8),'南街铜阵',font=font(17),fill='#ffefbd')
    d.line([(689,y+38),(689,466)],'#ffdc87',2)
    d.ellipse((686,463,692,469),fill='#ffdc87')
    d.text((160,650),'图例定位示例  /  目标 (689, 466)    ·    旧标签与玩家避让在 J42 统一绘制',font=font(18),fill='#ece6cc')
    sheet.save(PREVIEW/'overview.png')
    print('J40: 15 RGBA overlays, 24 comparisons, 5 ending snapshots, 6 ring states/FX')


if __name__=='__main__': main()
