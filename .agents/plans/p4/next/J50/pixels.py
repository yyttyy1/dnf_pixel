"""Compare actual release cutouts with lab originals, the F1 sheets and the source grip pixels."""
from PIL import Image, ImageOps, ImageDraw, ImageFont
from stage import NEXT, require, digest
from pack import FX, read


class Book:
    def __init__(self,folder):
        self.data = read(folder/'index.json')
        self.images = [Image.open(folder/f'page{i}.png').convert('RGBA') for i in range(len(self.data['pages']))]
        self.clips = {c['id']:c['frames'] for c in self.data['clips']}

    def image(self,n):
        result = Image.new('RGBA',(256,192))
        if n not in (0,-1):
            c = self.data['cells'][n-1]
            im = self.images[c['page']]
            l,t = c['x'], im.height-c['y']-c['h']
            result.paste(im.crop((l,t,l+c['w'],t+c['h'])),(128+c['dx'],180-c['dy']-c['h']))
        return result

    def render(self,f,weapon,tone,sleeve,lights=True):
        s = sleeve*6+tone
        seq = [f['body'][tone], f['back'][s], f['front'][s], f['hands'][tone]]
        seq.insert(0 if f['behind'] else 2, f['weapon'][weapon])
        if lights: seq = [f.get('rearFx',0),*seq,f.get('frontFx',0)]
        out = Image.new('RGBA',(256,192))
        for n in seq: out.alpha_composite(self.image(n))
        return out


def compare(root):
    rel, dev = [root/m/'Project/Assets/Resources/P4' for m in ['release','development']]
    board = Image.new('RGB',(1800,1720),'#171d31')
    draw = ImageDraw.Draw(board)
    def label(x,y,s,size=23,col='#e5eced'):
        draw.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size),fill=col)
    label(42,22,'双职业  /  手持、衣袖与肤色',33,'#f3ce88')
    label(1260,35,'J50     ·     发布图集离线合成     /     原色与换装',21,'#8fcdcc')
    names = ['斜侧','右侧','背面','左侧','正面']
    count=grips=fx=0
    F1 = read(FX/'timing.json')['actions']['X']
    sheets = {k:Image.open(FX/v).convert('RGBA') for k,v in F1['layers'].items()}
    for actor in ('swordsman','summoner'):
        sword = actor=='swordsman'
        stand = Book(rel/'j56'/actor)
        moves = Book(rel/'j50'/actor)
        lab = Book(dev/'j56/lab'/actor)
        views = Book(dev/'j56'/actor)
        ref = {f['key']:f for entries in lab.clips.values() for f in entries if not f.get('sheet')}
        frames = []
        for kind,rows in stand.clips.items():
            for i,f in enumerate(rows): frames.append((stand,f,views,views.clips[kind][i]))
        if sword:
            originals = [f for f in read(NEXT/'J47/index.json')['frames'] if '/X/' in f['key'] and f['ms']<520]
            for i,f in enumerate(moves.clips['X']):
                x,y,w,h = F1['poses'][i]['rect']
                for a,b in [('rearFx','back'),('frontFx','front')]:
                    original = sheets[b].crop((x,y,x+w,y+h))
                    result = moves.image(f[a])
                    # F1 carries non-zero RGB beyond the alpha bounding box. The atlas crops it.
                    box = original.getchannel('A').getbbox()
                    require(original.getchannel('A').tobytes()==result.getchannel('A').tobytes() and
                            (not box or original.crop(box).tobytes()==result.crop(box).tobytes()),('F1',a,i))
                    fx+=1
                frames.append((moves,f,lab,ref[originals[i]['key']]))
        else:
            for clip,index in [('motion','index'),('bridge','bridge')]:
                originals = [f for f in read(NEXT/f'J48/{index}.json')['frames'] if f['clip']!='idle']
                for i,f in enumerate(moves.clips[clip]): frames.append((moves,f,lab,ref[originals[i]['key']]))
        for book,f,source,raw in frames:
            require(f['ms']==raw['ms'] and f['behind']==raw['behind'],raw['key'])
            for layer in ['body','back','front','hands','weapon']:
                require(len(f[layer])==len(raw[layer]),raw['key'])
                for a,b in zip(f[layer],raw[layer]):
                    if a==b==-1: continue
                    require(book.image(a).tobytes()==source.image(b).tobytes(),(raw['key'],layer))
                    count+=1
            require(f['weapon'][-1]==-1,raw['key'])
            for n in f['weapon'][:-1]:
                w = book.image(n)
                for grip in [raw['grip'],raw.get('off')]:
                    if not grip: continue
                    x,y = grip
                    require(w.getpixel((x,y))[3] and ImageOps.mirror(w).getpixel((255-x,y))==w.getpixel((x,y)),raw['key'])
                    grips+=1
        for i,clip in enumerate(stand.clips):
            x=42+i*348
            for k in range(2):
                row = k*2+int(not sword)
                y=94+row*330
                draw.rounded_rectangle((x,y,x+324,y+309),10,'#273449' if row<2 else '#273049')
                if not k:
                    img=stand.render(stand.clips[clip][0],i,(i+int(not sword))%6,int(sword and i%2))
                    title=names[i]+'  /  '+(['旧制短剑','巡林短刃','暮铁长剑','断门锋','空手'] if sword else
                        ['练习短杖','巡林短杖','暮铁杖','断门杖','空手'])[i]
                elif sword:
                    img=moves.render(moves.clips['X'][17],i,3,i%2,lights=i!=0)
                    title=['249 ms · 关闭刀光对照','249 ms · 阔袖','249 ms · 束袖','249 ms · 阔袖','249 ms · 空手与独立刀光'][i]
                else:
                    page,slot,title=[('bridge',2,'起步 · 右'),('motion',10,'行走 · 左'),('motion',18,'奔跑 · 右'),
                                     ('motion',28,'奔跑 · 左'),('bridge',49,'转身 · 空手')][i]
                    img=moves.render(moves.clips[page][slot],i,1,0)
                l,t,r,b=img.getbbox()
                scale=2
                cut=img.crop((l,t,r,b)).resize(((r-l)*scale,(b-t)*scale),Image.Resampling.NEAREST)
                board.paste(cut,(x+162-cut.width//2,y+258-cut.height),cut)
                label(x+22,y+266,title,22,'#d6dfe6')
        for i,tone in enumerate(['原色','瓷白','蜜桃','浅麦','古铜','深栗']):
            x=76+i*286
            img=stand.render(stand.clips['front'][0],2,i,int(sword)).crop((45,64,190,186))
            board.paste(img,(x+(0 if sword else 106),1450),img)
            label(x+76,1590,tone,22,'#a9d9db')
    label(44,1660,'同一槽位只绘一把武器。斜站与四个方向为原生视角；下排双职业保持同一件装备，对照六种肤色。',21,'#b2bfca')
    board.save(root/'contacts.png')
    print('PASS release/dev cell comparisons:',count,'grip pixels:',grips,'F1 frames:',fx,'board:',digest(root/'contacts.png'),flush=True)
