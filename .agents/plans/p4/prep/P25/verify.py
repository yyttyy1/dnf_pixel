"""Run the isolated P28 fixture and compose the guide from its actual 120 Hz samples."""
from hashlib import sha256
from pathlib import Path
import json
import runpy
import sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
COMMON = HERE.parent / 'P28/run.py'
J23 = HERE.parents[3] / 'tmp/p4-j23'
ART = HERE/'Art'
OUT = HERE/'Evidence'
draw = runpy.run_path(str(ART/'cart.py'))
driver = runpy.run_path(str(COMMON))


def digest(data):
    return sha256(data).hexdigest()


def verify_art():
    sheet = Image.open(ART/'elite2.png')
    assert sheet.mode == 'RGBA' and sheet.size == (1024,384)
    cells = []
    for n in range(24):
        x,y = n%8*128,n//8*128
        im = sheet.crop((x,y,x+128,y+128))
        assert im.tobytes() == draw['frame'](n).tobytes(), 'rebuild cart.py'
        left,top,right,bottom = im.getbbox()
        assert left > 0 and top > 0 and right < 128 and bottom == 116, (n,im.getbbox())
        assert set(im.getchannel('A').tobytes()) == {0,255}
        cells.append(im)
    assert len(set(i.tobytes() for i in cells)) == 24
    assert Image.open(ART/'railshield.png').tobytes() == draw['shield']().tobytes()
    print('Art: 24 distinct poses, pivot (64,116), binary alpha, no clipping')
    return cells


def load(case):
    manifest = dict(line.split('  ',1)[::-1] for line in (J23/'candidate.sha256').read_text().splitlines())
    hashes = dict(line.split('  ',1)[::-1] for line in (case/'inputs.sha256').read_text().splitlines())
    for f in [COMMON, HERE/'verify.py', ART/'cart.py', ART/'elite2.png', ART/'railshield.png']:
        hashes[f.relative_to(HERE.parents[3]).as_posix()] = digest(f.read_bytes())
    paths = {}
    for item in ['mine/field.png','hero/base.png','hero/poses.json','mageart/hero.png']:
        name = 'Assets/Resources/P4/'+item
        path = J23/'Project'/name
        h = digest(path.read_bytes())
        assert h == manifest[name], name+' differs from J23'
        hashes['tmp/p4-j23/Project/'+name] = h
        paths[item] = path
    (OUT/'inputs.sha256').write_bytes(''.join(f'{hashes[k]}  {k}\n' for k in sorted(hashes)).encode())
    data = json.loads(paths['hero/poses.json'].read_text(encoding='utf8'))['frames'][0]
    base = Image.open(paths['hero/base.png'])
    x,y = data['x'], base.height - data['y'] - data['h']
    hero = base.crop((x,y,x+data['w'],y+data['h']))
    mage = Image.open(paths['mageart/hero.png']).crop((0,0,64,64)).resize((128,128),0)
    return Image.open(paths['mine/field.png']).convert('RGBA'), hero, mage


def ground(scene, row, cells, actor, mage):
    art = scene.copy()
    overlay = Image.new('RGBA',scene.size)
    d = ImageDraw.Draw(overlay)
    direction = row['Facing']
    for mark in row['Marks']:
        x,y,w,h = [round(mark[k]) for k in ('X','Y','HalfWidth','HalfDepth')]
        kind = mark['Kind']
        if kind in ('target','prop'):
            plate = draw['shield']()
            overlay.alpha_composite(plate if direction < 0 else ImageOps.mirror(plate),(x-w,y-h))
            if kind == 'target':
                d.line((x-8,y-34,x,y-27,x+8,y-34),'#173344',7)
                d.line((x-8,y-35,x,y-28,x+8,y-35),'#92ffda',3)
            continue
        rect = (x-w,y-h,x+w,y+h)
        if kind in ('track','danger'):
            dash = kind == 'track'
            line = '#ffe391' if dash else '#ff7951'
            d.rectangle(rect,fill=(205,113,24,45) if dash else (192,41,48,86))
            for a in range(x-w, x+w, 18 if dash else w*2+1):
                b = min(a+10,x+w) if dash else x+w
                for v in (y-h,y+h):
                    d.line((a,v,b,v),'#342032',5)
                    d.line((a,v,b,v),line,3)
            for a in range(x-w+28,x+w-16,70):
                pts = (a,y-9,a+9*direction,y,a,y+9)
                d.line(pts,'#422138',6)
                d.line(pts,line,3)
        elif kind in ('ram','safe'):
            d.rectangle(rect,outline='#fff2c0' if kind=='ram' else '#95ffe4',width=3)
    art.alpha_composite(overlay)
    cx,cy = round(row['EnemyX']),round(row['EnemyY'])
    hx,hy = round(row['X']),round(row['Y'])
    cart = cells[row['Pose']]
    layers = [(cy,cart if direction < 0 else ImageOps.mirror(cart),cx-64,cy-116),
              (hy,actor if hx<cx else ImageOps.mirror(actor),hx-actor.width//2,hy-actor.height+(8 if mage else 4))]
    for _,im,left,top in sorted(layers,key=lambda a:a[0]):
        art.alpha_composite(im,(left,top))
    return art.crop((0,302,1194,608))


def guide(case, cells):
    scene,hero,mage = load(case)
    sword, summon = [json.loads((case/(job+'.json')).read_text()) for job in ('sword','summoner')]
    canvas = Image.new('RGB',(1194,1284),'#19182c')
    drawpage = ImageDraw.Draw(canvas)
    def text(x,y,s,size,color='#fff2ce'):
        face = ImageFont.truetype('msyhbd.ttc', size)
        assert drawpage.textbbox((x,y),s,font=face)[2] < 1194
        drawpage.text((x,y),s,font=face,fill=color)

    text(30,20,'铜矿   /   第七班     ·     可选挑战',20,'#ffb466')
    text(27,55,'脱钩车',46)
    text(30,129,'铁壳抵消一半伤害。让它撞上轨盾，趁机打暴露的轮芯。',22,'#c0d4db')
    for i,n in enumerate((4,11,14,21)):
        x = 640+i*137
        canvas.paste(cells[n],(x,6),cells[n])
        text(x+40,137,('寻轨','锁轨','冲撞','露芯')[i],20,'#83f3d2' if i==3 else '#ffcc74')

    for i,(trace,t,caption) in enumerate([
        (sword,82,'虚线跟脚。车头朝左，先去上轨，让脚点与轨盾齐平。'),
        (sword,202,'实线锁定。向下离开红线，别沿轨后退。'),
        (sword,241,'白框标出车身此刻的碰撞范围。等车经过，再回到上轨。'),
        (summon,844,'朝右时改引下轨。撞盾后齿轮露出，趁这两秒打出双倍伤害。')]):
        row = trace[t-1]
        assert row['Tick']==t and row['Phase']==('Read','Lock','Run','Open')[i]
        y = 181+i*267
        is_mage = trace is summon
        image = ground(scene,row,cells,mage if is_mage else hero,is_mage)
        top = 83 if is_mage else 3 if i == 0 else 24
        canvas.paste(image.crop((0,top,1194,top+204)),(0,y+48))
        text(30,y+5,f'0{i+1}',23,'#ffbd6a')
        text(87,y+5,caption,22)
        text(995,y+9,('召唤师' if is_mage else '剑士') + f'  /  {t} 拍',18,'#a0d8cd')
    text(30,1247,'图鉴演示   ·   120 拍 / 秒    |    离线战斗实录坐标，角色用站姿示位',17,'#9eafbf')
    canvas.save(OUT/'guide.png')
    strip = Image.new('RGB',(512,256),'#a1adb9')
    for i,n in enumerate((4,11,14,21)):
        strip.paste(cells[n],(i*128,0),cells[n])
        strip.paste('#192037',(i*128,128,i*128+128,256),cells[n])
    strip.resize((2048,1024),0).save(case/'silhouettes.png')


if __name__ == '__main__':
    cells = verify_art()
    case = driver['run']('P25')
    OUT.mkdir(exist_ok=True)
    guide(case,cells)
    for file in ['sword.csv','summoner.csv','run.log']:
        (OUT/file.replace('run.log','results.txt')).write_bytes((case/file).read_bytes().replace(b'\r',b''))
