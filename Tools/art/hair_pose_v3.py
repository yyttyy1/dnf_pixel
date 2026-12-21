from pathlib import Path
from PIL import Image, ImageDraw
root=Path(__file__).resolve().parents[2]
out=root/'.agents/art/swordsman/2026-12-22/hair-adjust-v3'
out.mkdir(exist_ok=True,parents=True)
src=Image.open(root/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png').convert('RGBA')
body=src.copy(); d=ImageDraw.Draw(body)
for y in range(64,90):
    cut=77 if y==64 else 76 if y<70 else 77 if y<82 else 78 if y<86 else 79 if y==86 else 80
    d.line((cut,y,92,y),fill=(0,0,0,0))
    if y>=81:
        edge=77+(y-81)//3
        for x in range(77,edge+1): body.putpixel((x,y),src.getpixel((x-2,y)))
        body.putpixel((edge+1,y),(21,32,64,255))
        body.putpixel((edge+2,y),(26,35,56,255))
arm=Image.new('RGBA',src.size); a=ImageDraw.Draw(arm)
# Scanline silhouettes behind the jacket and face. Darkest pixels are the far contour.
colors=['251c29','552e29','9e4831','d2744f','f69b70','ffc79c','ffdab1','373042','686578','9995a3','bbb7bd','e0dfe1']
pal=[tuple(bytes.fromhex(c))+(255,) for c in colors]
def row(y,x,s):
    for i,k in enumerate(s): arm.putpixel((x+i,y),pal[int(k,16)])
# Shorter, stepped pixel-art bend: shoulder mass blends into a gradual forearm sweep.
rows=[(86,'00000'),(85,'0155410'),(84,'014655210'),(84,'0256554310'),(84,'0155455530'),(84,'0155355530'),(84,'0155555430'),(84,'0124555430'),(85,'0123443210'),(85,'0789898870'),(85,'08abbba970'),(85,'079aaba970'),(85,'07899aa870'),(84,'078abbba870'),(84,'079aaa9870'),(84,'0788888770'),(83,'0124554320'),(83,'0135554320'),(82,'01355554310'),(81,'01245554310'),(80,'01245554310'),(79,'01245554310'),(78,'01245554310'),(77,'01245554310'),(76,'01245554310'),(75,'01245554310'),(74,'01245554310'),(73,'01245554310'),(72,'01245554310'),(72,'0124554310'),(72,'012454310'),(72,'01234310'),(72,'0123210'),(72,'01110')]
# Sweep the forearm out slightly so it doesn't trace the jawline.
for i,(x,s) in enumerate(rows):
    if i<9:
        x += [-1,-1,0,0,1,1,1,1,1][i]
    elif i<16: x+=1
    else:
        x += [2,2,3,3,3,3,3,3,2,2,1,1,0,0,0,0,0,0][i-16]
        if i in range(17,30): s=s.replace('5543','55543')
    row(36+i,x,s)
for y in range(81,90):
    end=77+(y-81)//3
    body.putpixel((end+1,y),(27,52,108,255));body.putpixel((end+2,y),(22,38,60,255))
    if y>85: body.putpixel((81,y),(40,68,79,255))
pose=Image.alpha_composite(arm,body)
assert pose.crop((0,0,72,128)).tobytes()==src.crop((0,0,72,128)).tobytes()
assert pose.crop((0,90,128,128)).tobytes()==src.crop((0,90,128,128)).tobytes()
for n,img in [('body',body),('arm',arm),('hair_pose',pose)]: img.save(out/(n+'.png'))
stage=Image.new('RGBA',(256,128),'#252b38');stage.alpha_composite(src);stage.alpha_composite(pose,(128,0));stage.resize((1280,640),Image.Resampling.NEAREST).convert('RGB').save(out/'comparison.png')
