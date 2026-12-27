"""Add two lazy sword books. Existing stand / X pages are shared, including by the lab."""
from base import NEXT, PREP, ART, load, j56, require, json, sys
from PIL import Image
sys.path.insert(0,str(PREP/'P10'))
import view as p10

ACTOR='swordsman'
HOME_ART=ART/'j51'
LAB=ART/'j56/lab/swordsman/index.json'
WEAPONS=['worn_sword','watchman_blade','tempered_blade','gatebreaker_edge','none']


def inputs():
    anchors={f['key']:f for f in map(json.loads,(NEXT/'J46/anchors.jsonl').read_bytes().splitlines()) if f['key'].startswith('swordsman/')}
    frames={}
    for source,count in [('P08',290),('P09',160),('P10',87),('J53',6),('J47',35)]:
        data=load((NEXT if source[0]=='J' else PREP)/source/'index.json')
        require([w['id'] for w in data['weapons']]==WEAPONS,source)
        rows=[r for r in data['frames'] if source!='J47' or '/X/' in r['key'] and r['ms']<520]
        require(len(rows)==count, source)
        for f in rows:
            k=f['key']; a=anchors[k]; x,y=f.get('sourceOffset',(0,0))
            require(k not in frames,k)
            for g in ('gripMain','gripOff'):
                p=a[g]; require(f[g]==([p[0]+x,p[1]+y] if p else None),(k,g,p,f[g]))
            if 'slot' in f: require(f['slot']==a['slot'],k)
            frames[k]=(source,f)
    require(frames.keys()==anchors.keys() and len(frames)==578,'not all J46 keys covered')
    return frames


def palette(folders):
    p={'maps':{ACTOR:{t:{} for t in j56.TONES}},'masks':{ACTOR:{}}}
    for folder in folders:
        d=load(PREP/folder/'palette.json')
        require([t['id'] for t in d['tones']]==j56.TONES,folder)
        for t,colors in d['maps'][ACTOR].items():
            merged=p['maps'][ACTOR][t]
            for k,v in colors.items(): require(merged.setdefault(k,v)==v,(t,k))
        for name,runs in d['masks'][ACTOR].items():
            require(name.startswith(folder+'/'),name)
            p['masks'][ACTOR][name]=runs
    return p


class Tiles(j56.Tiles):
    def layer(self,folder,name,weapon=False):
        # P09 shares its confirmed transparent weapon with a number of empty sleeves.
        cell=super().layer(folder,name,weapon)
        return [-1]*len(j56.TONES) if not weapon and cell==-1 else cell

    def translated(self,im,offset):
        # Cropping before mirroring keeps J14's far blade wind outside the 256px actor canvas.
        box=im.getchannel('A').getbbox()
        if not box: return -1
        tile=im.crop(box)
        pos=tuple(a+b for a,b in zip(box,tuple(offset)*2))
        key=pos,j56.sha(tile.tobytes())
        if key not in self.ids:
            self.tiles.append((pos,tile))
            self.ids[key]=len(self.tiles)
        return self.ids[key]

    def pose(self,folder,f):
        row=self.frame(folder,f,WEAPONS,False)
        if folder=='P09':
            for prop,light in [('rearByWeapon','back'),('frontByWeapon','front')]:
                ids=[self.layer(folder,f['weapons'][w]['fx'][light],True) for w in WEAPONS]
                if max(ids)>0: row[prop]=ids
        if folder!='P10': return row
        fx=f['fx']; offset=(128-fx['foot'][0],180-fx['foot'][1])
        for prop,part in [('rearFx','back'),('underBlade','front'),('frontFx','overHands')]:
            if fx.get(part): row[prop]=self.translated(p10.png(fx[part]),offset)
        if fx.get('tipLight'):
            row['glints']=[self.translated(p10.sparkle(f,f['weapons'][w]['tip']),offset) for w in WEAPONS[:-1]]+[-1]
        if fx.get('ghost'):
            row['ghosts']=[]
            for sleeve in ('base','sleeve'):
                for w in WEAPONS:
                    actor=p10.person(f,p10.pieces(f,sleeve,w))
                    row['ghosts'].append(self.translated(p10.ghost(actor,fx['ghost']),fx['ghost']['offset']))
        return row


def save(path,data):
    path.write_bytes(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode('utf8'))


def export(project,lab):
    data=inputs()
    j56.NEXT=PREP # only this isolated module; J56 Tiles.layer enforces the input root
    template=(project/ART/'hero/base.png.meta').read_bytes()
    hero=load(project/ART/'hero/poses.json')['frames']
    lab_slots={}
    def pick(clip,i,key,tiles):
        src,f=data[key]
        lab_slots[key]=(clip,i)
        return tiles.pose(src,f)
    for group,folders in [('town',['P08']),('battle',['P09','P10'])]:
        tiles=Tiles(ACTOR,palette(folders)); clips=[]
        if group=='town':
            entries=[{} for _ in range(316)]
            for key,(src,f) in data.items():
                if src=='P08': entries[f['slot']]=pick('town',f['slot'],key,tiles)
            require([i for i,v in enumerate(entries) if not v]==list(range(38,64)),'slot holes')
            clips.append(dict(id='town',frames=entries))
        else:
            for name in ('idle','walk','run','jump','hurt','A','S','D','X'):
                clip='combatIdle' if name=='idle' else name
                keys=[f"swordsman/hero/{name}/{p['ms']:g}" for p in hero if p['clip']==name]
                if name=='X':
                    for i,k in enumerate(keys): lab_slots[k]=(clip,i)
                    continue
                clips.append(dict(id=clip,frames=[pick(clip,i,k,tiles) for i,k in enumerate(keys)]))
            cut=[f'swordsman/cut/{c}/{i}' for c in (1,2,3) for i in range(8)]
            clips.append(dict(id='cut',frames=[pick('cut',i,k,tiles) for i,k in enumerate(cut)]))
            skills=[]
            for m in load(project/ART/'j14/motions.json')['clips']:
                require(m['start']==len(skills),m)
                for ms in m['ms']:
                    k=f"swordsman/j14/{m['skill']}/{m['segment']}/{ms}"
                    require(data[k][1]['slot']==len(skills),k)
                    skills.append(pick('j14',len(skills),k,tiles))
            require(len(skills)==63,'J14')
            clips.append(dict(id='j14',frames=skills))
        dest=project/HOME_ART/group
        dest.mkdir(parents=True)
        pages,cells=tiles.write(dest,template)
        save(dest/'index.json',dict(actor=ACTOR,tones=j56.TONES,weapons=WEAPONS,pages=pages,cells=cells,clips=clips))
        print(group,len(cells),'cells',len(pages),'pages',sum(p['w']*p['h']*4 for p in pages),'RGBA bytes',flush=True)
    for p in [project/HOME_ART,*(project/HOME_ART).rglob('*')]:
        if p.suffix!='.meta': j56.metadata(p,project)
    require(len(lab_slots)==572,'coverage')
    if lab:
        doc=load(project/LAB)
        for c in doc['clips']:
            for i,r in enumerate(c['frames']):
                k=r['key']
                if k=='swordsman/hero/X/520': continue # manual exit pose; not part of the runtime clock
                route,slot=lab_slots.pop(k)
                src,f=data[k]
                row=dict(key=k,ms=r['ms'],route=route,slot=slot,behind=f['weaponBehind'],
                         grip=f['gripMain'],off=f['gripOff'],inspect=r.get('inspect',False) or k in
                         ('swordsman/cut/2/2','swordsman/cut/2/6','swordsman/cut/2/7'))
                if route=='cut':
                    row['ms']=f['ms']; c['duration']=(f['crossingLength']-1)*1000/120
                if route=='j14': require(row['ms']==f['actionMs'],k)
                c['frames'][i]=row
        require(not lab_slots,'Incomplete development index')
        save(project/LAB,doc)
