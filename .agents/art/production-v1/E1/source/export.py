"""Offline E1 review and export. Run with python -B. No file writes outside E1."""
import json, hashlib
from pathlib import Path
from guard import draw, Image, ImageDraw, COLORS
from poses import clips

ROOT=Path(__file__).resolve().parents[1]
FR=ROOT/'frames'; OUT=ROOT/'review'
for d in FR,OUT: d.mkdir(exist_ok=True)
AT,SKY,LINE,PAPER,BLUE,SUN='#202332','#34374a','#515366','#eee7ce','#65dfc0','#ffbd68'
def page(w,h,bg=AT): return Image.new('RGBA',(w,h),bg)
def label(im,x,y,text,color=PAPER,size=13): ImageDraw.Draw(im).text((x,y),text,color,font_size=size)
def flat(im): return im.convert('RGB')
def tint(img,c):
    a=page(128,128,c); a.putalpha(img.getchannel('A'));return a
def zoom(im,n):return im.resize((im.width*n,im.height*n),Image.Resampling.NEAREST)

# Two transparent, independently drawable steps. The origin is shared, y=116.
shadow=page(128,128,(0,0,0,0)); sd=ImageDraw.Draw(shadow)
for width,alpha in [([14,21,26,30,32,33],61),([11,18,22,24],96)]:
    for y,r in enumerate(width):
        sd.rectangle((64-r,116-len(width)+y,63+r,115+len(width)-y),(31,21,44,alpha))
shadow.save(ROOT/'shadow.png')
data={}; tiles={}; idx={}; hashes=set()
for key,seq in clips.items():
    local=0; data[key]=[];tiles[key]=[];idx[key]=[]
    for i,(ms,p) in enumerate(seq):
        img=draw(p); box=img.getbbox(); head,hip,far,near,left,right,eye=p
        assert set(img.getchannel('A').get_flattened_data())=={0,255}
        assert min(*box[:2],128-box[2],128-box[3])>0 and box[3]<=116,(key,i,box)
        fn=f'{key}_{i:02}.png'; img.save(FR/fn); tiles[key].append(img);idx[key].append(local)
        h=hashlib.sha256(img.tobytes()).hexdigest(); hashes.add(h)
        contacts=[side for side,v in [('far',far[0][1]==115),('near',near[0][1]==116)] if v]
        horn=[head[0]-31,head[1]-16-round(-31*head[2]/20)]
        data[key].append(dict(file='frames/'+fn,start_ms=local,hold_ms=ms,bbox=box,root=[64,116],
            root_offset=[0,0],hip=hip,far_sole=far[0],near_sole=near[0],contacts=contacts,
            brow_tip=horn,front_hand=right[2],eye=eye,rgba_sha256=h))
        local+=ms
totals={k:sum(v['hold_ms'] for v in seq) for k,seq in data.items()}
assert [totals[k] for k in ('warning','active','recover','hit','stagger')]==[900,500,1100,320,1100]
print(totals,sum(map(len,data.values())),len(hashes),'unique bodies')
manifest=dict(version=1,status='draft',enemy='watcher_guard',attack='watcher_charge',
    canvas=[128,128],ppu=32,facing=-1,root=[64,116],coords='x right, y down; max edges exclusive',
    shadow='shadow.png',motion='simulation only',loop=['idle','move'],
    charge=['warning','active','recover'],duration_ms=totals,unique_rgba=len(hashes),
    hit='FlashMs overlay pose suggestion only',death='art study; hidden on Dead in game',clips=data)
(ROOT/'frames.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
(ROOT/'palette.csv').write_text('code,hex_srgb\n'+''.join(f'{k},#{v}\n' for k,v in COLORS.items()),encoding='utf-8')

# One pixel per pixel, then colour-independent silhouettes on the same line of feet.
e2=ROOT.parent/'E2/frames/idle_00.png'
examples=[('IDLE',tiles['idle'][0]),('CHARGE',tiles['active'][2])]
if e2.is_file():examples.insert(0,('E2 / THROWER',Image.open(e2).convert('RGBA')))
fig=page(128*len(examples),300)
for i,(name,im) in enumerate(examples):
    x=i*128
    label(fig,x+13,10,name,SUN)
    for j,body in enumerate([im,tint(im,AT)]):
        y=25+j*137
        b=page(128,128,SKY if j==0 else '#b7bbbe')
        ImageDraw.Draw(b).line((0,116,127,116),fill=LINE)
        b.alpha_composite(body);fig.alpha_composite(b,(x,y))
flat(zoom(fig,2)).save(OUT/'lineup.png')
zoom(tiles['idle'][0],4).save(OUT/'idle-4x.png')

# Contact sheet and neighbouring drawn-pixel differences (no subpixel resampling).
for delta in False,True:
    board=page(100+1280,144*len(tiles))
    for row,(k,imgs) in enumerate(tiles.items()):
        y=144*row
        label(board,8,y+55,k.upper(),BLUE,14); label(board,8,y+74,str(totals[k])+' ms')
        for i,img in enumerate(imgs):
            x=100+128*i
            tile=page(128,128,SKY if (i+row)%2 else '#3d4052')
            ImageDraw.Draw(tile).line((0,116,127,116),LINE)
            if delta and (i or k in manifest['loop']):
                last=imgs[i-1]; mix=tint(last,'#f07b6a'); mix.alpha_composite(tint(img,BLUE))
                same=Image.blend(tint(last,'#9fa0ab'),tint(img,'#9fa0ab'),.5)
                same.putalpha(same.getchannel('A').point(lambda a:255 if a==255 else 0))
                mix.alpha_composite(same);tile.alpha_composite(mix)
            else:tile.alpha_composite(img)
            board.alpha_composite(tile,(x,y));label(board,x+11,y+128,f'{i:02}    {data[k][i]["hold_ms"]} ms',PAPER,12)
    flat(board).save(OUT/('onion.png' if delta else 'frames.png'))

lock=page(512,316)
for j,seq in enumerate([[
    ('APPROACH','move',4),('0  /  LOCK','warning',0),('780  /  HOLD','warning',5),('900  /  GO','active',0)],
    [('780  /  BREAK','stagger',0),('+70  /  RECOIL','stagger',1),('+390  /  DOWN','stagger',4),('+1040  /  RESET','stagger',8)]]):
    for i,(name,key,n) in enumerate(seq):
        panel=page(128,128,SKY);panel.alpha_composite(shadow);panel.alpha_composite(tiles[key][n])
        lock.alpha_composite(panel,(128*i,158*j+24));label(lock,128*i+7,158*j+6,name,(BLUE,SUN)[j],12)
flat(zoom(lock,2)).save(OUT/'lock-break.png')

def save_play(name,images,ms):
    for suffix,mult in (('',1),('-slow',4)):
        fn=OUT/(name+suffix+'.gif')
        images[0].save(fn,save_all=True,append_images=images[1:],loop=0,duration=[v*mult for v in ms],optimize=False,disposal=1)
        with Image.open(fn) as gif:
            times=[]
            for j in range(gif.n_frames):
                gif.seek(j);times.append(gif.info['duration'])
            assert sum(times)==sum(ms)*mult and min(times)>=20
    print(name,sum(ms),'ms at 1x,',sum(ms)*4,'ms at .25x')

# Compare normal and broken charges; no painted telegraph. Playback only: x offset
# 260 px at 520 px/s, interrupt at 780 ms. A/B holds its final stance for alignment.
def locate(k,t):
    n=max(i for i,start in enumerate(idx[k]) if start<=t)
    return tiles[k][n]
def normal(t):
    if t<900:return 'warning',t,0
    if t<1400:return 'active',t-900,round(.52*(t-900))
    return 'recover',t-1400,260
def cut(t):
    if t<780:return 'warning',t,0
    if t<1880:return 'stagger',t-780,0
    return 'idle',0,0
def still(t):
    img=page(440,326)
    for row,(key,sub,dx) in enumerate([normal(t),cut(t)]):
        y=row*160; c=(BLUE,SUN)[row]; x=350-dx
        label(img,12,y+5,('A    CHARGE','B    BREAK  @ 780 ms')[row],c)
        label(img,307,y+5,key.upper() if t<1880 or not row else 'HOLD',PAPER)
        platform=page(440,128,SKY)
        ImageDraw.Draw(platform).line((12,116,427,116),LINE)
        for mark in (90,350): ImageDraw.Draw(platform).line((mark,116,mark,121),c)
        platform.alpha_composite(shadow,(x-64,0));platform.alpha_composite(locate(key,sub),(x-64,0))
        img.alpha_composite(platform,(0,y+26))
    return flat(zoom(img,2))

times={2500,1880}
for k,base in [('warning',0),('active',900),('recover',1400),('stagger',780)]:
    times.update(base+t for t in idx[k])
times.update(range(920,1400,50));times=sorted(times)
save_play('charge',[still(t) for t in times[:-1]],[b-a for a,b in zip(times,times[1:])])

imgs=[];holds=[]
for k,seq in tiles.items():
    for n,img in enumerate(seq):
        card=page(160,158)
        label(card,8,6,f'{k.upper()}   /   {n:02}',SUN if k in ['death','hit'] else BLUE)
        label(card,109,6,str(totals[k]),PAPER)
        body=page(160,128,SKY);body.alpha_composite(shadow,(16,0));body.alpha_composite(img,(16,0))
        card.alpha_composite(body,(0,24));imgs.append(flat(zoom(card,3)));holds.append(data[k][n]['hold_ms'])
save_play('states',imgs,holds)
