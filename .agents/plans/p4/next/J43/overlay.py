"""Offline native pixel composites from the pinned candidate. No input from review images."""
import json, itertools
from PIL import Image, ImageChops, ImageDraw, ImageFont
from merge import *

def crop(im,i,w,h):
    x,y=i%(im.width//w)*w,i//(im.width//w)*h
    return im.crop((x,y,x+w,y+h))

def check(project,out):
    out.mkdir(exist_ok=True)
    p4=project/'Assets/Resources/P4'; town=p4.parent/'TownV02'; dock=town/'Quay'; prep=PACKS.parent/'prep'
    def image(f):
        with Image.open(f) as im:
            require(im.format=='PNG',f)
            return im.convert('RGBA')
    def get(key): return image(town/(key+'.bytes'))
    quayfiles={f.stem:f for f in (PACKS/'J41/render').glob('bell_quay_*') if f.name!='bell_quay_walkmask.png'}
    require(len(quayfiles)==6,'J41 render set')
    for f in [prep/'P01/quay.png',prep/'P02/art/waymarks-24.png',prep/'P02/art/waymarks-16.png']: quayfiles[f.stem]=f
    for name,src in quayfiles.items(): require((dock/(name+'.bytes')).read_bytes()==src.read_bytes(),name)
    for name in ['base','state','state_b','foreground']: require(get('Quay/bell_quay_'+name).size==(640,360),name)
    signs=get('Quay/waymarks-24'); fx=get('Quay/quay'); decor=get('chapter_decor')
    require((signs.size,fx.size,decor.size)==((168,48),(640,640),(384,384)),'atlas dimensions')
    data=json.loads(text(dock/'bell_quay_objects.bytes'))
    for mask in ('broken','repaired'):
        m=Image.frombytes('L',(1536,864),(town/(mask+'.bytes')).read_bytes())
        for box in [(814,588,879,617),(720,602,721,729),(720,602,847,603)]:require(m.crop(box).getextrema()==(255,255),mask)
    people=re.findall(r'\("(\w+)", "([^"\n]+)", "[^"]+", "[^"]+", (\d+), (\d+)\)',text(project/RT/'Features/residents/ResidentStories.cs'))
    require(len(people)==6,people)
    placements=[(int(x),int(y)) for x,y in re.findall(r'Layer\(state\.\w+, (\d+), (\d+)\)',text(project/RT/'Adventure/TownDecorations.cs'))]
    layers=[]; coverage=Image.new('L',(1536,864))
    for i,pos in enumerate([0,0,0,1,1,2,2,3,3,4,4,4,5,5,5]):
        chip=crop(decor,i,96,96); xy=placements[pos]; layers.append((chip,xy))
        stamp=Image.new('L',coverage.size); stamp.paste(chip.getchannel('A'),xy);coverage=ImageChops.lighter(coverage,stamp)
    site_offsets={'shift':(659,95),'copper':(659,95),'ferry':(88,510),'well':(488,468),'gate':(656,680)}
    for f in (town/'Rumors').glob('*.bytes'):
        x,y=site_offsets[f.stem.split('_')[0]]
        require(not ImageChops.multiply(image(f).getchannel('A'),coverage.crop((x,y,x+128,y+96))).getbbox(),f)
    residents=[]; clearance=[]
    for n,((ident,name,sx,sy),code) in enumerate(zip(people,'01A 02B 03B 04A 05B 06B'.split())):
        x,y=int(sx),int(sy); file=p4/f'idle/{code}.png'
        require(sha(file)==sha(PACKS/f'J39/atlas/{code}.png'),ident)
        atlas=image(file); require(atlas.size==(1536,64),ident)
        for i in range(24):
            chip=crop(atlas,i,64,64)
            require(chip.tobytes()==image(PACKS/f'J39/frames/{code}/{i:02d}.png').tobytes(),ident)
            box=chip.getbbox(); clearance.append(box[1]+1)
            require(box[3]==58 and not coverage.crop((x-32,y-75,x+32,y+6)).getbbox(),code)
        residents.append((name,x,y,crop(atlas,(n*3+8)%24,64,64)))
    labels=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',10)
    def paint(route,chapter,table,branch):
        im=get('town_base'); im.alpha_composite(get('town_clock_ringing' if route==2 else 'town_clock_stopped'))
        if route==1: im.alpha_composite(get('town_bridge_open'))
        if chapter>=1: im.alpha_composite(get('town_lamp_gate_on'))
        if table>=10:
            im.alpha_composite(get('town_lamps_all_on')); im.alpha_composite(get('town_lamplighter_rescued'))
        for i in [route,3+branch%2,5+(branch//2)%2,7+branch//4][:chapter]+([table] if table>=9 else [])+([14] if chapter==4 else [13 if chapter==3 else 12]):
            im.alpha_composite(*layers[i])
        for idx,key in enumerate(['shift','ferry','well'],2):
            if chapter<idx: continue
            layer=key+('_lit' if table==11 else '_rope' if key=='ferry' else '')
            im.alpha_composite(get('Rumors/'+layer),site_offsets[key])
        if chapter>=2: im.alpha_composite(get('Rumors/copper'),site_offsets['copper'])
        if chapter>=4:
            im.alpha_composite(get('Rumors/gate'),site_offsets['gate'])
            im.alpha_composite(crop(fx,9,80,80),(806,542)); im.alpha_composite(crop(signs,6,24,24),(902,566))
        draw=ImageDraw.Draw(im)
        for name,x,y,frame in residents:
            im.alpha_composite(frame,(x-32,y-58)); draw.rectangle((x-25,y-75,x+25,y-60),fill='#1d1c2b')
            draw.text((x,y-68),name,font=labels,anchor='mm',fill='#82f2ca')
        return im
    final=paint(1,4,11,5); final.save(out/'town.png')
    seen=set()
    for route,branch in itertools.product(range(3),range(8)): seen.add(digest(paint(route,4,9,branch).tobytes()))
    require(len(seen)==24,'town matrix')
    quay=get('Quay/bell_quay_base'); quay.alpha_composite(get('Quay/bell_quay_state'))
    quay.alpha_composite(crop(fx,9,80,80),(280,220))
    for n,site in enumerate(data['sites']):
        x,y=site['marker']; quay.alpha_composite(crop(signs,n,24,24),(x-12,y-12))
    hero=crop(get('Hero/base'),38,256,192).resize((112,84),Image.Resampling.NEAREST)
    quay.alpha_composite(hero,(320-56,224-79)); quay.alpha_composite(get('Quay/bell_quay_foreground'))
    quay.save(out/'quay.png')
    pair=Image.new('RGB',(1284,360),'#1d1c2b'); pair.paste(final.crop((526,422,1166,782))); pair.paste(quay,(644,0)); pair.save(out/'crossing.png')
    info=f'PASS J41/P01/P02 9 byte-identical files, J39 144 cells, name clearance min {min(clearance)} px, no J40/J09 or resident overlap, J40 24 town images distinct, 1885 ring pixels per mask, 2 spawn/return corridors.'
    print(info);put(out/'art.txt',info+'\n')

if __name__=='__main__':
    verify(); check(PROJECT,WORK/'images')
