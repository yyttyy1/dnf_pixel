"""Motion proof with the captured controller traces. Silent, nearest-neighbour."""
from paint import *
from math import ceil

REV=OUT/'review';REV.mkdir(exist_ok=True)
N=Image.Resampling.NEAREST
BG='#253650'; GRID='#344963'; FG='#ebf0fb'; ANCHOR='#69e1cc'; MUTED='#aebfd5'
with (OUT.parent/'samples.json').open(encoding='utf8') as f: routes=json.load(f)

def bg(size):return Image.new('RGB',size,BG)
def plate(canvas,im,x,y):canvas.paste(im,(x,y),im)
def anim(name,frames,ms):
    frames[0].save(REV/(name+'.apng'),format='PNG',save_all=True,append_images=frames[1:],duration=ms,loop=0,
                   disposal=0,blend=0,optimize=False)
    with Image.open(REV/(name+'.apng')) as im:
        n=0
        for i in range(im.n_frames):
            im.seek(i); count=im.info['duration']/ms
            assert count.is_integer() and count>0,(name,i,count)
            b=im.convert('RGB').tobytes()
            for _ in range(int(count)):
                assert frames[n].tobytes()==b,(name,i,n)
                n+=1
        assert n==len(frames),(name,n,len(frames))

def sheet():
    W,H=132,148
    a=bg((W*5,H));d=ImageDraw.Draw(a);d.line((12,136,a.width-12,136),GRID)
    for i,t in enumerate([-1,0,110,220,330]):
        im=idle if t<0 else png(OUT/'pixel'/f'{t:03}'/'Full.png')
        plate(a,im.crop((89,44,220,185)),i*W,0)
        d.text((W*i+6,134),'IDLE' if t<0 else f'{t:03} ms',fill=FG)
    a.save(REV/'poses-1x.png');a.resize((a.width*2,a.height*2),N).save(REV/'poses-2x.png')
    a=bg((132*6,150));d=ImageDraw.Draw(a)
    folder=OUT/'pixel/000'
    for i,k in enumerate((*SLOTS,'Full')):
        plate(a,png(folder/(k+'.png')).crop((89,44,220,185)),132*i,0)
        d.text((132*i+6,136),k,fill=FG)
    a.resize((a.width*2,a.height*2),N).save(REV/'parts.png')
    a=bg((132*4,146));d=ImageDraw.Draw(a)
    for i,t in enumerate(range(0,440,110)):
        p=png(OUT/'pixel'/f'{(t-10)%440:03}'/'Full.png');q=png(OUT/'pixel'/f'{t:03}'/'Full.png')
        def tint(img,color):
            out=Image.new('RGBA',SIZE,color);out.putalpha(img.getchannel('A').point(lambda x:x//2));return out
        after=tint(q,(114,211,255,128));prev=tint(p,(255,133,110,128));prev.alpha_composite(after)
        plate(a,prev.crop((89,44,220,185)),132*i,0)
        d.text((132*i+6,132),f'{(t-10)%440:03} > {t:03} ms',fill=FG)
    a.resize((a.width*2,a.height*2),N).save(REV/'onion.png')

def loop():
    frames=[]
    for t in range(0,440,10):
        im=bg((142,145));plate(im,png(OUT/'pixel'/f'{t:03}'/'Full.png'),-84,-42)
        frames.append(im)
    anim('walk-1x',frames,10)
    anim('walk-slow-3x',[im.resize((426,435),N) for im in frames],40)

def raster(img,p,pos,window):
    x,y=pos; sx=p['face']/p['scale']; sy=1./p['scale']
    return img.transform(window,Image.Transform.AFFINE,(sx,0,128-x*sx,0,sy,179.5-y*sy),N)

@lru_cache(None)
def route_frame(key,index):
    p=routes[key][index];s=p['support'];scale=p['scale'];face=p['face']
    t=round(p['phase_ms']/10)*10%440
    if p['state']=='idle' or p['blend']<.10:
        return idle,p['root'],None,None,None
    img,parts,draw,k,boots=render(t,p)
    lx,ly=k['sole.'+s]; px,py=p['plant']
    x,y=(round(px)-(lx-128)*scale*face,round(py)-(ly-179.5)*scale)
    return img,(x,y),(round(px),round(py)),boots[s],k

def panel(key,i,size,marked):
    seq=routes[key];p=seq[i];scene,axis=key.split(':')
    scale=p['scale']; minx,miny=map(min,zip(*(v['root'] for v in seq)));maxx,maxy=map(max,zip(*(v['root'] for v in seq)))
    off=(round((minx+maxx)/2-size[0]/2),round((miny+maxy)/2-size[1]/2-52*scale))
    img,origin,pt,_,k=route_frame(key,i)
    a=bg(size);d=ImageDraw.Draw(a)
    for x in range((-off[0])%16,a.width,16):
        for y in range((-off[1])%16,a.height,16): d.point((x,y),GRID)
    d.text((9,6),f'{scene.upper()} {scale:.2f}  /  {axis.upper()}',fill=MUTED)
    frame=raster(img,p,(origin[0]-off[0],origin[1]-off[1]),size)
    assert not (frame.getbbox()[0]==0 or frame.getbbox()[2]==size[0] or frame.getbbox()[1]==0 or frame.getbbox()[3]==size[1]),(key,i,frame.getbbox())
    plate(a,frame,0,0)
    if marked and pt:
        x,y=(pt[0]-off[0],pt[1]-off[1]);d.line((x-2,y,x+2,y),ANCHOR,1)
    return a

def replay(out,cols,step=20,marked=True,ms=None):
    W,H=368,282
    keys=[f'{scene}:{axis}' for scene in ['battle','town'] for axis in cols]
    count=ceil(max(routes[k][-1]['t'] for k in keys)/step)+1
    frames=[]
    for i in range(count):
        g=bg((W*len(cols),H*2))
        for j,k in enumerate(keys):
            n=min(range(len(routes[k])),key=lambda j:abs(routes[k][j]['t']-i*step))
            g.paste(panel(k,n,(W,H),marked),(W*(j%len(cols)),H*(j//len(cols))))
        frames.append(g)
    anim(out,frames,step if ms is None else ms)

if __name__=='__main__':
    sheet();loop()
    replay('start-turn-stop',('left','turn'),ms=20)
    replay('depth-diagonal',('up','down','ne','se'))
    replay('unmarked',('right','ne'),marked=False)
    print('review: stills and 5 lossless animation files')
