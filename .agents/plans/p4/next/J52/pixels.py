"""Reconstruct the actual atlas cells at 1:1, compare RGBA and hand occlusion to the source."""
from PIL import Image,ImageFont,ImageDraw,ImageChops
from pathlib import Path
import json
import io
import zipfile
from stage import WORK, PREP, NEXT, ART, LAB, require, digest
from pack import read, BOOK, clips, DIRS, LABELS, CHOICES


def blank(): return Image.new('RGBA',(256,192))


class Browser:
    def __init__(self,folder):
        self.data=read(folder/'index.json')
        self.pages=[Image.open(folder/f'page{i}.png').convert('RGBA') for i in range(len(self.data['pages']))]
        self.actions,self.steps=[c['frames'] for c in self.data['clips']]

    def image(self,n):
        im=blank()
        if n==-1: return im
        c=self.data['cells'][n-1]
        p=self.pages[c['page']]
        x,y=c['x'],p.height-c['y']-c['h']
        im.paste(p.crop((x,y,x+c['w'],y+c['h'])),(128+c['dx'],180-c['dy']-c['h']))
        return im

    def draw(self,row,tone,w):
        result=blank()
        for k in ('body','back','weapon','front','hands'):
            result.alpha_composite(self.image(row[k][w if k=='weapon' else tone]))
        return result


def tint(src,mask,mapping):
    result=src.copy()
    for start,n in zip(mask[::2],mask[1::2]):
        for i in range(start,start+n):
            xy=i%256,i//256
            rgba=result.getpixel(xy)
            col=mapping.get('#'+bytes(rgba[:3]).hex())
            if col: result.putpixel(xy,tuple(bytes.fromhex(col[1:]))+(255,))
    return result


def verify(root,dev=None,joined=None):
    require(root.resolve()==root and root.is_relative_to(WORK),root)
    release=root/'release/Project'
    dev=dev or root/'development/Project'
    joined=joined or root/'joined/development/Project'
    for path in (release/BOOK).iterdir():
        require(digest(path)==digest(dev/BOOK/path.name)==digest(joined/BOOK/path.name),path.name)
    book=Browser(release/BOOK)
    lab=read(dev/LAB/'index.json')['clips'][14:]
    source=clips()
    frames={f['key']: (pack,f) for name,(pack,t,rows) in source.items() if name.rsplit('-',1)[0] not in CHOICES for f in rows}
    slot={k:i for i,k in enumerate(frames)}
    count=0
    for i,(name,(pack,ticks,rows)) in enumerate(source.items()):
        require(len(rows)==len(lab[i]['frames']) and abs(ticks-lab[i]['duration']*.12)<.0001,name)
        for j,f in enumerate(rows):
            cell=lab[i]['frames'][j]
            require(cell['key']==f['key'] and cell['summonCell']==1+slot[f['key']] and
                    cell['ms']==f['ms'] and cell['grip']==(f['gripMain'] if f['effect'].get('attachedVisible',True) else None),name)
            count+=1
    palette={p:read(PREP/p/'palette.json') for p in ('P11','P12')}
    grips=layers=gait=hidden=0
    vis=[99999]*4
    shoes={}
    for d in DIRS:
        for i in range(8):
            src=NEXT/f'J38/frames/run-{d}/{i:02}'
            order=read(src/'anchors.json')['order']
            shoe=blank()
            with zipfile.ZipFile(src/'source.ora') as z:
                for index,(key,_) in enumerate(order):
                    if key.endswith('Boot'):
                        shoe.alpha_composite(Image.open(io.BytesIO(z.read(f'data/{len(order)-index-1:02}.png'))).convert('RGBA'))
            # The original LowerBody also contains the hem through row 168.
            require(shoe.crop((0,169,256,192)).tobytes()==Image.open(src/'LowerBody.png').convert('RGBA').crop((0,169,256,192)).tobytes(),src)
            shoes[d,i]=shoe
    for i,(key,(pack,f)) in enumerate(frames.items()):
        row=book.actions[i]
        require(f['ms']==row['ms'] and row['weapon'][-1]==-1,key)
        def load(path): return Image.open(PREP/pack/path).convert('RGBA')
        grip=tuple(f['gripMain'])
        blanked=not f.get('visible',True)
        if blanked:
            require(all(n==-1 for k in ('body','back','weapon','front','hands') for n in row[k]),key)
            hidden+=1
        for k in ('body','hands'):
            raw=load(f[k])
            mask=palette[pack]['masks']['summoner'][pack+'/'+f[k]]
            for j,t in enumerate(book.data['tones']):
                wanted=tint(raw,mask,palette[pack]['maps']['summoner'][t])
                require(wanted.tobytes()==book.image(row[k][j]).tobytes(),(key,t,k))
                layers+=1
        hands=book.image(row['hands'][0])
        gesture=tuple(f['gesture'])
        bare=book.draw(row,0,4)
        for w,item in enumerate(book.data['weapons']):
            raw=load(f['weapons'][item]['image'])
            require(raw.tobytes()==book.image(row['weapon'][w]).tobytes(),(key,item))
            layers+=1
            if blanked or item=='none': continue
            covered=ImageChops.subtract(raw.getchannel('A'),hands.getchannel('A'))
            require(raw.getpixel(grip)[3]==255 and hands.getpixel(grip)[3]==255 and not covered.getpixel(grip),key)
            if pack=='P11': require(not covered.getpixel(gesture) and bare.getpixel(gesture)[3]==255,key)
            vis[w]=min(vis[w],covered.histogram()[255]); grips+=1
        if pack!='P11': continue
        for phase in range(8):
            step=book.steps[8*i+phase]
            require(step['weapon']==row['weapon'] and step['hands']==row['hands'] and len(set(step['body']))==1,key)
            toe=book.image(step['body'][0])
            require(toe.tobytes()==shoes[DIRS[f['side']<0],phase].tobytes(),(key,phase))
            require(toe.getbbox()[3]<=180 and step['back']==book.steps[8*i]['back'],key)
            gait+=1
    require(grips==1488 and hidden==4 and count==446 and gait==2048,'coverage')
    result=dict(cells=len(book.data['cells']),rawBytes=sum(im.width*im.height*4 for im in book.pages),
                labFrames=count+96,sources=len(frames),hidden=hidden,grips=grips,gait=gait,layers=layers,
                minimumStaffPixels=vis)
    contacts(root,book,source,slot)
    result['contactSHA256']=digest(root/'contacts.png')
    (root/'pixels.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('PASS pixels',result,flush=True)


def contacts(root,book,source,slot):
    grid=Image.new('RGB',(1460,1290),'#151c2d')
    pen=ImageDraw.Draw(grid)
    def label(x,y,text,sz=20,fill='#d3dee8'):
        pen.text((x,y),text,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',sz),fill=fill)
    label(40,20,'星钥手令  /  召唤师全动作换装',32,'#f8d798')
    label(1025,32,'J52    ·    发布图集原位回填    /    2×',20,'#9de0dd')
    for w,name in enumerate(('练习短杖','巡林短杖','暮铁杖','断门杖','空手')):
        label(122+w*280,80,name,22,'#9de0dd')
    rows=[('basic-cast',1),('ember-pursuit',2),('mist-intercept',1),('stone-bash',2),('rally-cast',1),
          ('drive-cast',2),('recall-cast',3),('feather-cast',6),('shelter-cast',3),('guard-perfect',1),
          ('jump-normal',5),('jump-wind',7),('blink-cast',3),('blink-cast',7),('hurt-air',2),
          ('hurt-ground',5),('down-defeated',0),('ember-pursuit',3),('ward-cast',3),('rally-hold',4)]
    for i,(name,j) in enumerate(rows):
        col,r=i%5,i//5
        side=DIRS[(col+r)%2]
        f=source[name+'-'+side][2][j]
        index=slot[f['key']]
        row=book.steps[index*8+6] if i==17 else book.actions[index]
        x,y=40+col*280,118+r*284
        pen.rounded_rectangle((x,y,x+260,y+268),9,'#26334a')
        pen.line((x+34,y+208,x+226,y+208),'#445069')
        art=book.draw(row,i%6,col).crop((68,79,188,186)).resize((240,214),Image.Resampling.NEAREST)
        grid.paste(art,(x+10,y+6),art)
        label(x+16,y+225,('跑动' if i==17 else '')+LABELS[name]+'  ·  '+('左' if side=='left' else '右')+f'  {f["tick"]} 拍')
    label(40,1258,'横线标示角色局部脚点。跳高、击退、伙伴、地影及双端传送门在战斗中单独绘制。',17)
    grid.save(root/'contacts.png')
