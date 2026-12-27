"""Append P11/P12 cells, retaining J48's original motion/bridge slots and J54's mirror."""
import io
import json
import xml.etree.ElementTree as ET
import zipfile
from PIL import Image
from stage import HERE, NEXT, PREP, LIVE, LAB, ART, RT, module, require

j56 = module(NEXT/'J56/apply.py')
j56.NEXT = PREP  # Private module instance: Tiles.layer resolves only P11/12 here.
read = j56.read
ACTOR = 'summoner'
CODE = RT/'Features/j52'
BOOK = ART/'j52/summoner'
DIRS = ('right','left')
LABELS = {
    'basic-cast':'手击', 'rally-hold':'合击蓄势', 'rally-cast':'合击',
    'ember-summon':'火狐结契', 'ember-hold':'火狐蓄势', 'ember-renew':'火狐续约', 'ember-pursuit':'追令',
    'mist-cast_and_summon':'铃鸮结契截令', 'mist-hold':'铃鸮蓄势', 'mist-renew':'铃鸮续约', 'mist-intercept':'截令',
    'stone-summon':'矿甲犰结契', 'stone-hold':'矿甲犰蓄势', 'stone-renew':'矿甲犰续约', 'stone-bash':'冲撞',
    'ward-cast':'护阵', 'guard-success':'格挡', 'guard-perfect':'精拦', 'jump-normal':'跳跃', 'jump-wind':'借风大跳',
    'blink-cast':'星隙移', 'hurt-ground':'受击', 'hurt-air':'空中受击', 'down-defeated':'倒地',
    'drive-cast':'齐驱', 'recall-cast':'回哨', 'feather-cast':'落羽', 'shelter-cast':'镇场'}

# J25 choreography. Keys are P11 hand signals; never take a pet hit as an order.
# Forward sweep, gathering fist, rising wing then strike at 36, low seal then a guard.
CHOICES = {
    'drive-cast': [(0,'ember-pursuit',0),(4,'ember-pursuit',2),(10,'ember-pursuit',3),
                   (16,'ember-pursuit',4),(22,'ember-summon',1),(30,'ember-summon',0),
                   (39,'ember-pursuit',6),(51,'ember-pursuit',7)],
    'recall-cast': [(0,'ember-summon',3),(6,'ember-renew',2),(12,'ember-renew',3),
                    (18,'ember-renew',4),(24,'rally-hold',4),(35,'rally-hold',3),
                    (42,'rally-hold',1),(50,'rally-hold',0)],
    'feather-cast': [(0,'mist-hold',3),(6,'mist-hold',4),(12,'mist-cast_and_summon',0),
                     (18,'mist-cast_and_summon',2),(28,'mist-intercept',1),(33,'mist-intercept',3),
                     (36,'mist-intercept',4),(42,'mist-intercept',5),(48,'mist-intercept',6),(54,'mist-intercept',7)],
    'shelter-cast': [(0,'stone-summon',0),(6,'stone-summon',2),(12,'stone-summon',3),
                     (19,'stone-renew',2),(25,'stone-renew',4),(32,'ward-cast',0),
                     (39,'ward-cast',2),(47,'ward-cast',10),(54,'ward-cast',11)]}


def clips():
    rows={}
    for pack,n in [('P11',256),('P12',120)]:
        source=read(PREP/pack/'index.json')
        require((source['width'],source['height'],source['ppu'],source['ticksPerSecond'])==(256,192,32,120)
                and source['ground']==[128,179.5] and source['pivot']==[128,192],pack)
        frames={f['key']:f for f in source['frames']}
        require(len(frames)==n,pack)
        for name,c in source['clips'].items():
            ordered=[frames[k] for k in c['frames']]
            end=0
            for f in ordered:
                require(f['clip']==name and f['tick']==end and f['side']==c['side'] and not f['dx']
                        and not f.get('dy',0) and f['gripOff'] is None,f['id'])
                end+=f['durationTicks']
            require(end==c['ticks'],name)
            rows[name]=pack,end,ordered
    for action,score in CHOICES.items():
        for side in DIRS:
            ordered=[]
            for t,source,i in score:
                original=rows[source+'-'+side][2][i]
                ordered.append(dict(original,tick=t,ms=t*1000/120))
            rows[action+'-'+side]='P11',60,ordered
    for action in LABELS:
        pair=[rows[action+'-'+d] for d in DIRS]
        require(len({(p,t,tuple(f['tick'] for f in frames)) for p,t,frames in pair})==1,action)
    return rows


def boots(side,i):
    path=NEXT/f'J38/frames/run-{side}/{i:02}/source.ora'
    with zipfile.ZipFile(path) as z:
        data=ET.fromstring(z.read('stack.xml'))
        image=Image.new('RGBA',(256,192))
        for part in ('farBoot','nearBoot'):
            layer,=[item for item in data.iter('layer') if item.get('name')=='LowerBody / '+part]
            image.alpha_composite(Image.open(io.BytesIO(z.read(layer.get('src')))).convert('RGBA'))
        return image


class Actions(j56.Tiles):
    def __init__(self,weapons):
        palette=read(NEXT/'J55/palette.json')
        for pack in ('P11','P12'):
            extra=read(PREP/pack/'palette.json')
            require(extra['maps'][ACTOR]==palette['maps'][ACTOR],pack)
            palette['masks'][ACTOR].update(extra['masks'][ACTOR])
        super().__init__(ACTOR,palette)
        self.weapons=weapons
        self.parts=read(PREP/'P11/parts.json')['pieces']
        self.parts_page=Image.open(PREP/'P11/parts.png').convert('RGBA')
        self.shoes={d:[self.tile(boots(d,i)) for i in range(8)] for d in DIRS}

    def gait(self,f,row):
        # Replace only the two boot pieces below the skirt. The new Body is the lower pair,
        # Back the uninterrupted original upper. Retain the actual front hand and staff depth.
        image=Image.new('RGBA',(256,192))
        for i in f['stack']:
            p=self.parts[i]
            if p['name']=='focus': break
            if p['name'] in ('farBoot','nearBoot'): continue
            x,y,w,h=p['rect']
            image.alpha_composite(self.parts_page.crop((x,y,x+w,y+h)),tuple(p['xy']))
        mask=self.masks['P11/'+f['body']]
        upper=[]
        for mapping in self.maps:
            tinted=image.copy()
            pixels=tinted.load()
            for start,n in zip(mask[::2],mask[1::2]):
                for i in range(start,start+n):
                    at=i%256,i//256
                    c=pixels[at]
                    require(c[3]==255,f['key'])
                    pixels[at]=mapping.get(c[:3],c[:3])+(255,)
            upper.append(self.tile(tinted))
        return [dict(row,body=[b]*6,back=upper) for b in self.shoes[DIRS[f['side']<0]]]

    def art(self,pack,f):
        if f.get('visible',True):
            return self.frame(pack,f,self.weapons,False)
        # Deliberate absence, not a missing cell. The game conceals the entire group.
        require(all(self.layer(pack,p,True)==-1 for p in
                    (f['body'],f['hands'],*(w['image'] for w in f['weapons'].values()))),f['key'])
        return dict(ms=f['ms'],weapon=[-1]*5,body=[-1]*6,hands=[-1]*6,front=[-1]*6,back=[-1]*6,behind=False)


def build(project,lab):
    source=clips()
    index=read(project/LIVE/'index.json')
    tiles=Actions(index['weapons'])
    poses=[]
    gait=[]
    lab_clips=[]
    table=[]
    ids={}
    for name,label in LABELS.items():
        first=len(poses)
        for d,tag in zip(DIRS,('右','左')):
            pack,ticks,frames=source[name+'-'+d]
            debug=[]
            for i,f in enumerate(frames):
                if f['key'] not in ids:
                    ids[f['key']]=len(poses)
                    row=tiles.art(pack,f)
                    poses.append(row)
                    if pack=='P11': gait.extend(tiles.gait(f,row))
                visible=f.get('effect',{}).get('attachedVisible',True)
                debug.append(dict(summonCell=ids[f['key']]+1,key=f['key'],ms=f['ms'],
                                  grip=f['gripMain'] if visible else None,inspect=not visible))
            lab_clips.append(j56.clip(label+' · '+tag,debug,ticks*1000/120))
        slots=[ids[f['key']] for f in source[name+'-right'][2]]
        left=[ids[f['key']] for f in source[name+'-left'][2]]
        table.append(f'        internal static readonly Signal {field(name)} = new Signal("{name}", {ticks},\n'
                     f'            {array([f["tick"] for f in frames])}, {array(slots)}, {array(left)});')
    require(len(poses)==376 and len(gait)==256*8 and len(lab_clips)==56,'Incorrect timeline')
    (project/CODE/'SignalTable.cs').write_bytes(('// Generated by J52/pack.py from P11/12 and J25 timing.\n'
        'namespace DnfPixel.Adventure\n{\n    internal sealed partial class Signal\n    {\n'+
        '\n'.join(table)+'\n    }\n}\n').encode())
    raw=[dict(id='action',frames=poses),dict(id='stride',frames=gait)]
    dst=project/BOOK
    dst.mkdir(parents=True)
    pages,cells=tiles.write(dst,(project/LIVE/'page0.png.meta').read_bytes())
    for meta in dst.glob('*.png.meta'):
        data=meta.read_bytes()
        guid=j56.sha(('J52/'+meta.relative_to(project).as_posix()).encode())[:32].encode()
        meta.write_bytes(data.replace(data.split(b'guid: ')[1][:32],guid,1))
    book=dict(actor=ACTOR,tones=index['tones'],weapons=index['weapons'],pages=pages,cells=cells,clips=raw)
    (dst/'index.json').write_bytes(json.dumps(book,separators=(',',':')).encode())
    for path in (dst.parent,dst,dst/'index.json'): j56.metadata(path,project)
    if lab:
        path=project/LAB/'index.json'
        debug=read(path)
        require(debug['weapons']==index['weapons'] and len(debug['clips'])==14,path)
        debug['clips'].extend(lab_clips)
        path.write_bytes(json.dumps(debug,ensure_ascii=False,separators=(',',':')).encode())
    print(BOOK,len(pages),'pages',len(cells),'cells',len(lab_clips) if lab else 0,'lab additions',flush=True)


def field(name): return ''.join(w.title() for w in name.replace('_','-').split('-'))
def array(values): return 'new[]{'+','.join(map(str,values))+'}'
