"""Use the actual v03 RGBA captures. Positions and all errors use native px, not zoomed px."""
from PIL import Image,ImageDraw,ImageFont
import json,math
from functools import lru_cache
from audit import OUT,routes,absolute,fixed,snap

times=json.loads((OUT/'playback.json').read_text())
QA='#132034';RULE='#273a53';INK='#e6e7f2';A='#ffaf7f';B='#5be5c7';FG='#9ab0ce'
N=Image.Resampling.NEAREST
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
mono=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',13)
labels={'up':'向上','down':'向下','ne':'右上','se':'右下','turn':'起步 · 转身 · 停步','blocked':'贴墙与受阻','right':'向右'}


@lru_cache(maxsize=48)
def art(key,i):
    if key=='old':
        folder=OUT.parent/'walk-v3'
        file=folder/'frames'/f'swordsman_walk_{i}.png' if i>=0 else folder/'render'/'start-000.png'
    else:file=OUT/'capture'/f'{key.replace(":","-")}-{i:03d}.png'
    with Image.open(file) as im:
        pic=im.convert('RGBA')
        l,t,r,b=pic.getbbox()
        assert l>0 and t>0 and r<pic.width and b<pic.height
        return pic.resize((256,192),Image.Resampling.BOX)


def info(key,i,new=True):
    p=routes[key][i]
    world=absolute(p) if new else fixed(p)
    # Snap the composite so that the support marker, not the root, is on a pixel center.
    root=tuple(a+round(b)-b for a,b in zip(p['root'],world)) if new else snap(p['root'])
    if new:img=art(key,i)
    else:img=art('old',int(p['raw_ms']//110)%4 if p['state']=='walk' else -1)
    return p,world,root,img


def raster(img,p,root,window,origin):
    x,y=[a-b for a,b in zip(root,origin)]
    sx=p['face']/p['scale']; sy=1./p['scale']
    return img.transform(window,Image.Transform.AFFINE,(sx,0,128-x*sx,0,sy,179.5-y*sy),N)


def examine():
    stats={}; count=0
    for key,ids in times.items():
        if not ids:continue
        offsets=[];deltas=[];last=None;visible=0
        for i in ids:
            p,w,r,img=info(key,i)
            ox,oy=snap(w)
            rgba=raster(img,p,r,(16,16),(ox-8,oy-8))
            alpha=rgba.getchannel('A')
            # Support point is the outsole boundary. Measure nearest occupied pixel center
            # in the composited alpha; overlapping legs are not isolated by this test.
            d=min((math.hypot(x+.5-8,y+.5-8) for y in range(16) for x in range(16) if alpha.getpixel((x,y))>=128),default=99)
            visible+=d<1
            offsets.append(d)
            slot=(p['support']=='R')==(p['face']==1)
            if slot==last:deltas.append(math.dist((ox,oy),anchor))
            else:anchor=(ox,oy)
            last=slot;count+=1
        stats[key]=dict(frames=len(ids),alpha_adjacent=visible,max_nearest_alpha_center_px=max(offsets),same_boot_marker_px=max(deltas,default=0))
    result=dict(total=count,adjacent=sum(r['alpha_adjacent'] for r in stats.values()),
                max_alpha_center_px=max(r['max_nearest_alpha_center_px'] for r in stats.values()),
                max_marker_px=max(r['same_boot_marker_px'] for r in stats.values()),by_clip=stats)
    (OUT/'raster.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Raster:',{k:v for k,v in result.items() if k!='by_clip'},flush=True)


def layer(key,frame_i,new,size):
    ids=times[key]; seq=routes[key]; i=ids[min(frame_i,len(ids)-1)]
    p,w,r,img=info(key,i,new)
    xs,ys=zip(*[v['root'] for v in seq]); width,height=size; scale=p['scale']
    # Integer crop origin, fixed across both panels; no tracking camera.
    ox=round((min(xs)+max(xs))/2-width/2+ (0 if key.endswith(':turn') else 25*scale))
    oy=round((min(ys)+max(ys))/2-height/2-48*scale)
    panel=Image.new('RGB',size,QA); d=ImageDraw.Draw(panel)
    for y in range((-oy)%16,height,16):
        d.line((0,y,width,y),'#1c2d44')
        for x in range((-ox)%16,width,16):d.point((x,y),'#475a70')
    frame=raster(img,p,r,size,(ox,oy))
    l,t,rr,bb=frame.getbbox()
    assert l>0 and t>0 and rr<width and bb<height,(key,i,frame.getbbox())
    panel.paste(frame,mask=frame.getchannel('A'))
    if new or p['state']=='walk':
        px,py=round(w[0]-ox),round(w[1]-oy)
        c=B if new else A
        if not new:
            phase=int(p['raw_ms']//110)
            j=i
            while j>0 and seq[j-1]['state']=='walk' and seq[j-1]['face']==p['face'] and int(seq[j-1]['raw_ms']//110)==phase:j-=1
            u,v=fixed(seq[j]);d.line((round(u-ox),round(v-oy)+2,px,py+2),'#be7152',1)
        d.line((px-3,py+2,px+3,py+2),c)
    return panel


def comparison(route,index):
    out=Image.new('RGB',(720,470),'#0c1626');d=ImageDraw.Draw(out)
    d.text((16,9),'H4   /   '+labels[route],font=font,fill=INK)
    d.text((565,11),f'440 ms  |  {index*20:04d} ms',font=mono,fill=FG)
    for c,new in enumerate((False,True)):
        x=12+c*353
        d.text((x+4,36),'支撑点补偿  ·  短换撑' if new else '四格静图直接跟随位移',font=font,fill=B if new else A)
        for scene,y,h in [('battle',64,221),('town',290,174)]:
            panel=layer(scene+':'+route,index,new,(343,h))
            out.paste(panel,(x,y))
            d.text((x+7,y+4),'BATTLE  1.00' if scene=='battle' else 'TOWN    0.44',font=mono,fill=FG)
    return out


def gif(name,imgs,delay=20):
    pal=[im.convert('P',palette=Image.Palette.ADAPTIVE,colors=192,dither=Image.Dither.NONE) for im in imgs]
    pal[0].save(OUT/name,save_all=True,append_images=pal[1:],duration=delay,loop=0,disposal=2,optimize=False)
    ms=0
    with Image.open(OUT/name) as check:
        for n in range(check.n_frames):check.seek(n);ms+=check.info['duration']
    assert ms==len(pal)*delay,(name,ms)
    print(name,len(pal),ms,flush=True)


def deliver():
    for name,clips in [('depth.gif',('up','down')),('diagonal.gif',('ne','se')),('turn.gif',('turn',)),('block.gif',('blocked',))]:
        frames=[comparison(route,i) for route in clips for i in range(max(len(times[s+':'+route]) for s in ('battle','town')))]
        gif(name,frames)
        if name=='turn.gif':gif('turn-slow.gif',frames,80)
        if name=='depth.gif':frames[22].save(OUT/'comparison.png')
    unmarked()
    onions()


def unmarked():
    frames=[]
    for key in ['battle:down','town:down','battle:ne','town:ne','town:right']:
        xs,ys=zip(*[v['root'] for v in routes[key]])
        origin=(round((min(xs)+max(xs))/2-120),round((min(ys)+max(ys))/2-158))
        for i in times[key]:
            p,w,r,img=info(key,i)
            frm=raster(img,p,r,(288,220),origin)
            l,t,rr,bb=frm.getbbox()
            assert l>0 and t>0 and rr<288 and bb<220,(key,i,frm.getbbox())
            plate=Image.new('RGB',frm.size,QA);plate.paste(frm,mask=frm.getchannel('A'))
            frames.append(plate.resize((576,440),N))
    gif('motion.gif',frames)


def onions():
    sheet=Image.new('RGB',(4*148,3*138),QA)
    for n,key in enumerate(('battle:up','battle:se','town:down')):
        for j,at in enumerate((180,220,260,300)):
            find=lambda ms:min(times[key],key=lambda i: abs(routes[key][i]['t']-ms))
            p,w,r,img=info(key,find(at));x,y=snap(p['root'])
            origin=(x-50,y-119);size=(148,138)
            view=Image.new('RGB',size,QA)
            for offset,col in [(-20,'#a86059'),(20,'#4a78a1'),(0,None)]:
                pp,ww,rr,im=info(key,find(at+offset));frm=raster(im,pp,rr,size,origin)
                view.paste(col or frm,(0,0,*size),frm.getchannel('A'))
            sheet.paste(view,(148*j,138*n))
    sheet.resize((sheet.width*2,sheet.height*2),N).save(OUT/'onion.png')


if __name__=='__main__':
    examine()
    deliver()
