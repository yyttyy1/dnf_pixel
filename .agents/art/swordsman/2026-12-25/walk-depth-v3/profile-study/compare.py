"""Run with Python -B. One existing H4 0 ms strike pose, no new timing or clip."""
from profile import *

NN=Image.Resampling.NEAREST
navy='#101929';panel='#263750';ink='#eef1ff';soft='#aabed7';mint='#74ead2';gold='#faca88'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def txt(im,x,y,text,size=17,col=ink,bold=False):
    font='C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc'
    ImageDraw.Draw(im).text((x,y),text,fill=col,font=ImageFont.truetype(font,size),anchor='lm')
def rc(im,x,y,w,h,col=panel):ImageDraw.Draw(im).rectangle((x,y,x+w-1,y+h-1),fill=col)
def paste(im,src,x,y,n,crop):
    roi=src.crop(crop)
    roi=roi.resize((roi.width*n,roi.height*n),NN)
    im.paste(roi,(x,y),roi)
def write(data):
    (OUT/'measurements.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

head=load_head();pic=over(body,head)
old=Image.open(WALK/'frames/swordsman_walk_0.png').convert('RGBA')
idle=empty();original=Image.open(IDLE).convert('RGBA');idle.alpha_composite(original,(64,64))
assert idle.crop((64,64,192,192)).tobytes()==original.tobytes()
assert head.getbbox()==(103,74,160,129),head.getbbox()
assert set(pic.getchannel('A').get_flattened_data())=={0,255}
assert far.getbbox()[3]==179 and near.getbbox()[3]==180
points={'heel.R':(157,180),'ball.L':(104,179),'Grip_Main':(150,147),'Grip_Off':(143,145),
        'Guard':(154,149),'Tip':(210,164),'knee.R':(147,160),'knee.L':(114,164),
        'elbow.R':(134,146),'elbow.L':(147,142),'shoulder.R':(128,132),'shoulder.L':(135,130),
        'Pelvis':(128,153),'Chest':(132,131),'toe.R':(164,171),'toe.L':(105,176)}
sample=next(v for v in json.loads((WALK/'samples.json').read_text())['samples'] if v['clip']=='walk' and v['t_ms']==0)
expected=sample['evaluated_px']
errors={k:math.dist(xy,expected[k]) for k,xy in points.items()}
assert max(errors.values())<.8,errors
for k,(x,y) in points.items():
    if k in ('heel.R','ball.L'):
        assert pic.getpixel((x,y-1))[3] and not pic.getpixel((x,y))[3]
    else:assert pic.getpixel((x,y))[3],k
for k in ('Grip_Main','Grip_Off'):
    assert palm.getpixel(points[k])[3] and weapon.getpixel(points[k])[3]
assert all(weapon.crop((x,140,x+1,170)).getbbox() for x in range(137,211))
def solid(src,color):
    dst=empty();dst.paste(color,(0,0,256,192),src.getchannel('A'));return dst
regions=over(*(solid(layer,color) for layer,color in [(far,'#b17158'),(near,'#529cf6'),(back,gold),
    (coat,'#7c8ab4'),(arm,mint),(weapon,'#f4f7fb'),(palm,'#8adaff'),(head,'#c1c1d6')]))
silhouette=solid(pic,'#e7f2ff')
assert silhouette.getchannel('A').tobytes()==regions.getchannel('A').tobytes()
body.save(OUT/'body.png');pic.save(OUT/'profile.png');regions.save(OUT/'regions.png')
pic.crop((90,70,214,184)).resize((868,798),NN).save(OUT/'inspect.png')
face={'neck':(131,127),'ear':(128,113),'eye':(147,116),'nose':(155,118),'chin':(143,128),'clip':(130,104)}
for k,pos in face.items():assert (coat if k=='neck' else head).getpixel(pos)[3],k
record={'frame':'swordsman_walk_0','t_ms':0,'pivot':[128,192],'ppu':32,'root_delta':[0,0],
        'source_crop':[108,67,165,122],'head_bbox':head.getbbox(),'whole_bbox':pic.getbbox(),
        'front_right':True,'head_anchors':face,'pose_anchors':points,
        'distance_to_projection':{k:round(v,5) for k,v in errors.items()},'max_anchor_error':max(errors.values()),
        'idle_alpha_and_rgb_identical':True,'near_sole_bottom':180,'far_sole_bottom':179,
        'source_hashes':{str(f.relative_to(ROOT).as_posix()):sha(f) for f in (WALK/'samples.json',WALK/'frames/swordsman_walk_0.png',
            IDLE,H7/'palette.csv',OUT/'head-A/Head.png',OUT/'head-A/Expression.png')}}
write(record)
print('anchors',len(points),max(errors.values()),'head',head.getbbox(),'full',pic.getbbox())

sheet=Image.new('RGB',(1260,650),navy)
txt(sheet,24,34,'白发剑士    /    移动时转为近正侧面',25,ink,True)
txt(sheet,1236-356,34,'H4     ·     单姿试摆     /     原比例 3×',17,soft)
for i,(title,note,src) in enumerate([('待机','原图',idle),('右脚跟落地','近正侧面',pic),('停稳','回原待机',idle)]):
    x=18+i*412;rc(sheet,x,74,400,438)
    txt(sheet,x+17,102,title,19,mint if i==1 else ink,True);txt(sheet,x+285,102,note,16,soft)
    crop=(86 if i==1 else 62,60,218 if i==1 else 194,188)
    rc(sheet,x+17,486,366,1,'#536988')
    paste(sheet,src,x+2,126,3,crop)
txt(sheet,22,553,'头框 57 × 55    /    上身转侧，近眼保留，后侧肘膝用暗色分开。',17,ink)
txt(sheet,22,594,'两端均取待机原图。只比视向，不新增动作帧。',16,soft)
for i,src in enumerate((idle,pic,idle)):
    paste(sheet,src,763+i*164,520,1,(82,60,220,190))
txt(sheet,717,582,'1×',17,mint,True)
sheet.save(OUT/'strip.png')

sheet=Image.new('RGB',(1260,732),navy)
txt(sheet,24,30,'同一落脚姿势    /    原分色与近正侧面对照',24,ink,True)
txt(sheet,24,66,'H4    第 0 格    ·    沿用原机位、足点和剑的方向    /    3× 最近邻放大',16,soft)
for i,(title,src) in enumerate([('01   原分色底稿',old),('02   侧身试摆',pic),('03   前后肢体',regions)]):
    x=18+i*412;rc(sheet,x,92,400,437)
    txt(sheet,x+17,119,title,19,mint if i==1 else ink,True)
    paste(sheet,src,x+2,141,3,(86,60,218,188))
    for px,py in (points['heel.R'],points['ball.L']):rc(sheet,x+2+(px-86)*3-8,141+(py-60)*3+2,19,2,mint)
    if i==2:
        for k in ('elbow.L','elbow.R','knee.L','knee.R'):
            a,b=points[k];cx=x+2+(a-86)*3;cy=141+(b-60)*3
            ImageDraw.Draw(sheet).ellipse((cx-5,cy-5,cx+5,cy+5),outline=navy,width=2)
txt(sheet,23,561,'原尺寸 1×',17,mint,True)
paste(sheet,old,19,586,1,(86,62,218,188));paste(sheet,pic,177,586,1,(86,62,218,188));paste(sheet,silhouette,335,586,1,(86,62,218,188))
txt(sheet,499,561,'定位标尺    /    256 × 192，左上为原点',17,mint,True)
for i,label in enumerate(['头框 (103, 74)  ·  57 × 55     近眼 (147, 116)     下巴 (143, 128)',
      '右脚跟 (157, 180)     左前掌 (104, 179)     绿色短线为鞋底边界',
      '近手 (150, 147)     远手 (143, 145)     剑尖 (210, 164)',
      '近臂青 / 近腿蓝，远臂金 / 远腿赭；空心圈为双肘与双膝投影。']):
    txt(sheet,499,598+i*34,label,16,ink if i<3 else soft)
sheet.save(OUT/'comparison.png')
