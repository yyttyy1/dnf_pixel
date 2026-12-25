"""Re-read real pixels, then render the controller's route at the source cadence."""
import hashlib, json, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
import build as b

def node(*args):
    return json.loads(subprocess.check_output(['node',*args],cwd=b.OUT))

def same_pixels(a,b):
    assert ImageChops.difference(a,b).getbbox(alpha_only=False) is None

stats=node('check.js')
frames=node('-e',"require('./motion.js'); console.log(JSON.stringify(SwordMotion.frames))")
hashes=b.read(b.OUT/'sha256.json');images={};ink=0
for id,row in frames.items():
    path=b.OUT/'frames'/(id+'.png')
    assert hashlib.sha256(path.read_bytes()).hexdigest()==hashes[id]
    image=images[id]=b.P.png(path)
    assert image.size==(256,192)
    x,y,r,d=image.getbbox();assert x>0 and y>0 and r<256 and d<192
    for key,(col,sole) in row['contacts'].items():
        assert image.getpixel((col,sole-1))[3]==255
        ink+=1
    if id.startswith('i'):
        same_pixels(image,b.moved(b.P.png(b.IDLE/f'hero_idle_{int(id[1:])}.png'),64,64))
    elif id.startswith('w'):
        same_pixels(image,b.P.png(b.V6/'walk'/b.WALK[int(id[1:])]['path']))
    elif id.startswith('r'):
        same_pixels(image,b.P.png(b.V6/'run'/b.RUN[int(id[1:])]['frame']))
for id,p,a in b.bridges():
    same_pixels(images[id],b.compose(p))
    assert a['Grip_Off'] is None
    assert all(p[z].getpixel(a['Grip_Main'])[3] for z in ['sword','fist'])
stats.update(inkedContacts=ink,sourceImages=44,bridgeImages=252)

route=node('-e',"""
require('./motion.js');const m=SwordMotion.create(),list=[];
for(const [dur,dir,run] of [[300,0],[950,1],[790,1,1],[470,0],[450,-1],[680,-1,1],[690,1],[390,0]]) {
  for(let t=0;t<dur;t+=10){
    const f=m.step(10,dir,run),p=list.at(-1);
    if(p?.id===f.id&&p.face===f.face&&p.x===f.x)p.hold+=10;
    else list.push({...f,hold:10});
  }
}
console.log(JSON.stringify(list))
""")

def stage(f,width=400,cam=0):
    bg=Image.new('RGB',(width,170),'#293951');draw=ImageDraw.Draw(bg)
    draw.rectangle((0,134,width,170),'#1d2d46')
    center=width//2+f['x']-cam
    for d in range((width//2-cam)%24,width,24):
        draw.rectangle((d,154,d,162 if (d-width//2+cam)%120 else 168),'#627792')
    draw.ellipse((center-32,145,center+32,151),'#142139')
    img=images[f['id']]
    if f['face']<0:img=img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    bg.paste(img,(center-128,-30),img)
    for key,(p,y) in f['contacts'].items():
        u=width//2+p-cam
        draw.rectangle((u-1,y-29,u+1,y-27),'#ffcc76' if key.endswith('R') else '#84dbd2')
    return bg

cam=0;clip=[]
for f in route:
    cam=max(f['x']-85,min(f['x']+85,cam))
    clip.append(stage(f,400,cam).resize((800,340),0))
clip[0].save(b.OUT/'link.gif',save_all=True,append_images=clip[1:],duration=[f['hold'] for f in route],loop=0,optimize=False)
with Image.open(b.OUT/'link.gif') as gif:
    ms=0
    for i in range(gif.n_frames):
        gif.seek(i);ms+=gif.info['duration']
    stats.update(gifMs=ms)
    assert ms==sum(f['hold'] for f in route)

sheet=Image.new('RGB',(5*174,3*194),'#172335');draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',12)
sequence=[('idle','斜站'),('start','移重'),('walk','单握慢走'),('accel','带剑'),('run','落跟'),
          ('run','腾空'),('brake','制动'),('walk','收步'),('stop','回正'),('idle','站定'),
          ('turn','转左'),('walk','左行'),('run','左跑'),('turn','转右'),('idle','站定')]
i=0
for ix,(state,title) in enumerate(sequence):
    while route[i]['state']!=state or (ix==5 and route[i]['contacts']):i+=1
    if ix in (1,3,6,8):i+=2
    f=route[i];i+=1
    x=(ix%5)*174;y=(ix//5)*194
    sheet.paste(stage(f,172,f['x']),(x,y))
    draw.text((x+6,y+172),title,font=font,fill='#ffd790')
    draw.text((x+82,y+172),f"{f['x']:+} px",font=font,fill='#ddeaff')
sheet.resize((sheet.width*2,sheet.height*2),0).save(b.OUT/'keys.png')
(b.OUT/'checks.json').write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8')
print(stats)
