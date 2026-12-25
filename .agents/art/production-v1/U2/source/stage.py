"""1194 × 672 registration pass. Independent actor/ground masks for the HUD audits."""
from parts import *
from dataclasses import dataclass
WORLD=(1194,672)
VIEW=(1280,720)
F3=obj(P/'F3/manifest.json')
TRACE={int(r['tick']):r for r in obj(P/'S3/trace.json')}
def paste(dst,spr,x,y,u,v,flip=False):
    if flip: spr,u=ImageOps.mirror(spr),spr.width-u
    dst.alpha_composite(spr,(round(x-u),round(y-v)))

def field(layer,name,x,y,index=8,left=False):
    clip=F3['clips'][name]
    f=clip['frames'][index]['frame']; u,v,w,h=[f[k] for k in ('x','y','w','h')]
    stamp=art(P/'F3'/clip['image']).crop((u,v,u+w,v+h))
    a=F3['attacks'].get(name)
    if a and a['travel']:
        d=(x-68 if left else 1126-x)-a['radius']
        trim=max(0,a['travel']-d)
        if trim:
            cap=w-22; short=stamp.crop((0,0,w-trim,h))
            short.paste(stamp.crop((cap,0,w,h)),(cap-trim,0)); stamp=short
    paste(layer,stamp,x,y,*clip['origin'],left)

def target(layer,x,y,progress):
    if not progress:return
    for q,opacity in ((1,1),(progress,.7)):
        w,h=round(248*q),round(88*q)
        a=Image.new('RGBA',(w,h))
        for j in range(h):
            for i in range(w):
                r=((i+.5-w/2)/(w/2))**2+((j+.5-h/2)/(h/2))**2
                if r>1:continue
                c=(255,174,65,255) if r>.95 else (255,50,23,245) if r>.87 else (255,19,40,96)
                a.putpixel((i,j),(*c[:3],round(c[3]*opacity)))
        paste(layer,a,x,y,w//2,h//2)

@dataclass
class Actor:
    role:str; x:int; y:int; file:str=''; hp:float=0; maximum:int=0
    dmg:float=0; flash:float=0; marker:bool=False; flip:bool=False

def stage(name,actors,warnings):
    base=art(P/name).resize(WORLD,NEAR)
    bodies,ground,feet=(Image.new('RGBA',WORLD) for _ in range(3))
    for row in warnings:
        if row[0]=='dojo':target(ground,*row[1:])
        else:field(ground,*row)
    for actor in sorted(actors,key=lambda a:(a.y,int(a.role=='hero'))):
        a=actor
        if a.role=='hero':part,anchor=hero,(64,115)
        else:
            part=art(P/a.file)
            anchor={'boss':(128,212),'post':(48,96)}.get(a.role,(64,116))
            if 'attack_06' in a.file:
                part=part.copy()
                paste(part,art(P/'E2/props/stone_06.png'),77,26,14,14)
                part.alpha_composite(art(P/'E2/thumb/attack_06.png'))
        radius=46 if a.role=='boss' else 32
        ImageDraw.Draw(feet).ellipse((a.x-radius,a.y-7,a.x+radius-1,a.y+6),(23,13,38,132))
        paste(bodies,part,a.x,a.y,*anchor,a.flip)
    base.alpha_composite(feet);base.alpha_composite(ground);base.alpha_composite(bodies)
    return base,bodies.getchannel('A'),ground.getchannel('A'),feet.getchannel('A')

def view(pic,size=VIEW):
    f=min(size[0]/WORLD[0],size[1]/WORLD[1]); w,h=map(lambda n:round(f*n),WORLD)
    result=Image.new(pic.mode,size,C['outline'] if pic.mode=='RGBA' else 0)
    result.paste(pic.resize((w,h),NEAR),((size[0]-w)//2,(size[1]-h)//2))
    return result

def drill(tick):
    state=TRACE[tick]; x,y=map(round,state['xy']); hero=Actor('hero',*map(round,state['hero']))
    targets=[hero]
    if state['hp']>0:
        path='hit_right/00_strike' if tick==91 else 'reset/04_idle'
        targets.append(Actor('post',x,y,'S3/frames/'+path+'.png',state['hp'],36 if tick==91 else 48,state['damage'],state['flash']))
    return 'S3/plates/dojo-floor-test.png',targets,[('dojo',x,y,state['warning'])]
