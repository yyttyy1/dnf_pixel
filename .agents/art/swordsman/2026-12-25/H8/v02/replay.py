"""H8 delta. Redirect only the X prefix and the review output directory."""
import hashlib,json,sys
from pathlib import Path
from PIL import Image,ImageChops,ImageDraw,ImageSequence
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;A=OUT.parent;X=A.parent/'horizontal-draw-v2'/'action'
sys.path.insert(0,str(A))
import preview as v
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
audit=json.loads((OUT/'join.json').read_text('utf8'))
assert audit['sources']['A']==digest(A/'chase.blend')
assert audit['sources']['X05']==digest(X/'v05/horizontal-draw.blend')
assert audit['stats']['clash_samples']['X05']==0
def pic(version,t):
    path=X/version/'frames/main'/f'{t:03}.png' if version!='A' else A/'frames/main'/f'{t:05.1f}.png'
    return Image.open(path).convert('RGBA')
v.OUT=OUT
v.c.SOURCE=X/'v05'
v.src=lambda t,mode='main',prefix=False:pic('v05',t) if prefix else Image.open(A/'frames'/mode/f'{t:05.1f}.png').convert('RGBA')
save=v.apng
def combo(path,frames,holds):
    if path.name.startswith('combo'):save(path,frames,holds)
v.apng=combo
v.playback()
assert (OUT/'playback.csv').read_bytes()==(A/'playback.csv').read_bytes()
data={}
for stem in ('combo','combo-slow'):
    with Image.open(A/f'{stem}.apng') as old,Image.open(OUT/f'{stem}.apng') as new:
        assert old.n_frames==new.n_frames==31
        changed=[]
        for i in range(new.n_frames):
            old.seek(i);new.seek(i)
            assert old.info['duration']==new.info['duration']
            if ImageChops.difference(old.convert('RGB'),new.convert('RGB')).getbbox():changed.append(i)
        assert changed==list(range(len(v.c.X_TIMES))),changed
        data[stem]=dict(changed_frames=changed,unchanged_A_poses=new.n_frames-len(changed))

def panel(ver,t):
    im=pic(ver,t);part=im.crop((109*3,105*3,181*3,158*3))
    return part.resize((288,212),v.L)
def strip():
    im=Image.new('RGB',(1540,640),v.BG);d=ImageDraw.Draw(im)
    v.label(d,22,17,'X  →  A    /    前导接缝 · 固定镜头局部',24,v.TEXT,True)
    v.label(d,1516,23,'上排  v04    /    下排  v05    /    追斩首帧共用',17,v.FADE,anchor='rt')
    for i,t in enumerate((235,249,270,300,0)):
        x=14+304*i
        v.label(d,x+8,69,f'X   {t} ms' if t else 'A   0 ms',19,v.GOLD if t==249 else v.MINT,True)
        for j,ver in enumerate(('v04','v05')):
            y=99+j*234
            d.rounded_rectangle((x,y,x+296,y+221),8,v.ACTIVE if j else v.PANEL)
            v.paste(im,panel(ver if t else 'A',t),x+4,y+4)
    v.label(d,22,582,'X 235–300 ms   ·   右上臂与下颌相交的采样：  58 / 66   →   0 / 66',17,v.TEXT,True)
    v.label(d,1514,582,'X 300 → A 0   ·   握点及脚部投影差均小于 0.00003 px',16,v.MINT,anchor='rt')
    im.save(OUT/'diff.png')
strip()
def shot(t,x):
    im=Image.new('RGB',(640,324),v.BG);d=ImageDraw.Draw(im)
    for i,ver in enumerate(['v04','v05']):
        u=12+i*314
        d.rounded_rectangle((u,12,u+302,311),9,v.ACTIVE if i else v.PANEL)
        v.label(d,u+13,27,ver+'   /   '+('普攻' if x else '追斩'),18,v.TEXT,True)
        v.label(d,u+286,29,f'{t:g} ms',16,v.GOLD,anchor='rt')
        v.paste(im,panel(ver if x else 'A',t),u+7,57)
        label='接缝复核' if not x or t==300 else '右上臂碰下颌' if not i else '右上臂已离开下颌'
        v.label(d,u+13,279,label,15,v.MINT if i else v.FADE)
    return im
seq=[(t,True) for t in v.c.X_TIMES+[300]]+[(t,False) for t in (0,16,32)]
shots=[shot(*p) for p in seq]
# Inspection loop only; X300 and A0 are the same action time, deliberately shown separately.
shots[0].save(OUT/'diff.gif',save_all=True,append_images=shots[1:],duration=[160,400,160,160,160,450,450,160,350],loop=0,disposal=1)
data['prefix_sha256']={str(t):digest(X/'v05/frames/main'/f'{t:03}.png') for t in v.c.X_TIMES+[300]}
(OUT/'diff.json').write_text(json.dumps(data,indent=2),encoding='utf8')
print(data['combo'],data['combo-slow'])
