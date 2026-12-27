"""Pack the project's I1 art and 16 new 24 pixel designs in CombatConfig order."""
import json
from pathlib import Path
from PIL import Image, ImageDraw

here=Path(__file__).resolve().parent
src=here.parents[2]/'art/production-v1/I1'
data=here.parents[2]/'tmp/m4-sound-win64/Project/Assets/Data/CombatConfig.json'
items=json.loads(data.read_text(encoding='utf-8-sig'))['items']
target=here/'Resources/P4/forge'
target.mkdir(parents=True,exist_ok=True)
atlas=Image.new('RGBA',(192,96))
ink,slate,steel,frost,white,umber,rust,gold,cream,sea,teal,sky,violet,lilac,red,scarlet=(
    '#'+s for s in '101734 303c60 7087af adc8ec fff8e5 643335 b65f37 f2a94f ffe695 153862 2ca99d 88ffed 715ab5 cabefa 983049 ff6767'.split())

def design(key):
    im=Image.new('RGBA',(24,24)); d=ImageDraw.Draw(im)
    def p(c,*xy): d.polygon(xy,fill=c)
    def l(c,*xy,w=1): d.line(xy,fill=c,width=w)
    def e(c,x,y,r): d.ellipse((x-r,y-r,x+r,y+r),fill=c)
    def gem(x,y,r,c1=sky,c2=teal,c3=sea):
        p(c3,x,y-r,x+r,y,x,y+r,x-r,y); p(c2,x,y-r,x+r,y,x-r,y); p(c1,x,y-r,x,y+r-2,x-r,y); l(white,x-1,y-r+2,x-2,y-r+3)
    if key in ('pit_shoulders','rail_shoulders'):
        heavy=key=='rail_shoulders'; bright,middle,dark=(frost,steel,slate) if heavy else (cream,gold,umber)
        p(dark,2,13,6,7,12,4,19,6,22,11,20,17,16,20,5,18)
        p(middle,2,13,6,7,12,4,19,6,21,11,14,14,8,13)
        p(bright,3,12,6,7,12,4,18,6,11,7,8,11)
        l(white,4,10,7,7,12,5); l(ink,3,14,14,16,21,13); l(bright,4,15,14,17,20,14)
        if heavy:
            p(slate,5,11,2,4,10,9); l(frost,2,4,9,9);p(slate,14,7,18,1,18,8); l(white,14,7,18,1)
            gem(15,11,4,cream,gold,rust)
        else:
            e(ink,14,11,4);e(rust,14,11,3);e(cream,13,10,2);e(white,13,9,1)
    elif key=='rail_trousers':
        p(slate,6,4,18,4,21,20,14,20,11,12,9,20,2,20)
        p(steel,6,4,11,4,9,14,4,15); p(steel,12,4,16,4,18,15,14,15)
        l(frost,7,5,4,15);l(frost,13,7,15,15);l(umber,6,5,17,5,w=3);l(gold,6,4,17,4)
        for x in (3,14):
            l(gold,x,16,x+5,16,w=2);l(frost,x,19,x+4,19);gem(x+3,12,3,frost,steel,slate)
    elif key=='signal_belt':
        p(umber,1,9,22,6,22,14,2,17); l(rust,2,10,21,7,w=4); l(cream,2,9,21,6);l(gold,2,16,21,13)
        for x in [4,7,16,19]: l(ink,x,10,x,12)
        gem(11,11,6,cream,gold,rust);gem(11,11,3,sky,teal,sea);p(red,15,15,19,14,21,20,18,19,16,21);l(scarlet,16,16,17,19)
    elif key in ('pulley_bracelet','tide_ring'):
        tidal=key=='tide_ring'; x=10;y=14
        e(sea if tidal else umber,x,y,8);e(sky if tidal else cream,x-1,y-1,7);e(teal if tidal else gold,x,y,6);e((0,0,0,0),x,y,4)
        l(white,3,13,4,10,6,8);l(cream,9,20,12,20)
        if tidal:
            p(gold,9,4,16,7,22,5,18,12,12,14);gem(15,7,5); e(white,14,6,1)
        else:
            e(umber,16,9,6);e(gold,16,8,5);e(ink,16,8,4);e(steel,16,8,3);e(frost,15,7,1);l(cream,13,5,18,5)
    elif key=='dial_compass':
        e(gold,12,4,3);e((0,0,0,0),12,4,1);e(umber,12,13,9);e(cream,11,12,8);e(sea,11,12,7);e(slate,12,13,5)
        for x,y in [(11,6),(11,18),(5,12),(17,12)]: d.point((x,y),cream)
        p(scarlet,11,10,17,6,13,13,10,14);p(frost,10,11,13,13,6,18);e(gold,11,12,1)
    elif key=='reflection_stone':
        p(violet,4,10,7,5,16,3,21,8,20,16,12,21,5,18);p(lilac,4,10,7,5,16,3,19,8,9,14);p(frost,4,10,7,5,16,3,12,7)
        p(sea,6,11,15,5,19,10,16,17,10,19); gem(13,12,6,white,sky,violet); l(gold,3,13,7,19,12,21);l(cream,1,12,6,17)
    elif key=='moon_earring':
        e(rust,12,6,4);e(cream,12,5,3);gem(12,5,2,lilac,violet,sea);l(gold,12,8,12,13,w=2)
        e(gold,12,15,6);e(cream,11,14,5);e((0,0,0,0),14,12,5);gem(16,13,3,white,lilac,violet);gem(10,20,2)
    elif key=='tower_seal':
        p(red,7,11,16,11,20,21,14,19,12,21,10,18,5,21);l(scarlet,9,15,7,20);e(umber,12,10,8);e(scarlet,11,9,7);e(red,11,9,5)
        p(gold,8,6,15,6,14,8,14,11,16,12,8,12,9,8);l(cream,8,6,14,6);l(umber,11,10,11,12)
    elif key=='rail_copper':
        for x,y in ((3,14),(11,15),(7,9)):
            p(umber,x,y,x+7,y-3,x+10,y-2,x+10,y+3,x+3,y+6,x,y+5);p(gold,x,y,x+7,y-3,x+10,y-2,x+3,y+1);p(rust,x,y,x+3,y+1,x+3,y+5,x,y+4);l(cream,x,y,x+7,y-3)
    elif key=='rail_core':
        for a,b in ((12,3),(6,6),(3,12),(6,18),(12,21),(18,18),(21,12),(18,6)):e(rust,a,b,2)
        e(umber,12,12,9);e(gold,11,11,8);e(ink,11,11,6);e(rust,11,11,5);gem(11,11,4,white,cream,scarlet)
    elif key=='rift_salt':
        for x,y,r in [(7,13,5),(14,9,7),(16,16,4),(8,18,3)]:gem(x,y,r,white,sky,steel)
    elif key=='tide_core':
        p(teal,2,12,7,6,15,5,22,12,17,18,7,18);l(white,2,12,7,6,15,5,21,11);e(sea,12,12,6); e(sky,12,12,5);e(teal,12,12,4);gem(12,12,3,sea,slate,ink);e(white,10,9,1)
    elif key=='moon_quartz':
        for x,y,r in [(5,11,3),(17,12,4),(11,9,5)]:
            p(violet,x-r,y,x,y-r-2,x+r,y,x+1,21,x-r,18);p(lilac,x-r,y,x,y-r-2,x+r,y,x,17);p(white,x-r,y,x,y-r-2,x-1,12)
        l(cream,2,18,13,20,20,16)
    elif key=='dial_core':
        e(violet,12,12,8);e(lilac,11,11,7);e((0,0,0,0),11,11,5);l(rust,4,21,20,3,w=3);l(cream,3,20,19,2)
        p(gold,5,7,11,9,17,1,16,9,23,13,14,14,9,22,9,14,2,10);gem(12,11,4,white,lilac,violet)
    else: raise KeyError(key)
    return im

for i,item in enumerate(items):
    key=item['id']; filename=key+'.png'
    path=next((p for p in [src/'rework-v02'/kind/'png'/filename for kind in ('blades','tops')]+[src/'png'/filename] if p.is_file()),None)
    icon=Image.open(path).convert('RGBA') if path else design(key)
    assert icon.size==(24,24) and icon.getbbox() and i<32
    atlas.paste(icon,(i%8*24,i//8*24))
atlas.save(target/'items.png')
bg=Image.new('RGB',atlas.size,'#22293f');bg.paste(atlas,mask=atlas.getchannel('A'))
bg.resize((960,480),Image.Resampling.NEAREST).save(here/'preview.png')
