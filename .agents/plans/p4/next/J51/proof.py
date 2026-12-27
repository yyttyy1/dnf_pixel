"""Recover actual PNG cells and compare them to source images at native resolution."""
from base import ART, NEXT, PREP, WORK, load, digest, require, json
from books import HOME_ART, LAB, ACTOR, WEAPONS, inputs, p10, j56
from PIL import Image, ImageDraw, ImageOps, ImageFont, ImageColor
from functools import lru_cache

class Book:
    def __init__(self,path):
        doc=load(path/'index.json')
        self.clip={c['id']:c['frames'] for c in doc['clips']}
        self.cells=doc['cells']
        self.images=[Image.open(path/f'page{i}.png').convert('RGBA') for i in range(len(doc['pages']))]

    @lru_cache(300)
    def tile(self,n):
        c=self.cells[n-1]; im=self.images[c['page']]
        l,t=c['x'],im.height-c['y']-c['h']
        return im.crop((l,t,l+c['w'],t+c['h'])),(128+c['dx'],180-c['dy']-c['h'])

    def render(self,f,w,s,t,flip=False):
        im=Image.new('RGBA',(480,192))
        def draw(n):
            if n>0:
                tile,(x,y)=self.tile(n); x+=112
                if flip: x=480-x-tile.width; tile=ImageOps.mirror(tile)
                require(0<=x<=480-tile.width and 0<=y<=192-tile.height,(x,y))
                im.alpha_composite(tile,(x,y))
        i=s*6+t
        draw(f['rearByWeapon'][w] if 'rearByWeapon' in f else f.get('rearFx',-1))
        if 'ghosts' in f: draw(f['ghosts'][s*5+w])
        if f['behind']: draw(f['weapon'][w])
        draw(f['body'][t]); draw(f['back'][i]); draw(f.get('underBlade',-1))
        if 'glints' in f: draw(f['glints'][w])
        if not f['behind']: draw(f['weapon'][w])
        draw(f['front'][i]); draw(f['hands'][t]);
        draw(f['frontByWeapon'][w] if 'frontByWeapon' in f else f.get('frontFx',-1))
        return im


def verify(root):
    project=root/'release/Project'; dev=root/'development/Project'
    data=inputs()
    mirror=load(dev/LAB)
    maps={r['key']:(r['route'],r['slot']) for c in mirror['clips'] for r in c['frames'] if 'route' in r}
    require(len(maps)==572 and all('sheet' not in r for c in mirror['clips'] for r in c['frames']),'check mirror')
    for i in range(6): maps[f'swordsman/town/i0{i}']=('angled',i)
    require(maps.keys()==data.keys(),'missing routes')
    for path in [HOME_ART,ART/'j50/swordsman']:
        for src in (project/path).rglob('*'):
            if src.is_file(): require(digest(src)==digest(dev/src.relative_to(project)),src)
    books={src:Book(project/path) for src,path in [('P08',HOME_ART/'town'),('P09',HOME_ART/'battle'),
           ('J47',ART/'j50/swordsman'),('J53',ART/'j56/swordsman')]}
    books['P10']=books['P09']
    stats=dict(keys=0,layers=0,grips=0,feet=0,scenes=0,fx=0,changedPixels=0)
    palettes={f:load(PREP/f/'palette.json') for f in ('P08','P09','P10')}
    palettes['J47']=palettes['J53']=load(NEXT/'J55/palette.json')
    for name,p in palettes.items():
        for tone,colors in p['maps'][ACTOR].items():
            if name=='J53': break
            p['maps'][ACTOR][tone]={ImageColor.getrgb(k)+(255,):ImageColor.getrgb(v)+(255,) for k,v in colors.items()}
    seen={}
    for k,(src,r) in data.items():
        stats['keys']+=1
        base=(PREP if src[0]=='P' else NEXT)/src
        book=books[src]; clip,slot=maps[k]; f=book.clip[clip][slot]
        require(f['ms']==r['ms'] and f['behind']==r['weaponBehind'],k)
        if 'slot' in r: require(slot==r['slot'],k)
        def compare(name,ids,skin=True):
            name0=src+'/'+name
            token=(name0,skin)
            if token in seen:
                require(seen[token]==ids,name); return
            seen[token]=ids
            original=Image.open(base/name).convert('RGBA'); box=original.getchannel('A').getbbox()
            for i,n in enumerate(ids):
                stats['layers']+=1
                if not box:
                    require(n==-1,(k,name)); continue
                require(n>0,k)
                tile,pos=book.tile(n)
                require(pos==box[:2],(k,name,pos,box))
                expected=original.copy()
                if i and skin:
                    p=palettes[src]; colors=p['maps'][ACTOR][j56.TONES[i]]; pix=expected.load()
                    spans=p['masks'][ACTOR][name0]
                    for start,length in zip(spans[::2],spans[1::2]):
                        for j in range(start,start+length):
                            xy=j%256,j//256
                            color=pix[xy]; pix[xy]=colors.get(color,color)
                            stats['changedPixels']+=color!=pix[xy]
                require(tile.tobytes()==expected.crop(box).tobytes(),(k,name,i))
        for name in ['body','hands']: compare(r[name],f[name])
        for i,sleeve in enumerate(('base','sleeve')):
            for name in ('front','back'): compare(r['sleeves'][sleeve][name],f[name][i*6:i*6+6])
        for i,w in enumerate(WEAPONS):
            blade=r['weapons'][w]
            compare(blade['image'],[f['weapon'][i]],False)
            if src=='P09':
                for label,part in [('rearByWeapon','back'),('frontByWeapon','front')]:
                    n=f.get(label,[-1]*5)[i]
                    compare(blade['fx'][part],[n],False); stats['fx']+=n>0
            if w=='none': require(f['weapon'][i]==-1,k); continue
            tile,(x,y)=book.tile(f['weapon'][i]); flipped=ImageOps.mirror(tile)
            for grip in (r['gripMain'],r['gripOff']):
                if not grip: continue
                gx,gy=grip[0]-x,grip[1]-y
                require(tile.getpixel((gx,gy))[3] and flipped.getpixel((tile.width-1-gx,gy))[3],(k,w,grip))
                stats['grips']+=1
        for name in r.get('contacts',[]):
            x,y=r['feet'][name]; im=book.render(f,4,0,0)
            require(im.getpixel((x+112,y-1))[3],(k,name)); stats['feet']+=1
        if src=='P10':
            for i,w in enumerate(WEAPONS):
                for s,sleeve in enumerate(('base','sleeve')):
                    for left in (False,True):
                        t=(i+slot+s)%6
                        im=book.render(f,i,s,t,left)
                        parts=p10.pieces(r,sleeve,w,j56.TONES[t]); expected=p10.scene(r,parts,r['weapons'][w]['tip'],left)
                        require(im.tobytes()==expected.tobytes(),(k,w,s,left)); stats['scenes']+=1
    print('PASS RGBA',stats,flush=True)
    (root/'verified.json').write_bytes(json.dumps(stats,indent=2).encode())
    board(root,books,maps,data)

def board(root,books,maps,data):
    image=Image.new('RGB',(1630,1564),'#101d2a'); d=ImageDraw.Draw(image)
    font=lambda n:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n)
    d.text((30,18),'剑士  /  全动作换装',font=font(35),fill='#ffdf99')
    d.text((935,31),'J51     /     发布图集原格还原     ·     双袖、六色、四剑与空手',font=font(21),fill='#adcbd9')
    cases=[('镇内站姿','town/i00'),('快步','town/w17'),('加速','town/a03_4'),('刹车','town/b10_2'),
           ('战斗待机','hero/idle/0'),('横斩   249 ms','hero/X/249'),('追斩   128.5 ms','hero/A/128.5'),('破势   343 ms','hero/S/343'),
           ('防御   130 ms','hero/D/130'),('一渡','cut/1/4'),('二渡   身后遮挡','cut/2/2'),('三渡','cut/3/3'),
           ('旋风   210 ms','j14/swordsman_whirlwind/sweep/60'),('招架   100 ms','j14/swordsman_parry/riposte/30'),
           ('天落   440 ms','j14/swordsman_skyfall/strike/80'),('刃风   580 ms','j14/swordsman_edge_storm/wave/360')]
    for n,(label,name) in enumerate(cases):
        key='swordsman/'+name; clip,slot=maps[key]; book=books[data[key][0]]
        w=[0,1,2,3,4,2,0,1,4,3,2,0,1,4,3,2][n]
        frame=book.clip[clip][slot]; im=book.render(frame,w,n%2,n%6,n in [3,6,9,13,14]); box=im.getbbox()
        sprite=im.crop(box); scale=min(2,370/sprite.width,275/sprite.height)
        sprite=sprite.resize((round(sprite.width*scale),round(sprite.height*scale)),Image.Resampling.NEAREST)
        x,y=25+(n%4)*398,90+(n//4)*364
        d.rounded_rectangle((x,y,x+384,y+350),12,fill='#213246' if n%2 else '#232f43')
        image.paste(sprite,(x+(384-sprite.width)//2,y+278-sprite.height),sprite)
        d.text((x+18,y+286),label,fill='#f3d99a',font=font(22))
        d.text((x+18,y+317),['旧制短剑','巡林短刃','暮铁长剑','断门锋','空手'][w]+'  /  '+('阔袖' if n%2 else '束袖')+'  /  '+['原色','瓷白','蜜桃','浅麦','古铜','深栗'][n%6],fill='#cedce6',font=font(17))
    image.save(root/'contacts.png')
    print('PASS contacts',digest(root/'contacts.png'))
