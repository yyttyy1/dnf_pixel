"""Render review only. Dark background goes on review images, never on slots."""
from poses import OUT,TIMES,NAMES
from PIL import Image,ImageDraw

DEST=OUT/'review'
BG='#33445C'
CROP=(72,42,235,185)

def read(t,slot='Full'):
    return Image.open(OUT/'pixel'/f'{t:03}'/(slot+'.png')).convert('RGBA')

def preview(t,scale=1,mirror=False):
    shot=Image.new('RGB',(192,144),BG)
    cel=read(t).crop(CROP)
    if mirror:cel=cel.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    shot.paste(cel,(14,0),cel)
    return shot.resize((shot.width*scale,shot.height*scale),Image.Resampling.NEAREST)

def timeline(hit):
    return [(t,int(f['hold_ms'])+(70 if hit and t==249 else 0)) for t,f in TIMES.items() if t<520]

def playback(hit,scale=2,slow=1,mirror=False):
    plan=timeline(hit)
    images=[preview(t,scale,mirror) for t,_ in plan]
    durations=[dt*slow for _,dt in plan]
    stem='hit' if hit else 'empty'
    if slow>1:stem+='-slow'
    if mirror:stem+='-left'
    path=DEST/f'{stem}.apng'
    images[0].save(path,format='PNG',save_all=True,append_images=images[1:],duration=durations,loop=0)

def sheets():
    sel=[0,145,200,210,220,249,270,300,315,340,362,373,420,490,520]
    im=Image.new('RGB',(192*5,164*3),'#28364D')
    for i,t in enumerate(sel):
        x,y=(i%5)*192,(i//5)*164
        im.paste(preview(t),(x,y))
        ImageDraw.Draw(im).text((x+12,y+147),f'{t:03} ms',fill='#E7D8C3')
    im.save(DEST/'key-poses.png')
    im=Image.new('RGB',(5*122,186),BG)
    for i,name in enumerate(NAMES):
        cel=read(315,name).crop((90,45,196,185))
        x=i*122+8; im.paste(cel,(x,12),cel)
        ImageDraw.Draw(im).text((x,157),name,fill='#E7D8C3')
    im.resize((2*im.width,2*im.height),Image.Resampling.NEAREST).save(DEST/'slots.png')

if __name__=='__main__':
    DEST.mkdir(exist_ok=True)
    for hit in (False,True):playback(hit)
    playback(True,slow=4);playback(False,slow=4,mirror=True)
    sheets()
