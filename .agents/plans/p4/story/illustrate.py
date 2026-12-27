"""Illustrated stills built from our production layers and actors, no third-party assets."""
import json, math, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageOps

HERE = Path(__file__).resolve().parent
MAP = HERE.parents[2] / 'art/maps/dusk-town-rework-v1/production-a/layers-v02/exports'
OUT = HERE / 'Resources/P4/story'
OUT.mkdir(parents=True, exist_ok=True)
def source(k, path):
    return HERE.parent / k / 'Resources/P4' / k / path
def read(f):
    with Image.open(f) as im: return im.convert('RGBA')
def art(k, name): return read(source(k, name + '.png'))
def scale(im, width, height): return im.resize((width,height), Image.Resampling.NEAREST)
def fit(im,h):
    im = im.crop(im.getbbox())
    return scale(im, round(im.width*h/im.height), h)
def town(x, y, *layers):
    base=read(MAP/'town_base.png')
    for layer in layers: base.alpha_composite(read(MAP/('town_'+layer+'.png')))
    return base.crop((x-160,y-44,x+160,y+44))
def field(group,u=.5,v=.52,kind='field'):
    im=art(group,kind)
    x=int(u*(im.width-640)); y=int(v*(im.height-176))
    return scale(im.crop((x,y,x+640,y+176)),320,88)
def person(name): return art('portraits',name).crop((0,0,64,64))
atlas=art('hero','base')
poses=json.loads(source('hero','poses.json').read_text())['frames']
def hero(clip='idle',ms=0):
    f=next(f for f in poses if f['clip']==clip and f['ms']==ms)
    x,y=f['x'],atlas.height-f['y'];return atlas.crop((x,y-f['h'],x+f['w'],y))
def foe(ch,name): return art('beast'+str(ch),name).crop((0,0,256,224))
def glow(im,x,y,r,color):
    overlay=Image.new('RGBA',im.size); paint=ImageDraw.Draw(overlay)
    for i in range(6,0,-1):
        radius=round(r*i/6);paint.ellipse((x-radius,y-radius,x+radius,y+radius),(*color,20+(6-i)*23))
    im.alpha_composite(overlay)

pages={}
def illustration(name,scene,actors,warm=False,night=False):
    scene=scene.convert('RGBA')
    scene=ImageEnhance.Color(scene).enhance(.78)
    scene.alpha_composite(Image.new('RGBA',scene.size,(31,24,66,154 if night else 48)))
    if warm: glow(scene,152,47,108,(255,174,67))
    if name=='blank':
        for i in range(9):
            d=ImageDraw.Draw(scene); h=2+i%4
            d.rectangle((180+i*5,10+i*9,318,10+i*9+h),'#d9e6d6')
            d.line((220-i*4,10+i*9,318,10+i*9),'#fff0b8')
    if name in ('star','dawn','dusk','dial','blank','keeper'):
        stars=[(15,33),(33,16),(60,20),(77,7),(109,19),(120,36)]
        d=ImageDraw.Draw(scene); d.line(stars,'#85b4ce')
        for x,y in stars:
            d.line((x-2,y,x+2,y),'#b5eafa');d.line((x,y-2,x,y+2),'#ffefa5')
    if name in ('ferry','east','west','sand'):
        d=ImageDraw.Draw(scene); x=225 if name!='west' else 85; y=51
        d.polygon([(x-23,y),(x-12,y+7),(x+16,y+7),(x+24,y)],'#5e3641');d.line((x-24,y,x+24,y),'#e8b666',2)
        d.line((x,y,x,y-29),'#382849',2);d.polygon([(x+2,y-29),(x+2,y-3),(x+19,y-3)],'#f1c787')
        d.polygon([(x-2,y-23),(x-2,y-3),(x-15,y-3)],'#a85148')
        if name=='ferry': glow(scene,x-10,y-5,14,(255,221,105))
    if name in ('lit','watch','pear','shift','chorus','ore'):
        for i in range({'watch':1,'ore':6,'shift':7}.get(name,5)):
            x,y=20+i*44,16+(i%3)*4
            glow(scene,x,y,15,(255,156,42)); d=ImageDraw.Draw(scene)
            d.line((x,1,x,y-4),'#573646'); d.rectangle((x-3,y-4,x+3,y+4),'#9a423e'); d.rectangle((x-2,y-3,x+2,y+3),'#ffbb4f'); d.line((x,y-2,x,y+2),'#fffbc3',2)
    for sprite,x,bottom,h in actors:
        image=fit(sprite,h); left=x-image.width//2; top=bottom-h
        d=ImageDraw.Draw(scene); d.ellipse((x-h//3,bottom-3,x+h//3,bottom+1),'#35273e')
        silhouette=Image.new('RGBA',image.size,'#2e1c31');silhouette.putalpha(image.getchannel('A'))
        scene.alpha_composite(silhouette,(left+1,top+1));scene.alpha_composite(image,(left,top))
    d=ImageDraw.Draw(scene)
    # Every page is stitched into the same travel diary with a red sword knot.
    for flip in [False,True]:
        if flip:scene=ImageOps.mirror(scene); d=ImageDraw.Draw(scene)
        for i in range(13):
            d.line((i,0,i,12-i),'#251d39');d.line((i,87,i,75+i),'#251d39')
        d.line((2,2,40,2),'#fbcc75');d.line((2,2,2,21),'#fbcc75')
        d.line((2,85,35,85),'#fbcc75');d.line((2,85,2,69),'#fbcc75')
        if flip:scene=ImageOps.mirror(scene); d=ImageDraw.Draw(scene)
    line=[(x,80+round(2*math.sin(x/9))) for x in range(3,317)]
    d.line([(x,y+2) for x,y in line],'#48243b');d.line(line,'#c73644',2);d.line(line,'#ff8770')
    d.polygon([(26,73),(33,80),(26,87),(19,80)],'#80273a');d.line([(26,74),(32,80),(26,86),(20,80),(26,74)],'#ffda7e');d.rectangle((25,79,27,81),'#ffe9a8')
    final=scene.convert('RGB').quantize(colors=160,dither=Image.Dither.NONE)
    final.save(OUT/(name+'.png'));pages[name]=final.convert('RGB')

idle=hero(); walk=hero('walk',250); run=hero('run',120); attack=hero('X',249); dash=hero('A',128.5)
def np(id,x,h=51):return person(id),x,75,h
def me(x,pose=idle,h=52):return pose,x,76,h
illustration('south',town(720,682),[me(121),np('guard',196)],True)
illustration('roll',town(631,359),[np('granny',92),me(157),np('mayor',225)],True)
illustration('bridge',town(228,452,'bridge_open'),[me(152,run)])
illustration('clock',town(1304,255,'clock_ringing'),[me(113,walk)],True)
illustration('path',field('monsters',.25,.61),[me(126,walk)])
illustration('gate',field('monsters',.44,.61,'sentry'),[me(107,attack), (foe(1,'gatekeeper_p2'),219,77,73)])
illustration('pear',town(578,580,'lamps_all_on'),[me(113),np('granny',182)],True,True)
illustration('ore',field('mine',.23,.4),[me(117),np('smith',184)],False,True)
illustration('wind',field('mine',.12,.42),[me(176,hero('jump',280),60)])
illustration('pump',field('mine',.94,.46),[me(108,run)],False,True)
illustration('hammer',field('mine',.4,.57,'boss'),[me(108,dash), (foe(2,'mine_overseer_p2'),207,78,75)])
illustration('shift',town(902,191),[np('smith',157)],True,True)
illustration('sand',field('rift',.08,.59),[me(87),np('bard',145)])
illustration('east',field('rift',.45,.4),[me(115,walk)])
illustration('west',field('rift',.98,.39),[me(202,ImageOps.mirror(walk))],False,True)
illustration('tide',field('rift',.21,.5,'boss'),[me(113,hero('D',180)),(foe(3,'rift_lockmaster_p2'),215,78,75)])
illustration('ferry',field('rift',.7,.5),[np('bard',119)],False,True)
illustration('dial',town(609,505),[me(131),np('mage',196)],False,True)
illustration('dawn',field('court',.36,.48),[me(155,run)],True)
illustration('dusk',field('court',.8,.38),[me(225,ImageOps.mirror(attack))],False,True)
illustration('keeper',field('court',.7,.64,'boss'),[me(104,hero('S',343)),(foe(4,'court_keeper_p2'),206,78,72)])
illustration('star',town(672,549),[np('mage',181,62)],True,True)
illustration('blank',field('court',.5,.41,'boss'),[me(113),me(224,ImageOps.mirror(idle))],False,True)
illustration('chorus',town(701,468,'lamps_all_on'),[np(w,38+i*40,40) for i,w in enumerate(['smith','mayor','granny','bard','mage','guard'])]+[me(280,ImageOps.mirror(idle),43)],True,True)
illustration('lit',town(677,642,'lamps_all_on'),[np('guard',108),me(205,ImageOps.mirror(walk))],True,True)
illustration('watch',town(737,737,'lamp_gate_on'),[me(177)],False,True)
expected=re.findall(r'Add\(\d, "(\w+)"', (HERE/'Runtime/StoryBook.cs').read_text(encoding='utf8'))
assert set(expected)==set(pages) and len(expected)==len(pages)
sheet=Image.new('RGB',(650,13*92),'#151425')
for i,k in enumerate(expected):sheet.paste(pages[k],(4+(i%2)*323,2+(i//2)*92))
sheet.save(HERE/'preview.png')
