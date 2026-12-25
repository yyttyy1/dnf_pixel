"""F3: bind the five original warning sprites to real 120 Hz candidate snapshots."""
from pathlib import Path
from functools import lru_cache
from collections import Counter,defaultdict
import csv,hashlib,json,math,os,subprocess
from PIL import Image,ImageDraw,ImageFont,ImageOps
D=Path(__file__).resolve().parent
F=D.parent
ART=F.parent
ROOT=D.parents[4]
T=ROOT/'.agents/plans/m4/enemy-turns'
if not __debug__: raise RuntimeError('Checks require assertions enabled')

def read(path): return path.read_text(encoding='utf-8-sig')
def js(path): return json.loads(read(path))
def write(path,obj): path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def table(path): return list(csv.DictReader(read(path).splitlines()))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
manifest=js(F/'manifest.json')
clips=manifest['clips']
attacks=manifest['attacks']
config={r['Id']:r for r in table(ROOT/'Config/EnemyAttack.csv')}
enemies={r['Id']:r for r in table(ROOT/'Config/Enemy.csv')}
assert set(attacks)==set(config) and len(attacks)==5
used={F/'manifest.json',ROOT/'Config/EnemyAttack.csv',ROOT/'Config/Enemy.csv',ROOT/'Assets/Data/CombatConfig.json',T/'after.csv',T/'after-bell.csv',T/'EnemyTurnsTests.cs',T/'BellTurnsTests.cs',T/'edit/Assets/Scripts/Combat/EnemyBrain.cs'}
for area in ['Combat','World','Progression']:
    used.update(p for p in (ROOT/'Assets/Scripts'/area).glob('*.cs') if p.name!='EnemyBrain.cs')

@lru_cache(None)
def load(p):
    used.add(p)
    with Image.open(p) as image: return image.convert('RGBA')

@lru_cache(None)
def grab(name,index):
    c=clips[name]; f=c['frames'][index]['frame']
    x,y,w,h=f.values()
    return load(F/c['image']).crop((x,y,x+w,y+h))


def paint(surface,name,index,x,y,left=False):
    sprite=grab(name,index)
    ox,oy=clips[name]['origin']
    if name in attacks and attacks[name]['travel']:
        data=attacks[name]
        distance=max(0,round((x-68 if left else 1126-x)-data['radius']))
        trim=max(0,data['travel']-distance)
        if trim:
            edge=sprite.width-22
            tile=sprite.crop((0,0,sprite.width-trim,sprite.height))
            tile.paste(sprite.crop((edge,0,sprite.width,sprite.height)),(edge-trim,0))
            sprite=tile
    if left: sprite=ImageOps.mirror(sprite);ox=sprite.width-ox
    surface.alpha_composite(sprite,(round(x)-ox,round(y)-oy))


def placement(snap):
    if snap['state']!='Warning' or not snap['attack']: return None
    name=snap['attack'];cfg=config[name]
    x,y=(snap['ex'],snap['axis']) if cfg['Shape']=='line' else (snap['tx'],snap['ty'])
    k=min(len(clips[name]['frames'])-1,int(snap['progress']*len(clips[name]['frames'])))
    return name,k,x,y,snap['dir']<0


def geometry():
    mapping={}; checks=0
    for name,a in attacks.items():
        c=config[name];radius=int(enemies[c['EnemyId']]['Radius'])
        times=[int(c[key+'Ms']) for key in ('Warning','Active','Recovery')]
        assert times==[a['warning'],a['active'],a['recovery']]
        travel=int(c['Speed'])*times[1]//1000 if c['Shape']=='line' else 0
        halfX=int(c['RangeX'])//2; halfY=int(c['RangeDepth'])//2
        if travel:
            assert a['radius']==radius and travel==a['travel']
            x1,x2,dy=-radius,travel+radius,halfY+12
        elif name=='thrower_stone': x1,x2,dy=-halfX-10,halfX+10,halfY+8
        else: x1,x2,dy=-halfX-12,halfX+12,halfY+10
        assert a['bounds']==[x1,-dy,x2,dy],name
        mapping[name]=dict(nominalMs=times,origin=a['origin'],bounds=a['bounds'],travel=travel,interruptible=bool(int(c['Interruptible'])),shape='sweep' if travel else 'ellipse' if name=='gate_slam' else 'rectangle',sheet=clips[name]['image'],frames=len(clips[name]['frames']))
        for k in range(len(clips[name]['frames'])):
            for distance in ([0,1,15,16,24,travel-1,travel,travel+50] if travel else [0]):
                x=1126-radius-distance if travel else 597
                sheet=Image.new('RGBA',(1194,138));paint(sheet,name,k,x,69)
                left=Image.new('RGBA',sheet.size);paint(left,name,k,1194-x,69,True)
                assert ImageOps.mirror(sheet).tobytes()==left.tobytes()
                assert sheet.getchannel('A').getbbox()==(x+x1,69-dy,x+(min(distance,travel)+radius if travel else x2),69+dy),(name,k,distance,sheet.getchannel('A').getbbox())
                checks+=2
    return mapping,checks


def traces(rows):
    by=defaultdict(dict); groups=defaultdict(list)
    for s in rows:
        tag=(s['scenario'],s['enemy'])
        by[tag][s['tick']]=s
        if s['state']=='Warning': groups[(*tag,s['seq'])].append(s)
        else: assert placement(s) is None
    events=table(T/'after.csv')
    start={(e['case'],e['enemy'],int(e['sequence'])):int(e['tick']) for e in events if 'EnemyWarning:'+e['enemy']+':' in e['tickEvents']}
    assert len(start)==23 and set(groups)==set(start),(len(start),len(groups))
    spans=[];held=0
    for tag,v in groups.items():
        s=v[0]; name=s['attack']; cfg=config[name]; a=attacks[name]
        assert s['tick']==start[tag] and s['progress']==0
        assert s['dir']==s['facing'] and s['dir'] in (-1,1)
        if name=='thrower_stone': assert (s['tx'],s['ty'])==(s['px'],s['py'])
        if name=='gate_slam': assert (s['tx'],s['ty'])==(s['ex'],s['ey'])
        last=-1
        for item in v:
            loc=placement(item)
            assert loc and loc[2:]==placement(s)[2:] and item['dir']==s['dir'] and item['facing']==s['dir']
            assert item['canBreak']==bool(int(cfg['Interruptible']))
            assert last<=item['ms'] and abs(item['progress']-item['ms']/a['warning'])<0.00001
            held+=int(last==item['ms']);last=item['ms']
        following=by[tag[:2]].get(v[-1]['tick']+1)
        if following: assert placement(following) is None
        spans.append(dict(case=tag[0],enemy=tag[1],seq=tag[2],attack=name,startTick=s['tick'],offTick=following['tick'] if following else None,reason=following['state'] if following else 'sampleEnd',facing=s['dir'],anchor=list(placement(s)[2:4]),samples=len(v)))
    assert set(v['attack'] for v in spans)==set(attacks)
    for onset,off in [(519,601),(1150,1183)]:
        assert any(x['case']=='phases' and x['startTick']==onset and x['offTick']==off and x['reason']=='Staggered' for x in spans)
    assert any(x['case']=='near' and x['startTick']==519 and x['offTick']==582 and x['attack']=='gate_slam' for x in spans)
    cross=by['cross','gatekeeper-1'][617];assert cross['px']>cross['ex'] and cross['dir']==-1
    assert by['phases','gatekeeper-1'][2065]['state']=='Staggered'
    bell=[r for r in table(T/'after-bell.csv') if r['event']=='Interrupted']
    assert [(r['detail'],r['source'],int(r['tick']),r['state']) for r in bell]==[('gate_slam','world.bell',520,'Staggered'),('gate_charge','world.bell',313,'Staggered')]
    return by,spans,held,bell


def render(by):
    panels=[('watcher','watcher-1',170,'巡山冲撞'),('throwers','thrower-2',1,'抛石锁点'),('cross','gatekeeper-1',519,'绕背锁向'),('near','gatekeeper-1',519,'整盾砸击'),('phases','gatekeeper-1',1923,'撞墙冲锋'),('phases','gatekeeper-1',519,'破势中断')]
    font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',15)
    art=[load(ART/'S1/preview/battle_mountain.png'),load(ART/'S1/preview/battle_mountain_pair.png'),load(ART/'S2/preview/available.png')]
    movie=[];clock=[];path=D/'native.apng'
    for dt in range(0,150,3):
        sheet=Image.new('RGB',(904,540),'#17192b')
        for j,(scenario,enemy,at,label) in enumerate(panels):
            track=by[scenario,enemy]; base=track[at];s=track[min(max(track),at+dt)]
            name,_,x,y,_=placement(base)
            center=x-min(140,x-226) if attacks[name]['travel'] else x
            left=max(0,min(748,round(center)-223));top=round(y)-64
            screen=art[min(j,2)].copy(); data=placement(s)
            if data:
                paint(screen,*data)
                if name=='gate_wall_charge':paint(screen,'wall_target',0,68,y,True)
            box=screen.crop((left,top,left+446,top+142))
            panel=Image.new('RGBA',(446,174),'#28263e');panel.paste(box,(0,32))
            draw=ImageDraw.Draw(panel);state='预警' if data else {'Attacking':'生效','Staggered':'中断 / 硬直','Recovering':'恢复'}.get(s['state'],'结束')
            draw.text((10,5),label,font=font,fill='#ffdd91')
            draw.text((303,5),str(s['tick'])+'  ·  '+state,font=font,fill='#ffefcf')
            if data:
                paint(panel,'break_window' if s['canBreak'] else 'armor',0,111,16)
                draw.rectangle((140,14,280,17),fill='#45394d')
                draw.rectangle((140,14,140+round(140*s['progress']),17),fill='#fec069')
            px=round(s['px'])-left;py=32+round(s['py'])-top
            if 7<px<439 and 38<py<168:
                for width,color in [(5,'#212438'),(2,'#c4ffff')]:
                    draw.line((px-5,py,px+5,py),fill=color,width=width);draw.line((px,py-5,px,py+5),fill=color,width=width)
            sheet.paste(panel,(4+j%2*450,4+j//2*178))
        if dt==45: sheet.save(D/'contacts.png')
        if dt==84: sheet.save(D/'cancel.png')
        if movie and sheet.tobytes()==movie[-1].tobytes(): clock[-1]+=25
        else:movie.append(sheet);clock.append(25)
    movie[0].save(path,save_all=True,append_images=movie[1:],duration=clock,loop=0,disposal=0,blend=0)
    with Image.open(path) as im:
        assert im.n_frames==len(movie) and sum(clock)==1250
        for i,still in enumerate(movie):
            im.seek(i);assert im.convert('RGB').tobytes()==still.tobytes() and im.info['duration']==clock[i]
    return dict(frames=len(clock),durationMs=sum(clock),sha256=sha(path))


def main():
    subprocess.run(['pwsh','-NoProfile','-File',str(D/'replay.ps1')],cwd=D,check=True,env=dict(os.environ,TMP=str(D),TEMP=str(D),TMPDIR=str(D)))
    samplePath=D/'samples.json'; rows=js(samplePath)
    mapping,count=geometry(); by,spans,held,bell=traces(rows)
    write(D/'mapping.json',dict(clockHz=120,attacks=mapping,windows=spans,bell=bell))
    movie=render(by)
    stats=dict(samples=len(rows),warningSamples=sum(s['samples'] for s in spans),windows=len(spans),ends=dict(Counter(s['reason'] for s in spans)),frozen=held,geometry=count,bellCancels=len(bell),movie=movie)
    print(stats,flush=True)
    write(D/'audit.json',dict(stats=stats,inputs={p.relative_to(ROOT).as_posix():sha(p) for p in sorted(used)},output={p.name:sha(p) for p in [D/'contacts.png',D/'cancel.png',D/'mapping.json',samplePath]}))
    progress=f"""# F3 · 五招预警同步 v03

[原速](native.apng) · [锁定](contacts.png) · [打断后](cancel.png) · [逐次时刻与锁定坐标](mapping.json) · [校验记录](audit.json) · [逐刻输入](samples.json)

在项目根运行 `python -B .agents/art/production-v1/F3/sync-v03/sync.py`，需要现有 pwsh、Python/Pillow 和系统微软雅黑。只写本目录。把 enemy-turns 候选 EnemyBrain 与现有战斗、世界、成长源码、两组测试一起编译，测试副本仅新增记录钩子。两份回放逐字对齐上游 after.csv 与 after-bell.csv（忽略换行格式）。候选有轮次推进与预警回调，原工程未接该修正。

- {len(rows)} 个敌人快照，{len(spans)} 次预警共 {stats['warningSamples']} 个预警快照；{held} 次相邻冻结。结束分布 {stats['ends']}，sampleEnd 表示采样先结束，不能当作取消。按 120 Hz 后状态取 WarningProgress，不用绝对时钟推算；仅 Warning && CurrentAttack 激活地标与裂盾/整盾。镜像按图宽减锚点，线按 ChargeAxisY 与锁向截墙，石靶与砸击按 TargetX/Y。五招时长、半径和判定外框对表，{count} 个双向位置复验。厚度与范围沿用 F3 原图，像素中心误差及实机图层仍需接入时验证。
- near 第 519 刻预警、第 582 刻生效，伤害另算；cross 已绕背但箭头仍向左。phases 第 601 刻破势、第 1183 刻换相均撤标；撞墙第 2065 刻硬直。钟路第 520、313 刻分别中止预警和生效，桥路无铃。预警撤销不会自行派发命中反馈。
- 原速六格按行是巡山、抛石、绕背、砸击、撞墙、破势取消。各自从真实预警首刻开始，每三刻 25 ms 取样，共 1250 ms，角标为本组战斗刻；青十字仅标格内玩家脚点，图标放在检查条。取 S1/S2 原图作为统一底图，专看危险区，不模拟人物、飞石或近墙硬直特效；旧版全场景预览见 [v02](../v02/progress.md)。原速 APNG 逐帧像素与时长回读通过。未接 Unity、未改其他包、未提交。"""
    (D/'progress.md').write_text(progress+'\n',encoding='utf-8');assert read(D/'progress.md').strip()==progress.strip()

if __name__=='__main__':main()
