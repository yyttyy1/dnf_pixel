"""Offline crop of the actual sampled poses, court layers and hints. No Unity/Player."""
import csv
import json
import sys
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

run = Path(sys.argv[1]).resolve(strict=True)
here = Path(__file__).resolve().parent
assert run.is_relative_to(here.parents[4]/'tmp/p4-j13')
root = run/'Assets/Resources'
poses = json.loads((root/'P4/hero/poses.json').read_text(encoding='utf-8-sig'))['frames']
font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
bold = ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',18)

@lru_cache(None)
def art(path):
    return Image.open(root/(path+'.png')).convert('RGBA')

def frame(name):
    with (run/(name+'.tsv')).open(encoding='utf8') as data:
        info,*items = list(csv.reader(data,delimiter='\t'))
    route,label,tick,hint,x,y,face,clip,ms = info
    background='field' if label in ('shatter','pass','cut') else 'boss'
    scene=art('P4/court/'+background).copy()
    layers=[]
    def point(x,y): return round(float(x)),round(float(y))
    def place(z,pic,pos,pivot,flip):
        if flip:
            pic=ImageOps.mirror(pic)
            pivot=(pic.width-pivot[0],pivot[1])
        layers.append((z,pic,(pos[0]-pivot[0],pos[1]-pivot[1])))
    hero=max((p for p in poses if p['clip']==clip and p['ms']<=float(ms)+.0001),key=lambda p:p['ms'])
    px,py=hero['x'],2048-hero['y']-hero['h']
    pic=art('P4/hero/base').crop((px,py,px+hero['w'],py+hero['h']))
    place(round(float(y))*3+2,pic,point(x,y),(hero['px'],hero['h']-hero['py']),face=='-1')
    for item in items:
        if item[0]=='enemy':
            _,path,col,row,x,y,facing=item
            atlas=art(path)
            w,h=atlas.width//8,atlas.height//6
            a,b=int(col)*w,int(row)*h
            place(round(float(y))*3+1,atlas.crop((a,b,a+w,b+h)),point(x,y),(w//2,h-12),facing=='1')
        else:
            _,texture,file,w,h,x,y,pivx,pivy,flip,z,rx,ry=item
            if texture=='court-verdict':
                a,b=int(rx),576-int(ry)-144
                pic=art('P4/beast4/court-verdict').crop((a,b,a+192,b+144))
            else:
                pic=Image.frombytes('RGBA',(int(w),int(h)),(run/file).read_bytes()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            place(int(z),pic,point(x,y),(round(pic.width*float(pivx)),round(pic.height*(1-float(pivy)))),flip=='True')
    for _,pic,offset in sorted(layers,key=lambda q:q[0]):
        scene.alpha_composite(pic,offset)
    left=344 if background=='field' else 258
    crop=scene.crop((left,240,left+552,606))
    panel=Image.new('RGB',(552,435),'#201c32')
    panel.paste(crop,(0,66))
    draw=ImageDraw.Draw(panel)
    draw.text((16,7),f'{route}    {label}    ·    tick {tick}',font=bold,fill='#fbd284')
    draw.text((16,36),hint,font=font,fill='#eafff7')
    return panel

pages=['A-pass','B-pass','B-shatter','A-gate','A-ready','A-StepOff','A-Struck','A-Escaped','A-Reversed']
sheet=Image.new('RGB',(1688,1366),'#110f21')
ImageDraw.Draw(sheet).text((11,7),'月痕深庭  /  J13    ·    战斗判定同刻离线合成    ·    角色、深庭标记与提示节选，非实机截图',font=bold,fill='#9affdc')
for i,page in enumerate(pages):
    sheet.paste(frame('C4-'+page), (8+i%3*560,37+i//3*443))
sheet.save(run/'court.png')
