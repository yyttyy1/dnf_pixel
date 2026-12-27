"""Town composite at native resolution, name clearance, contact poses and closeups."""
import os
from PIL import Image,ImageFont,ImageDraw
from motion import AG,OUT,CAST,COUNT,TICK

REVIEW=OUT/'review'
TOWN=AG/'art/maps/dusk-town-rework-v1/production-a/districts-v02/world.png'
world=Image.open(TOWN).convert('RGBA')
assert world.size==(1536,864)
fontpath=os.environ.get('J39_FONT','C:/Windows/Fonts/msyhbd.ttc')
def typeface(size):return ImageFont.truetype(fontpath,size)
def frames(tag):return [Image.open(OUT/'frames'/tag/f'{f:02}.png').convert('RGBA') for f in range(COUNT)]
figures={tag:frames(tag) for tag in CAST}
label=typeface(10)

def draw_npc(tile,tag,f,x,y):
    active=figures[tag][f]
    shade=Image.new('RGBA',tile.size)
    d=ImageDraw.Draw(shade)
    for w,h in ((20,4),(26,2)):
        d.rectangle((x-w//2,y-h//2-1,x+w//2-1,y+h//2-2),fill=(55,35,37,82))
    tile.alpha_composite(shade)
    tile.alpha_composite(active,(x-32,y-58))
    # Panel from rect.y-34 through rect.y-2 in 2x UI coordinates.
    top=y-58-17
    assert top+16<=y-58+active.getbbox()[1]-2
    d=ImageDraw.Draw(tile)
    d.rectangle((x-25,top,x+25,top+15),fill='#34252a',outline='#dab27a')
    d.text((x,top+7),CAST[tag][1],anchor='mm',font=label,fill='#ffefb4')

def loop(name,images):
    # One shared colour map prevents a changing background from a local GIF palette.
    contact=Image.new('RGB',(images[0].width*3,images[0].height*2))
    for i,im in enumerate(images[::4]):contact.paste(im,(i%3*im.width,i//3*im.height))
    pal=contact.quantize(256,dither=Image.Dither.NONE)
    converted=[im.convert('RGB').quantize(palette=pal,dither=Image.Dither.NONE) for im in images]
    converted[0].save(REVIEW/f'{name}.gif',save_all=True,append_images=converted[1:],duration=TICK,
                      loop=0,optimize=False,disposal=1)

def town():
    wide=world.copy();tiles=[];close=[]
    for f in range(COUNT):
        grid=Image.new('RGBA',(3*166,2*116),'#251e28')
        near=Image.new('RGBA',(3*72,2*72),'#443846')
        for i,(tag,(_,name,x,y,_,keys)) in enumerate(CAST.items()):
            if f==0:draw_npc(wide,tag,keys[2],x,y)
            tile=world.crop((x-82,y-92,x+82,y+22))
            draw_npc(tile,tag,(f+i*3)%COUNT,82,92)
            grid.paste(tile,(1+i%3*166,1+i//3*116))
            card=Image.new('RGBA',(70,70),'#c8b79d' if i%2==0 else '#dfd3bb')
            shadow=ImageDraw.Draw(card)
            shadow.ellipse((20,58,50,63),fill='#ac977f')
            card.alpha_composite(figures[tag][f],(3,3))
            near.paste(card,(1+i%3*72,1+i//3*72))
        tiles.append(grid);close.append(near.resize((864,576),Image.Resampling.NEAREST))
    wide.save(REVIEW/'town.png')
    loop('street-1x',tiles);loop('actors-4x',close)
    tiles[0].save(REVIEW/'street-1x.png',save_all=True,append_images=tiles[1:],duration=TICK,loop=0)

def sheet():
    card=Image.new('RGBA',(1380,1236),'#251e2b')
    d=ImageDraw.Draw(card)
    d.text((20,12),'暮铃镇  /  街坊待机',font=typeface(24),fill='#fce4b4')
    d.text((1358,26),'首列：选定静稿    ·    后五列：动作关键格    ·    3×',anchor='rm',font=typeface(15),fill='#dbc69c')
    for i,(tag,(_,name,_,_,action,keys)) in enumerate(CAST.items()):
        y=54+i*196
        d.text((22,y+48),tag+'   '+name,font=typeface(22),fill='#ffdfa3')
        d.text((22,y+88),action,font=typeface(18),fill='#f2e5d3')
        d.text((22,y+125),'24 格 · 2.88 秒',font=typeface(14),fill='#c9b4af')
        for j,f in enumerate(keys):
            x=184+198*j
            d.rectangle((x,y,x+191,y+191),fill='#e4cfab' if j==0 else '#b6a79b' if i%2==0 else '#c3b6a7')
            actor=Image.open(AG/'art/production-v1/npc-v01/sprites'/f'{tag}.png').convert('RGBA') if not j else figures[tag][f]
            card.alpha_composite(actor.resize((192,192),Image.Resampling.NEAREST),(x,y))
            d.text((x+6,y+3),'原' if not j else f'{f:02}',fill='#574146',font=typeface(12))
    card.save(REVIEW/'key-poses.png')

if __name__=='__main__':town();sheet()
