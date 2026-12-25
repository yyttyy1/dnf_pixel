"""Compile original art + local candidate traces into a file:// replay. No runtime file I/O."""
from pathlib import Path
from collections import defaultdict
from functools import lru_cache
import json, csv, math, hashlib, struct, io, base64
from PIL import Image, ImageDraw, ImageFont

D=Path(__file__).resolve().parent.parent
P=D.parent
ROOT=D.parents[3]
E1,E2,E3,F3=[P/x for x in ('E1/edge-v02','E2','E3','F3')]
S=F3/'sync-v03'
T=ROOT/'.agents/plans/m4/enemy-turns'
used=set()
def read(f):used.add(f);return f.read_text('utf-8-sig')
def js(f):return json.loads(read(f))
def table(f):return list(csv.DictReader(read(f).splitlines()))
def stringify(v,pretty=False):return json.dumps(v,ensure_ascii=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))
def save(f,v): (D/f).write_text(stringify(v,True)+'\n',encoding='utf-8')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def f32(n):return struct.unpack('f',struct.pack('f',n))[0]
step=f32(1000/120)
def ticks(ms):
    t=i=0
    while t<ms:t=f32(t+step);i+=1
    return i

W,R,G,A,H='watcher_charge','thrower_stone','gate_charge','gate_slam','gate_wall_charge'
orders=[W,R,G,A,H]
config={r['Id']:r for r in table(ROOT/'Config/EnemyAttack.csv')}
units={r['Id']:r for r in table(ROOT/'Config/Enemy.csv')}
nodes=table(ROOT/'.agents/plans/m4/chapter-encounters/chapter1-encounters.csv')
clips=js(D/'atlas.json')['clips']; original=js(F3/'manifest.json'); alerts=original['clips']; attacks=original['attacks']
boss=js(E3/'timeline.json')['clips'];watch=js(E1/'frames.json')['clips'];stone=defaultdict(list)
signs=js(E2/'overlap-v02/signs.json')['clips']
for f in table(E2/'timing.csv'):stone[f['clip']].append(f)
traces={(r['scenario'],r['enemy'],r['tick']):r for r in js(S/'samples.json')}
events={(r['case'],r['enemy'],int(r['tick'])):r['tickEvents'] for r in table(T/'after.csv')}
sync=js(S/'mapping.json');pair=js(E2/'overlap-v02/frames.json')
used.update(ROOT/'Assets/Scripts/Combat'/f for f in ['BattleSimulation.cs','EnemyBrain.cs','CombatActor.cs'])
for k in orders:
    a=attacks[k];r=config[k];s=sync['attacks'][k]
    assert [a['warning'],a['active'],a['recovery']]==s['nominalMs']==[int(r[q+'Ms']) for q in ['Warning','Active','Recovery']]
    assert a['bounds']==s['bounds'] and a['travel']==int(r['Speed'])*a['active']/1000 and a['radius']==int(units[a['enemy']]['Radius'])
    assert a['breakable']==bool(int(r['Interruptible']))
    if k in (G,A,H):
        for p in ([2] if k==H else [1,2]):
            frames=boss[f'p{p}_{k}']; assert sum(int(f['hold_ms']) for f in frames)==sum(s['nominalMs'])
assert [(e['tick'],e['detail']) for e in sync['bell']]==[('520',A),('313',G)]
assert [(r['tick'],r['hp']) for r in pair if r['id'].startswith(('24-','25-'))]==[(92,100),(93,78)]

@lru_cache(None)
def image(f):
    used.add(f)
    with Image.open(f) as pic:return pic.convert('RGBA')

@lru_cache(None)
def frame(f,area=None,trim=0):
    pic=image(f)
    if area:
        x,y,w,h=area;pic=pic.crop((x,y,x+w,y+h))
    if trim:
        w,h=pic.size;part=pic.crop((0,0,w-trim,h));part.paste(pic.crop((w-22,0,w,h)),(w-trim-22,0));pic=part
    return pic

sprites=[]; keys=[]
@lru_cache(None)
def sprite(f,area=None,trim=0):
    pic=frame(f,area,trim);sprites.append(pic);keys.append(f.stem);return len(sprites)-1

def pick(rows,t,field='start_ms'):
    return next((r for r in rows if int(r[field])+int(r['hold_ms'])>t),rows[-1])

def tracks(k,who,x,y,px,py,p=1,case=None,at=0,stop=None,end=None,mode='hit',start=0,mark=''):
    a=attacks[k];w,b,r=[a[q] for q in ['warning','active','recovery']];nt=ticks(w);na=ticks(b)
    d=-1 if x>px else 1;tx,ty=(px,py) if k==R else (x,y);seen=None;records=[];history={};br=None
    if k==H:p=2
    for i in range(460):
        raw=traces.get((case,who,at+i)) if case and at+i<=end else None
        if raw:
            state=raw['state'];ms=raw['ms'];ex=raw['ex'];x=ex if i==0 else x;y=raw['ey'];d=raw['dir'];px,py=raw['px'],raw['py']
            if k in (R,A):tx,ty=raw['tx'],raw['ty']
            if state=='Approaching':break
            ev=events.get((case,who,at+i),'')
            if 'WallStunned:' in ev:br='wall_stun'
            if 'Interrupted:' in ev:br='break'
            if 'EnteredPhase:' in ev:br='phase';p=2
            if 'PlayerHurt:' in ev:seen='hurt'
            if state=='Staggered':assert br,(case,i,ev)
            if state=='Recovering':assert br is None
        elif case:
            ms+=step
            if state=='Attacking' and ms>=b:state='Recovering';ms=0
        else:
            ex=x+d*int(config[k]['Speed'])*min(.5,max(0,(i-nt)/120))
            if stop and i>=stop[0]:
                br=stop[1];state='Staggered';ms=(i-stop[0])*step;ex=records[-1]['ex']
            elif i<nt:state='Warning';ms=i*step
            elif i<nt+na:state='Attacking';ms=(i-nt)*step
            else:state='Recovering';ms=(i-nt-na)*step
            if mode=='evade':py=min(y+67,py+1.4)
            if not br and not seen and i>nt:
                hit=(k==R and i==nt+1 and abs(px-tx)<=53 and abs(py-ty)<=40) or (k==A and i==nt+1 and ((px-tx)/87)**2+((py-ty)/47)**2<=1) or (a['travel'] and state=='Attacking' and abs(ex-px)<=a['radius'] and abs(py-y)<=a['bounds'][3])
                if hit and mode in ('hit','guard'):
                    seen='hurt' if mode=='hit' else 'guard'
                    if seen=='hurt':px+=d*34
        if state=='Recovering' and ms>=r:break
        if br and ms>=dict(wall_stun=1400,phase=900,bell=1800,**{'break':1100 if k==W else 900})[br]:break
        prev=records[-1] if records else None
        if prev and prev['state']=='Attacking' and not br and k in (R,A) and 'impact' not in history:history['impact']=0
        if seen and seen not in history:history[seen]=0
        if prev:
            for key in prev['ages']:history[key]+=max(0,ms-prev['ms']) if prev['state']==state else step
        if br:history.clear()
        records.append(dict(k=k,who=who,ex=ex,y=y,x=x,px=px,py=py,d=d,tx=tx,ty=ty,ms=ms,state=state,br=br,p=p,mark=mark,ages=history.copy(),tick=at+i if raw else 0))
    assert len(records)<460
    return [None]*start+records

def real(k,case,at,end,p=1):
    who={W:'watcher-1',R:'thrower-2'}.get(k,'gatekeeper-1')
    assert traces[case,who,at]['attack']==k
    return tracks(k,who,0,0,0,0,p,case,at,end=end)

def mock(k,x,px,y=500,py=500,**kwargs):return tracks(k,kwargs.get('mark') or k,x,y,px,py,**kwargs)

names=['盔火冲锋','青瓷投石','竖盾冲锋','镇门砸击','裂盾撞墙','双石同靶','山道混编']
tips=['起手锁横线，纵深移出 ±38。贴身 S 可断，停步后有 1,100 ms 反击。',
      '起手锁脚点，450 ms 离手。移出 ±53 × ±40 矩形；近身 S 能消掉在途石。',
      '竖盾两股铜流，躲开 ±41。S 只在预警时有效，撞墙也不会晕。',
      '锁首领脚下，半轴 87 / 47。整盾抗 S，离圈或正面 D；钟路可用一次 Z。',
      '二阶段横盾三股赤帛。锁向后移出 ±43，贴墙诱撞可换 1,400 ms 硬直。',
      '空菱与双折角各认一只。两石同点同刻，靶框只画一份，受击只亮一次。',
      '横线与石靶分别锁定。先离开靶点，再上下错开冲锋；打断一只不撤另一只。']
cases=[]
def add(group,title,story,*cast):cases.append((group,title,story,cast))
add(0,'纵深避开','watcher · #170–400',real(W,'watcher',170,400))
add(0,'命中','',mock(W,658,453))
add(0,'S 打断','',mock(W,638,554,stop=(88,'break')))
add(1,'移出落点','throwers · #1–136，单只',real(R,'throwers',1,136))
add(1,'命中','',mock(R,755,397))
add(1,'飞行中断','',mock(R,690,432,stop=(75,'break')))
add(2,'竖盾落空','near · #213–518',real(G,'near',213,518))
add(2,'二阶段命中','phases · #1314–1662',real(G,'phases',1314,1662,2))
add(2,'S 打断','phases · #519–750',real(G,'phases',519,750))
add(2,'半血换相','phases · #1150–1313',real(G,'phases',1150,1313))
add(2,'生效敲钟','',mock(G,668,450,stop=(100,'bell')))
add(3,'命中','near · #519–700',real(A,'near',519,700))
add(3,'二阶段命中','phases · #1663–1922',real(A,'phases',1663,1922,2))
add(3,'Z 敲钟','',mock(A,644,570,stop=(48,'bell')))
add(3,'正面格挡','',mock(A,644,569,mode='guard'))
add(4,'诱撞','phases · #1923–2120',real(H,'phases',1923,2120,2))
add(4,'未撞墙','',mock(H,740,500))
add(4,'S 打断','',mock(H,376,294,stop=(74,'break')))
