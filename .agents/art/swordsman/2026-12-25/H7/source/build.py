"""Package H7's one frame and validate the saved PNGs, separately from drawing."""
from art import *
from PIL import ImageDraw, ImageFont, ImageChops, ImageColor
from math import dist
import json, hashlib, sys, platform, PIL

R=OUT/'review'; D=OUT/'render'; P=OUT/'pixel'; M=P/'masks'; A=OUT/'poses'
for path in (R,D,P,M,A):path.mkdir(exist_ok=True)
parts={'Head':head,'Expression':expr,'UpperBody':upper,'LowerBody':lower,'Weapon':weapon}
# Render the hand-ordered paint fragments a second time to a slot-owner map.
ids=['LowerBody','UpperBody','LowerBody','Head','Expression','Weapon','UpperBody']
paint=[lower,upper,belt,head,expr,weapon,palm]
owner=Image.new('L',result.size)
for key,src in zip(ids,paint):owner.paste(list(parts).index(key)+1,mask=src.getchannel('A'))
def tint(c,alpha):
    dst=canvas();dst.paste(ImageColor.getrgb(c)+(255,),mask=alpha);return dst

def count(i):return i.getchannel('A').histogram()[255]
def hole(i):
    a=i.getchannel('A');ImageDraw.floodfill(a,(0,0),127);return a.histogram()[0]
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def save(folder,name,out):
    f=folder/name;out.save(f);return Image.open(f).convert('RGBA')

def diff(a,b):return sum(p!=(0,0,0,0) for p in ImageChops.difference(a,b).get_flattened_data())

def verify(pic):
    assert pic.size==(256,192) and pic.mode=='RGBA'
    x,y,X,Y=pic.getbbox(); assert 0<x<X<256 and 0<y<Y<192
    assert all(c[3]==255 or c==(0,0,0,0) for c in pic.get_flattened_data())

publish_palette()
full={}; masked={}; masks={}; stats={}
for i,(k,v) in enumerate(parts.items(),1):
    src=full[k]=save(P,k+'.png',v)
    a=owner.point([255 if q==i else 0 for q in range(256)])
    mask=masks[k]=save(M,k+'.png',tint('#FFFFFF',a)); verify(src);verify(mask)
    assert not ImageChops.subtract(mask.getchannel('A'),src.getchannel('A')).getbbox()
    masked[k]=canvas();masked[k].paste(src,mask=mask.getchannel('A'))
    stats[k]={'full_px':count(src),'visible_px':count(mask),'hidden_px':count(src)-count(mask),'bbox_exclusive':src.getbbox()}
final=save(P,'315.png',result);verify(final)
delta=diff(final,compose(*reversed(list(masked.values())))); assert delta==0
assert sum(count(v) for v in masks.values())==count(final) and hole(final)==0
assert all(not hole(i) for i in [lower,upper,head,weapon])
print(stats)
# Projection is used for measurement only. PPU, sole edges and canvas are invariant.
scale=json.loads((OUT/'scale.json').read_text())
hero=OUT.parent; act=hero/'horizontal-draw-v2/action/v04'; model=hero/'horizontal-draw-v2/model/v03'
proj=json.loads((act/'rig-check.json').read_text())['samples']['315']['screen']
assert proj==scale['screen_3d']
landmarks={'Grip_Main':[148,135],'Grip_Off':[143,135],'Guard':[152,135],'Tip':[193,135],'Pommel':[139,135], 'ball.R':[125,180],'ball.L':[150,179]}
for k,pos in landmarks.items():
    assert dist(proj[k],pos)<=1
    x,y=pos
    if k.startswith('ball'):
        assert lower.getpixel((x,y-1))[3] and not lower.crop((x,y,x+1,192)).getbbox()
    elif k.startswith('Grip'):
        assert weapon.getpixel(pos)[3] and masked['UpperBody'].getpixel(pos)[3]
        assert (handR if k=='Grip_Main' else handL).getpixel(pos)[3]
    else:assert masked['Weapon'].getpixel(pos)[3]
assert all(weapon.getpixel((x,135))[3] for x in range(139,194))
assert all(masked['Weapon'].getpixel((x,135))[3] for x in [146,*range(152,194)])
assert near.getbbox()[3]==180 and far.getbbox()[3]==179
assert (head.getbbox()[2]-head.getbbox()[0],head.getbbox()[3]-head.getbbox()[1])==(57,55)
assert compose(Image.open(hero/'basic-v1/identity/face-base.png').convert('RGBA'),Image.open(hero/'basic-v1/identity/expression.png').convert('RGBA')).crop((0,0,57,55)).tobytes()==Image.open(hero/'basic-v1/identity/head.png').convert('RGBA').tobytes()

def write(f,d):f.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
write(A/'anchors.json',dict(pose_id='H7-315',source_frame=315,time_ms=315,phase='follow through, after 249ms hit; no playback duration assigned',canvas=[256,192],ppu=32,pivot=[128,192],root_offset=[0,0],convention='x right y down; sole positions are lower EXCLUSIVE edges, weapon addresses are pixel indices',measured=landmarks,art_anchors={'face_center':[140,108],'near_eye':[133,108],'far_eye':[147,108],'neck':[136,120],'waist':[131,143],'buckle':[135,144]},projection=proj,dist_to_projection_px={k:round(dist(v,proj[k]),4) for k,v in landmarks.items()}))
inputs=[IDLE,hero/'H1/palette.csv',hero/'H1/measurements.json',*(hero/'basic-v1/identity'/n for n in ('head.png','face-base.png','expression.png')),model/'calibration.json',act/'pose.py',act/'rig-check.json',act/'visibility.json',*(act/'frames'/k/'315.png' for k in ('main','clay','id'))]
write(OUT/'checks.json',dict(python=platform.python_version(),Pillow=PIL.__version__,files={str(f.relative_to(ROOT).as_posix()):sha(f) for f in inputs},parts=stats,whole_bbox_exclusive=final.getbbox(),combined_opaque_px=count(final),alpha_levels=[0,255],holes_px=hole(final),native_colors=len(final.getcolors(65536))-1,recomposite_delta_px=delta,weapon_continuous_y135=[139,193],saved_pngs={str(f.relative_to(OUT).as_posix()):sha(f) for f in sorted(P.rglob('*.png'))}))
# The following code makes review boards only. It does not feed pixels into art.py.
base='#111b2b'; card='#293a51'; pale='#ecf2ff'; muted='#a8bfd8'; sky='#88e8dc'; gold='#ffce86'
slot_colors=['#b6c8f0','#3761dc','#eda784','#399ddf','#fded9f']
titles=['头部','表情','上身','下身','武器']
def txt(im,x,y,s,size=17,c=pale,b=False):
    font=Path('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc')
    f=ImageFont.truetype(str(font),size) if font.exists() else ImageFont.load_default(size)
    ImageDraw.Draw(im).text((x,y),str(s),font=f,fill=c,anchor='lm')
def rect(im,x,y,w,h,c=card):ImageDraw.Draw(im).rectangle((x,y,x+w-1,y+h-1),fill=c)
def paste(im,x,y,src,sc=1,crop=(100,62,202,186)):
    z=src.crop(crop);z=z.resize((z.width*sc,z.height*sc),Image.Resampling.NEAREST)
    im.paste(z,(x,y),z)
def board(w,h,title,desc):
    z=Image.new('RGB',(w,h),base)
    txt(z,24,31,title,24,pale,True);txt(z,24,65,desc,16,muted)
    return z
refs={}
for k in ('main','clay','id'):
    z=Image.open(act/'frames'/k/'315.png').convert('RGBA')
    refs[k]=save(D,k+'.png',z.resize((256,192),Image.Resampling.NEAREST))
sil=save(D,'silhouette.png',tint('#121b2a',final.getchannel('A')))
flat=save(D,'visible-id.png',compose(*(tint(col,m.getchannel('A')) for col,m in zip(slot_colors,masks.values()))))
z=board(1288,674,'横斩  /  315 ms    ·    过身转腰','H7     单帧试清稿     /     同一正交机位，图示为逻辑像素 4×     /     原画布 256 × 192，32 PPU')
for i,(label,src) in enumerate([('01     白模',refs['clay']),('02     分色底稿',refs['main']),('03     像素清稿',final)]):
    x=20+i*420;rect(z,x,92,408,524);txt(z,x+14,116,label,18,sky if i==2 else pale,True);paste(z,x,120,src,4)
txt(z,22,645,'命中 249 ms 后继续挥出     /     右手靠护手、左手靠柄尾     /     刃线 y = 135     /     无刀光',17,muted)
z.save(R/'compare.png')
z=board(1096,852,'五件试合    /    315 ms','左：完整单件    ·    右：可见蒙版     /     蒙版仅适用于这套外形     /     下方计数：可见像素与完整像素')
# Common 2x crop for each layer, identical scale for mask. Center only in review.
boxes=[(104,62,169,126),(106,76,171,140),(108,99,173,163),(100,127,165,191),(133,101,198,165)]
for i,(key,box) in enumerate(zip(parts,boxes)):
    x=20+(i%3)*356;y=94+i//3*225
    rect(z,x,y,344,213);txt(z,x+15,y+24,f'{i+1:02}    {titles[i]}   /   {key}',17,pale,True)
    rect(z,x+13,y+47,156,128,'#1e2d43');rect(z,x+176,y+47,156,128,'#1e2d43')
    paste(z,x+26,y+47,full[key],2,box);paste(z,x+189,y+47,masks[key],2,box)
    txt(z,x+15,y+193,f"{stats[key]['visible_px']}  /  {stats[key]['full_px']} px",15,muted)
rect(z,732,319,344,213);txt(z,747,343,'06    试合   /   1×',17,sky,True)
paste(z,764,366,flat);paste(z,902,366,final);txt(z,747,512,'按蒙版复合差异   0 px',15,sky)
rect(z,20,548,1056,282);txt(z,37,574,'局部 8×    /    腰带压住衣摆，手指扣住同一把剑的握柄。',17,pale,True)
for i,(label,src) in enumerate([('上身',upper),('剑柄与护手',weapon),('试合',final)]):
    x=34+348*i;rect(z,x,625,330,184,'#1e2d43');paste(z,x+12,629,src,8,(127,122,165,144));txt(z,x+10,606,label,15,muted)
z.save(R/'assembly.png')
z=board(1064,322,'原尺寸    /    1×','待机按 (+64, +64) 对位，仅展示原画布。右侧依次是：剪影、浅底试合、深底试合。')
idleframe=canvas();idleframe.paste(idle,(64,64))
for i,(src,bg) in enumerate([(idleframe,card),(sil,'#acbcd4'),(final,'#e3e5ec'),(final,card)]):
    x=20+256*i;rect(z,x,96,256,192,bg);paste(z,x,96,src,1,(0,0,256,192))
z.save(R/'native.png')
z=board(1210,806,'修边样例    /    315 ms','仅显示局部：列内同一像素区域 8×。底稿按邻近取样，手绘仅根据轮廓、关节与母版标尺。')
for j,(k,src) in enumerate([('结构',refs['main']),('像素',final)]):
    for i,(title,box) in enumerate([('银扣、鬓发与眉眼',(116,86,164,125)),('两握点与护手',(123,113,171,152)),('裤脚和着地',(110,143,158,182))]):
        x=18+395*i;y=95+j*349
        txt(z,x,y+7,f'{k}    /    {title}',16,sky if j else muted,True)
        rect(z,x,y+25,384,312,card);paste(z,x,y+25,src,8,box)
z.save(R/'edges.png')
z=board(1000,680,'只读色板    /    IdleV2','原图取样坐标与 H1 采样号见 palette.csv。每一行由暗到亮，文字为可编辑字模中的色键。')
for i,((_,letters,_),label) in enumerate(zip(ramps,['白发','肤色','眉眼','内衫','背心','短裤','靴子','钢刃','缠柄'])):
    y=95+i*63;txt(z,24,y+21,label,17,pale,True)
    for j,c in enumerate(letters):
        x=109+108*j;rect(z,x,y,100,30,colors[c][:3]);txt(z,x,y+43,c+'   #'+bytes(colors[c][:3]).hex().upper(),13,muted)
z.save(R/'palette.png')
final.crop((105,64,198,184)).resize((744,960),Image.Resampling.NEAREST).save(R/'clean-8x.png')
print('readback OK',final.getbbox(),count(final),delta)
