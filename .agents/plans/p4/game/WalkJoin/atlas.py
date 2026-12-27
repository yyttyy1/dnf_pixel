"""Read actual atlas + dye bytes as installed. No imports from the drawing source."""
import gzip, hashlib, json, struct
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont
from layer import ROOT, SUMMIT, ART, TOWN, CLOTH, WORK, need, read, write, scratch, index, manifest

SAMPLE = ROOT/'prep/P35/Mods/Skins/ember-maple/skin.json'
PALETTE = {bytes.fromhex(t['from']):bytes.fromhex(t['to']) for t in json.loads(read(SAMPLE))['colors']}


class Atlas:
    def __init__(self,folder):
        self.data = json.loads(read(folder/'index.json'))
        self.frames = self.data['clips'][0]['frames']
        self.cells = self.data['cells']
        self.images = {}
        self.dyed = {}
        pages = []
        basis = hashlib.sha256(json.dumps(self.cells,sort_keys=True,separators=(',',':')).encode('ascii'))
        for i,spec in enumerate(self.data['pages']):
            file = folder/f'page{i}.png'
            basis.update(hashlib.sha256(read(file)).digest())
            with Image.open(file) as page:
                need(page.size==(spec['w'],spec['h']) and page.mode=='RGBA',file)
                pages.append(page.copy())
        self.basis = basis.hexdigest()
        for i,c in enumerate(self.cells,1):
            need(0<=c['page']<len(pages),i)
            page = pages[c['page']]
            x,w,h = c['x'],c['w'],c['h']
            y = page.height-c['y']-h
            need(0<=x<x+w<=page.width and 0<=y<y+h<=page.height,i)
            self.images[i] = page.crop((x,y,x+w,y+h))

    def clothing(self,project,kind='town'):
        header = read(project/CLOTH[0].replace('-town','-'+kind))
        raw = gzip.decompress(read(project/CLOTH[1].replace('-town','-'+kind)))
        patches = {item['cell']:item for item in json.loads(read(SAMPLE))['patches'] if item['atlas']==kind}
        need(header[:64].decode()==self.basis and len(raw)<=8*1024*1024,'dye basis or length')
        cursor = 0
        for *ids,w,h,start,count in struct.iter_unpack('<8HiH',header[64:]):
            need(cursor==start and count>0 and w*h<=256*192,ids)
            cursor += 5*count
            need(cursor<=len(raw),'mask overrun')
            colors = list(struct.iter_unpack('<H3s',raw[start:cursor]))
            need(len({i for i,_ in colors})==count,'duplicate pixels')
            patch = None
            for cell in set(ids).intersection(patches):
                need(patches[cell]['basis']==self.basis and patch is None,'sample basis')
                with Image.open(SAMPLE.parent/patches[cell]['file']) as overlay:
                    need(overlay.size==(w,h),'sample dimensions')
                    patch = overlay.convert('RGBA').tobytes()
            for key in set(ids):
                need(key not in self.dyed and self.images[key].size==(w,h),key)
                pixels = bytearray(self.images[key].tobytes())
                for offset,rgb in colors:
                    i = offset*4
                    need(offset<w*h and pixels[i:i+4]==rgb+b'\xff',('wrong base pixel',key,offset))
                    if patch and patch[i+3]: pixels[i:i+3] = patch[i:i+3]
                    elif rgb in PALETTE: pixels[i:i+3] = PALETTE[rgb]
                self.dyed[key] = Image.frombytes('RGBA',(w,h),bytes(pixels))
        need(cursor==len(raw),'unclaimed color bytes')
        return (len(header)-64)//22,cursor//5

    def pose(self,f,tone=0,sleeve=0,weapon=0,dye=False):
        n = tone+sleeve*6
        layers = [f['body'][tone],f['back'][n],f['front'][n],f['hands'][tone]]
        layers.insert(0 if f['behind'] else 2,f['weapon'][weapon])
        image = Image.new('RGBA',(256,192))
        for k in layers:
            if k==-1: continue
            c = self.cells[k-1]
            patch = self.dyed.get(k,self.images[k]) if dye else self.images[k]
            image.alpha_composite(patch,(128+c['dx'],180-c['dy']-c['h']))
        return image


def compare(old,new,idle,out):
    # All rows render at identical scale and at the exact same foot origin.
    columns = [('站街',None),('起步',66),('落脚',0),('经过',6),('换脚',12),('跑步',24),('停步',69)]
    samples = [('原比例',old,False),('新比例',new,False),('新比例 · 赤枫行',new,True)]
    w,h,left,top = 152,146,128,40
    board = Image.new('RGBA',(left+len(columns)*w+12,top+len(samples)*h+12),'#151a2b')
    draw = ImageDraw.Draw(board)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',14)
    for x,(title,slot) in enumerate(columns):
        px = left+x*w
        draw.text((px+w//2,20),title,font=font,anchor='mm',fill='#fcda96')
        for y,(name,atlas,dye) in enumerate(samples):
            py = top+y*h
            draw.text((left//2,py+h//2),name,font=font,anchor='mm',fill='#dce6fa')
            draw.rectangle((px+1,py+1,px+w-2,py+h-2),fill='#b0a490')
            draw.line((px+3,py+134,px+w-4,py+134),fill='#8c8170')
            actor = atlas.pose(atlas.frames[slot],dye=dye) if slot is not None else idle.pose(idle.frames[0],dye=dye)
            board.alpha_composite(actor.crop((52,46,204,192)),(px,py))
    board.convert('RGB').resize((board.width*2,board.height*2),Image.Resampling.NEAREST).save(out/'proportions.png')


def head(im):
    # Compare the whole hair, face and expression area after removing the authored bob and lean.
    bbox = im.getbbox()
    cut = im.crop((0,bbox[1],im.width,bbox[1]+49))
    return cut.crop(cut.getbbox()).tobytes()


def inspect(p):
    need(p.resolve(strict=True)==p and p.name=='Project' and p.is_relative_to(WORK),p)
    need(index(p)==manifest(p.parent/'candidate.sha256'),'candidate drift')
    out = scratch('pixels-')
    print(out,flush=True)
    old,new,idle = Atlas(SUMMIT/'Project'/TOWN),Atlas(p/TOWN),Atlas(p/ART/'j56/swordsman')
    families,pixels = new.clothing(p)
    idle.clothing(p,'idle')
    compare(old,new,idle,out)
    need(all(new.data[k]==old.data[k] for k in ('actor','tones','weapons','pages')),'layout drift')
    need(len(new.frames)==316 and new.data['clips'][0]['id']=='town','town slots')
    used = set(); checks = 0; rows=[]
    faces = [{head(idle.pose(clip['frames'][0],tone=t)) for clip in idle.data['clips'][:2]} for t in range(6)]
    for i,f in enumerate(new.frames):
        if 38<=i<64:
            need(f==old.frames[i] and not f,'reserved slots')
            continue
        need(f['ms']==old.frames[i]['ms'] and f['behind']==old.frames[i]['behind'],'timing/order')
        for k,n in [('body',6),('hands',6),('front',12),('back',12),('weapon',5)]:
            need(len(f[k])==n and all(u in new.images for u in (f[k][:-1] if k=='weapon' else f[k])),(i,k))
            for key in f[k]:
                if key in new.dyed: need(k in ('body','front','back'),(i,k,key))
                if key!=-1: used.add(key)
        need(f['weapon'][-1]==-1,'empty hand')
        for t in range(6):
            for s in (0,1):
                before = new.pose(f,t,s)
                after = new.pose(f,t,s,dye=True)
                need(head(before) in faces[t],('unrecognized head',i,t,s))
                need(head(before)==head(after),('head dyed',i,t,s))
                need(before.getchannel('A').tobytes()==after.getchannel('A').tobytes(),'alpha changed')
                mask = ImageChops.difference(before.convert('RGB'),after.convert('RGB')).getbbox()
                need(mask and mask[1]>=before.getbbox()[1]+49,('empty or spilled dye',i,t,s,mask))
                checks += 1
        rows.append((i,new.pose(f,weapon=4).getbbox()))
    need(set(new.images)==used and len(rows)==290,'unused cells')
    heights = [b[3]-b[1] for i,b in rows if i<24]
    log = [f'PASS 6 RGBA atlas pages, {len(used)} referenced cells, 290 active slots, 26 reserved, identical timing and layer order',
        f'PASS cloth basis {new.basis}; {families} families, {pixels} pixel offsets, all six-tone originals matched, no out-of-bounds or duplicates',
        f'PASS {checks} poses (290 x 6 tones x 2 sleeves): visible Ember Maple dye, unchanged alpha and 49-row hair/face, exact J56 angled or right head per tone',
        f'Unarmed height in native pixels: standing {idle.pose(idle.frames[0],weapon=4).getbbox()[3]-idle.pose(idle.frames[0],weapon=4).getbbox()[1]}, walk {min(heights)}..{max(heights)}']
    write(out/'pixels.txt', ('\n'.join(log)+'\n').encode())
    print('\n'.join(log))


if __name__=='__main__':
    import sys
    inspect(Path(sys.argv[1]).absolute())
