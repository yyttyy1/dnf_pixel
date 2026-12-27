"""P01 proofs. Map and character art never enter the transparent atlas."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import json, hashlib

out=Path(__file__).resolve().parents[1]
root=out.parents[4]
tmp=root/'.agents/tmp/p4-prep-p01'
proof=out/'review'
proof.mkdir(exist_ok=True)
town=root/'Assets/Resources/TownV02'
base=Image.open(town/'town_base.bytes').convert('RGBA')
plank=base.copy()
plank.alpha_composite(Image.open(town/'town_bridge_open.bytes'))
deck=plank.crop((148,459,237,476))
mage=root/'.agents/art/production-v1/summoner-v01/C3-idle-v01/frames'
cel=Image.open(mage/'body/00.png').convert('RGBA')
for layer in ('spirit','fx'):cel.alpha_composite(Image.open(mage/layer/'00.png'))
fighter=Image.open(town/'Hero/base.bytes').crop((1536,768,1792,960)) # i00, slot 38
nearest=Image.Resampling.NEAREST
hero={k:art.resize((112,84),nearest) for k,art in [('sword',fighter),('mage',cel)]}
meta=json.loads((out/'quay.json').read_text('utf8'))
atlas=Image.open(out/'quay.png')
signs=out.parent/'P02/art/24'
offsets={'south_ring':(68,-24),'home_ring':(64,-10)}
used=[town/'town_base.bytes',town/'town_bridge_open.bytes',town/'Hero/base.bytes']
used.extend(mage/folder/'00.png' for folder in ('body','spirit','fx'))
symbols={}
for tag in offsets:
    for variant in ['idle','near']:
        path=signs/f'{tag}_{variant}.png'
        if path.is_file():
            symbols[tag,variant]=Image.open(path).convert('RGBA')
            used.append(path)
assert len(symbols) in (0,4)

def key(state,i):
    clip=meta['clips'][state]
    if not clip['loop'] and i>=clip['count']:return Image.new('RGBA',(80,80))
    n=clip['first']+i%clip['count']
    x,y=80*(n%8),80*(n//8)
    return atlas.crop((x,y,x+80,y+80))

def lay_actor(img,x,y,role,left=False):
    shadow=Image.new('RGBA',(26,4))
    d=ImageDraw.Draw(shadow)
    for r in [(3,0,22,3),(0,1,25,2)]:d.rectangle(r,(55,35,37,82))
    img.alpha_composite(shadow,(x-13,y-2))
    img.alpha_composite(ImageOps.mirror(hero[role]) if left else hero[role],(x-56,y-79))

def lay_fx(img,x,y,state,i):
    if state!='off':img.alpha_composite(key(state,i),(x-40,y-60))

def scene(loc,state,i,role=None,pair=False,signed=True,walk=0):
    m=meta['maps'][loc]
    x,y=m['center']
    if loc=='dusk_town':
        # 640x360 camera on south street, centre at the pad. No J40 decoration baked in.
        img=base.crop((x-320,y-180,x+320,y+180)); x,y=320,180
    else:
        # Small material swatch from the town's existing bridge. J41 is not built yet.
        img=Image.new('RGBA',(640,360),'#233746')
        for j in range(10):
            for k in range(2):
                board=ImageOps.mirror(deck) if (j+k)%2 else deck
                img.paste(board,(231+k*89,159+j*17))
    if signed and symbols and state!='off':
        tx,ty=offsets[m['ring']]
        glyph=symbols[m['ring'],'near' if state in ('respond','depart') else 'idle']
        img.alpha_composite(glyph,(x+tx-12,y+ty-12))
    if state=='arrive':
        lay_fx(img,x,y,'idle',i//2)
        landings=m['pair'] if pair else [m['solo']]
        points=[(u-m['center'][0]+x,v-m['center'][1]+y) for u,v in landings]
        for u,v in points:lay_fx(img,u,v,state,i)
        for k,(u,v) in enumerate(points):lay_actor(img,u,v,'mage' if k else role,loc=='dusk_town')
    else:
        lay_fx(img,x,y,state,i)
        if role:lay_actor(img,x-walk,y,role)
    return img.crop((x-88,y-112,x+88,y+28))

ink='#f8edcd'
teal='#72edd4'
gold='#f3c078'
paper='#111d2a'
small='#b1c7cc'
fonts=Path('C:/Windows/Fonts')
def write(d,x,y,text,size=17,color=ink,strong=False):
    f=ImageFont.truetype(str(fonts/('msyhbd.ttc' if strong else 'msyh.ttc')),size)
    d.text((x,y),text,font=f,fill=color,anchor='lt')

def plates():
    # No additional cuts or composites are inputs to the atlas.
    board=Image.new('RGB',(1152,840),paper)
    d=ImageDraw.Draw(board)
    write(d,26,23,'响玉   /   暮铃镇往返候钟埠',27,ink,True)
    write(d,820,33,'P01    ·    静音试摆    /    2× 点采样',18,teal)
    d.line((26,69,1126,69),fill='#395061')
    for j,(name,loc) in enumerate([('南街    (846, 602)    ·    暮铃镇底图','dusk_town'),('南栈桥    (320, 280)    ·    木桥材质试板，非候钟埠成图','bell_quay')]):
        y=83+352*j
        write(d,26,y,name,17,gold,True)
        for k,(state,i,role,label) in enumerate([('idle',3,None,'01   沿槽待机'),('respond',4,'mage','02   近身应铃'),('depart',7,'sword','03   确认后升起'),('arrive',5,'sword','04   落点余光')]):
            x=26+k*279
            shot=scene(loc,state,i,role,j==1)
            # Keep real 1x at top and below, magnify the foot area only for reading the glyphs.
            board.paste(shot,(x+44,y+32))
            if state=='arrive' and j==1:detail=shot.crop((22,4,154,68))
            elif state=='arrive':detail=shot.crop((0,64,132,128))
            else:detail=shot.crop((44,64,176,128))
            board.paste(detail.resize((264,128),nearest),(x,y+175))
            write(d,x+5,y+313,label,16,ink,True)
            write(d,x+191,y+315,f"{i*meta['clips'][state]['frameMs']} ms",14,small)
    write(d,26,794,'原寸在上，脚边 2× 在下。两人落点相隔 48 px，各播一份余光。',16,small)
    if symbols:write(d,788,794,'P02 路标试贴    ·    不含 J40 / J41 阵座',16,teal)
    board.save(proof/'contact.png')

def animate():
    # No in-game movement or timing implied between poses; each animation plays its own real frame times.
    frames=[];times=[]
    for state in ('idle','respond','depart','arrive'):
        clip=meta['clips'][state]
        for i in range(clip['count']):
            bg=Image.new('RGB',(740,330),paper); d=ImageDraw.Draw(bg)
            write(d,13,12,'南街   /   暮铃镇',16,ink,True)
            write(d,381,12,'南栈桥   /   木桥材质试板',16,ink,True)
            write(d,252,12,{'idle':'沿槽待机','respond':'近身应铃','depart':'确认传送','arrive':'落点余光'}[state],16,teal)
            for j,loc in enumerate(('dusk_town','bell_quay')):
                role=None if state=='idle' else ('mage' if j and state!='arrive' else 'sword')
                shot=scene(loc,state,i,role,j==1)
                bg.paste(shot.resize((352,280),nearest),(12+364*j,38))
            frames.append(bg);times.append(clip['frameMs'])
    frames[0].save(proof/'motion.png',format='PNG',save_all=True,append_images=frames[1:],loop=0,duration=times,disposal=0,blend=0)

if __name__=='__main__':
    plates();animate()
    (proof/'sources.sha256').write_text(''.join(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(root).as_posix()}\n' for f in used),'utf8')
