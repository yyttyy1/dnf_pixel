"""Assemble fixed-scale readback views, with no pose, camera or mesh authoring."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json, hashlib

here = Path(__file__).resolve().parent
root = next(p for p in here.parents if (p/'AGENTS.md').exists())
cal = json.loads((here/'calibration.json').read_text(encoding='utf-8'))
audit = json.loads((here/'readback.json').read_text(encoding='utf-8'))
ref = root/cal['source']
assert hashlib.sha256(ref.read_bytes()).hexdigest() == cal['sha256']
assert audit['status'] == 'PASS'
fonts = Path('C:/Windows/Fonts')
bg, card, ink, gray, accent = '#101924', '#1f3041', '#f1f3f7', '#b4c5d5', '#68dfc1'
im = Image.new('RGB', (1800, 1148), bg)
draw = ImageDraw.Draw(im)
def text(x,y,label,size=20,fill=ink,bold=False):
    font=ImageFont.truetype(str(fonts/('msyhbd.ttc' if bold else 'msyh.ttc')),size)
    draw.text((x,y),label,fill=fill,font=font,anchor='lt')
def plate(x,y,w,h):draw.rounded_rectangle((x,y,x+w-1,y+h-1),radius=12,fill=card)
def pic(name):
    p = Image.open(here/(name+'.png')).convert('RGBA')
    assert p.getbbox(), name
    return p
def put(p,x,y):im.paste(p,(x,y),p)
def line(x,y,w,fill='#476076'):draw.line((x,y,x+w-1,y),fill=fill,width=1)
def dot(x,y,col):draw.ellipse((x-5,y-5,x+5,y+5),fill=col)
def label(x,y,n,title):
    text(x,y,n,20,accent,True)
    text(x+40,y,title,21,ink,True)

text(36,31,'白发剑士   /   模型复核',37,ink,True)
text(460,46,'V03       BLENDER   5.3.1       •       静态结构与双握校准',19,accent,True)
text(1439,46,'原尺寸对照 ×4    /    固定正交镜头',18,gray)
raw = Image.open(ref).convert('RGBA')
assert raw.size == (128,128) and raw.getbbox()==(35,8,92,120)
source = raw.crop((30,4,97,125)).resize((268,484),Image.Resampling.NEAREST)
idle = pic('idle-game').crop((376,272,644,756))
overlay = source.copy()
half = idle.copy()
half.putalpha(half.getchannel('A').point(lambda v:round(v*.5)))
overlay.alpha_composite(half)
for i,(image,title,caption) in enumerate([(source,'原画  IdleV2','近鞋 116   远鞋 115   尖 120'),(idle,'待机母版','主手握剑  /  副手自由'),(overlay,'半透明叠合','原图 + 三维 50%')]):
    x=36+i*284
    plate(x,98,268,592)
    label(x+16,117,'0'+str(i+1),title)
    for row in [8,63,116,120]:line(x,160+4*(row-4),268)
    put(image,x,160)
    text(x+16,653,caption,16,gray)

plate(888,98,488,592)
label(905,117,'04','腰腹双握校准（非动作末帧）')
for row in [8,63,116,120]:line(888,160+4*(row-4),488)
put(pic('low-game').crop((390,272,878,756)),888,160)
text(906,653,'剑轴 0.00°     /     全长 80     /     两握点相距 8',17,gray)
plate(1392,98,372,592)
label(1409,117,'05','俯视与遮挡')
p=pic('low-top-clear').crop((423,280,903,496)).resize((360,162),Image.Resampling.LANCZOS)
put(p,1398,168)
text(1410,341,'俯视隐藏头部，核对双臂合握',17,gray)
line(1410,380,336)
p=pic('low-id').crop((394,482,874,742)).resize((360,195),Image.Resampling.LANCZOS)
put(p,1398,407)
for x,c,t in [(1417,'#fb7959','右肢'),(1518,'#519df0','左肢'),(1619,'#efd25d','实体剑')]:
    dot(x,652,c)
    text(x+15,643,t,17,gray)
text(36,721,'右侧关节特写',23,ink,True)
text(239,726,'同一校准姿势，局部镜头分别对准关节中心；腕部略俯视。',17,gray)
for i,(key,title) in enumerate([('shoulder','肩   /   锁骨与上臂'),('elbow','肘   /   屈伸与护腕'),('wrist','腕   /   掌根与护手'),('hip','胯   /   腰带与裤根'),('knee','膝   /   髌部与小腿'),('ankle','踝   /   靴口与鞋底')]):
    x=36+i*290
    plate(x,772,278,246)
    put(pic('detail-'+key).resize((276,207),Image.Resampling.LANCZOS),x+1,773)
    text(x+15,986,title,17,ink,True)
text(36,1052,f"绑定复核    /    {audit['glb']['joints']} 骨    ·    {audit['glb']['meshes']} 网格    ·    {audit['glb']['source_weighted_vertices']:,} 个 GLB 顶点逐点核权    ·    4 条双段 IK（仅 .blend）",20,accent,True)
text(36,1095,'本板只校准造型、握距与腰腹高度。动作从自身左侧双握、剑尖朝后开始，249 ms 命中，520 ms 斩过身体后向自身右侧 +100° 低位水平收刀。',18,gray)
im.save(here/'review.png')
