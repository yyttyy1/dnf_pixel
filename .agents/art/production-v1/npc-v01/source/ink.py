"""Town-grid pixel inks. Point syntax e.g. 3214 is (32,14). No resampling."""
from PIL import Image, ImageDraw, ImageChops
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
TMP=ROOT.parents[2]/'tmp/npc-v01'
N=64
# contact / shade / half / local / upper plane / specular
palette={
'k':'211b31 30243d 443552 654862 926279 d28b87',
's':'713441 bb5950 e98968 ffb887 ffd4a2 ffe3bb',
't':'582637 933f40 c96648 e88a57 ffb679 ffd595',
'w':'432b44 795568 ae8583 e7bda0 ffe5bd fff9e0',
'i':'242039 3c3755 5e5c76 8c8da3 c9c6d1 fffbee',
'n':'352134 542e35 803f32 b36038 e98c43 ffc56b',
'd':'251c33 3b253a 603040 904237 c86a42 ed995a',
'g':'59283a 9c4631 d57729 f3aa32 ffdb68 fff5ae',
'r':'421936 862038 bb2b3c eb443d ff7750 ffb879',
'p':'42203c 81244d b5385d eb5b78 ff98a0 ffd3bc',
'u':'241f42 3e315d 635286 9576ae c9a1cf f5cee3',
'v':'271944 452260 66318f 8e4ac0 c27de5 f4b7ff',
'b':'171e40 252f59 384d7e 4a72a1 79abc8 bbe2e9',
'a':'202038 34354e 53607e 8194aa b8d2d8 f1ffff',
'l':'1b2033 292946 393d5b 545876 737d93 abb6bf',
'e':'192b3a 18454a 17615a 258979 53c096 b0e799',
'j':'19324a 17526a 1d8990 31c9bc 83f3d3 deffdb',
'h':'293039 3e563a 62813c 9ab944 d5df67 fff7ac',
'f':'3e2345 773555 bb5360 f27864 ffa36c ffd887',
'm':'292445 57364f 945665 d1877a f4b797 ffd8a3',
'c':'28505f 3595a8 75d8e8 a4f6ec d3fff3 ffffff'}
colors={k+str(i):'#'+v for k,ramp in palette.items() for i,v in enumerate(ramp.split())}
colors.update({'X':'#20192f','Y':'#fffdf2','Z':'#fffb62'})

def xy(n): return divmod(n,100) if isinstance(n,int) else n
def pts(seq):return [xy(a) for a in seq]
def start():
    global layers
    layers=[]; layer('back')
def layer(title):
    global im,pen
    im=Image.new('RGBA',(N,N)); pen=ImageDraw.Draw(im); layers.append((title,im))
def P(col,*path):pen.polygon(pts(path),fill=colors[col])
def L(col,*path,w=1):pen.line(pts(path),fill=colors[col],width=w)
def R(col,a,b):pen.rectangle([xy(a),xy(b)],fill=colors[col])
def D(col,*path):pen.point(pts(path),fill=colors[col])
def E(col,a,b):pen.ellipse([xy(a),xy(b)],fill=colors[col])
def shape(mat,*path,kind='p',w=1,edge=None,lv=3,depth=1):
    # 4-connected outer keyline, warm facing plane and cool lower turns
    z=Image.new('L',(N,N));dr=ImageDraw.Draw(z);pp=pts(path)
    if kind=='p':dr.polygon(pp,255)
    if kind=='e':dr.ellipse(pp,255)
    if kind=='r':dr.rectangle(pp,255)
    if kind=='l':dr.line(pp,255,width=w)
    def at(x,y):return ImageChops.offset(z,x,y)
    def add(c,mask):im.paste(colors[c],(0,0,N,N),mask)
    a,b,c,d=at(0,1),at(1,0),at(0,-1),at(-1,0)
    if edge!=False:add(edge or mat+'0',ImageChops.lighter(ImageChops.lighter(a,b),ImageChops.lighter(c,d)))
    def ink(level,mask): add(mat+str(max(0,min(5,level))),mask)
    ink(lv,z)
    if depth:ink(lv-1,ImageChops.subtract(z,at(-depth,-depth)))
    ink(lv+1,ImageChops.subtract(z,ImageChops.darker(a,b)))
    ink(lv-2,ImageChops.subtract(z,c));ink(lv-1,ImageChops.subtract(z,d))
S=shape
def oval(mat,a,b,**o):S(mat,a,b,kind='e',**o)
def stick(mat,*p,w=3,**o):S(mat,*p,kind='l',w=w,**o)
def gem(x,y,mat='j',r=2):
    S(mat,(x,y-r),(x+r,y),(x,y+r),(x-r,y),depth=0);L(mat+'5',(x-1,y),(x,y-1));D(mat+'4',(x,y+1))
def done(id,flip=False):
    out=Image.new('RGBA',(N,N));doc=ET.Element('image',w='64',h='64',version='0.0.3',name=id);stack=ET.SubElement(doc,'stack')
    folder=ROOT/'source'/'layers';folder.mkdir(exist_ok=True)
    with ZipFile(folder/(id+'.ora'),'w') as of:
        of.writestr('mimetype','image/openraster')
        def write(name,img):
            data=BytesIO();img.save(data,format='PNG');of.writestr(name,data.getvalue(),compress_type=ZIP_DEFLATED)
        for i,(key,img) in enumerate(layers):
            if not img.getbbox():continue
            if flip:img=img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            file=f'data/{i}.png';write(file,img);out.alpha_composite(img)
            stack.insert(0,ET.Element('layer',name=key,src=file,opacity='1.0',visibility='visible',x='0',y='0'))
        of.writestr('stack.xml',ET.tostring(doc,encoding='utf-8'));write('mergedimage.png',out);write('Thumbnails/thumbnail.png',out)
    out.save(ROOT/'sprites'/(id+'.png'))
    return out
from ink import *

def face(x=32,y=27,t='s',iris='n',mood='soft',ear=True,brow='d1',smile=True):
    # local origin is the near eye's right edge. Far cheek turns back one plane.
    def p(u,v):return (x+u,y+v)
    def path(*pairs):return [p(*a) for a in pairs]
    S(t,*path((-10,-7),(-6,-11),(5,-11),(10,-6),(10,0),(11,1),(10,4),(7,6),(5,7),(-3,7),(-8,5),(-10,2)),lv=3)
    P(t+'4',*path((-6,-4),(7,-7),(9,-3),(9,1),(10,2),(9,4),(6,6),(-2,6),(-6,4)))
    L(t+'2',p(-8,3),p(-4,6),p(-1,6));R(t+'2',p(-6,3),p(-4,3));L(t+'2',p(9,3),p(10,3))
    if ear:
        oval(t,p(-11,-1),p(-7,3));L(t+'1',p(-10,1),p(-9,0),p(-8,1));D(t+'4',p(-9,2))
    for u in (0,8):
        a,b=(u-3,u) if not u else (u-2,u)
        if mood in ['happy','kind']:
            L('k0',p(a-1,1),p(a,0),p(b-1,0),p(b,1));L(t+'2',p(a,2),p(b-1,2));L(brow,p(a-1,-3),p(a,-4),p(b,-4))
            if mood=='kind':L(t+'1',p(a-1,2),p(a,2))
            continue
        if mood in ['grit','cool']:L(brow,p(a-1,-4 if u==0 else -3),p(b+1,-3 if u==0 else -4),w=1)
        else:L(brow,p(a,-4),p(b-1,-4))
        R('w5',p(a-1,-1),p(b,1));R('X',p(a,-1),p(b,1));R(iris+'1',p(a,0),p(b,2));R(iris+'3',p(a,2),p(b-1,2));D(iris+'4',p(b-1,2))
        L('k0',p(a-1,-2),p(b,-2));D('Y',p(a,-1))
        if mood in ['lash','cool']:D('X',p(a-2 if u==0 else b+1,-2),p(a-1 if u==0 else b,-1))
        if mood=='grit':L('k0',p(a-1,-3 if not u else -2),p(b,-2 if not u else -3))
    if smile:L('d1',p(2,4),p(4,4),p(5,3));L(t+'5',p(3,5),p(4,5))
    else:L(t+'0',p(3,4),p(4,4))

def shoes(a=26,b=37,mat='d',trim='n',legs='l',wide=0,high=False):
    layer('feet')
    for x,y,far in [(b,55,1),(a,56,0)]:
        def p(u,v):return (x+u,y+v)
        q=2 if far else 3
        S(legs,p(-3, -14),p(3,-13),p(2,-5),p(1,-3),p(-2,-4),lv=q)
        l=-3-wide;r=4+wide;t=-7 if high else -5
        S(mat,p(l,t),p(2,t),p(2,-3),p(r,-2),p(r,-1),p(r-1,0),p(l,0),lv=q)
        L(mat+'1',p(l,0),p(r-1,0));L(mat+'4',p(1,-2),p(r-1,-2));L(trim+'1',p(l,t+1),p(2,t+1));L(trim+'3',p(l,t),p(2,t));L(trim+'4',p(l+1,t),p(l+2,t))
        if high:R('g3',p(-2,t+1),p(-1,t+2))

def fist(x,y,t='s',lv=3):
    oval(t,(x-2,y-2),(x+2,y+2),lv=lv);L(t+'1',(x+1,y-1),(x,y));L(t+'4',(x-1,y-1),(x,y-1));D(t+'2',(x-1,y+1))

def buckle(x,y):
    R('g0',(x-2,y-1),(x+2,y+2));R('g3',(x-1,y),(x+1,y+1));L('g5',(x-1,y),(x,y));D('d1',(x,y+1))

def peek(ids):
    pane=Image.new('RGB',(len(ids)*64,64),'#ddd6c5')
    for i,id in enumerate(ids):
        img=Image.open(ROOT/'sprites'/(id+'.png'));pane.paste(img,(64*i,0),img)
    pane.resize((pane.width*7,448),0).save(TMP/'check.png')
