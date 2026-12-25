"""All poses face left. Milliseconds are nominal segment holds; never derive logic from pictures."""
from guardian import *

def pose(x=0,y=0,lean=0,tilt=0,roll=0,lift=0,guard=(-46,-58,0),fist=(40,-37),
         front=(-18,-1),rear=(19,0),eye=1,fin=None):
    return locals()

idle1=pose()
idle2=pose(-3,7,-5,-7,-14,12,(-52,-54,12),(26,-38),(-23,-1),(22,0))
brace=pose(7,11,3,-6,19,0,(-38,-52,9),(76,-52),(-24,-1),(24,0))
rush=pose(-6,9,-11,-12,21,39,(-68,-60,10),(49,-55),(-28,-1),(26,0))
above=pose(4,-6,6,12,-12,22,(-31,-171,86),(14,-60),(-26,-1),(25,0))
impact=pose(-4,20,-9,-21,-22,45,(-62,-49,0),(2,-27),(-30,-1),(25,0))
drawback=pose(8,19,-7,-15,-27,5,(-43,-49,79),(2,-35),(-29,-1),(35,0))
ram=pose(-11,20,-13,-20,-25,45,(-54,-48,90),(-5,-36),(-32,-1),(33,0))
stun=pose(4,23,1,-23,27,12,(-32,-30,90),(37,-15),(-20,-1),(22,0),0)
fall=pose(6,26,11,54,32,35,(-18,-30,90),(60,-15),(-19,-1),(19,0),0,5)

def between(a,b,t):
    def lerp(x,y):
        if x is None or y is None:return x if t<.5 else y
        if isinstance(x,tuple):return tuple(lerp(u,v) for u,v in zip(x,y))
        return round(x+(y-x)*t)
    return {k:lerp(a[k],b[k]) for k in a}

def control():
    panel=Image.new('RGB',(768,896),'#CABCA1')
    for i,key in enumerate([idle1,idle2,stun,brace,above,drawback,rush,impact,ram,fall,
                            between(above,impact,.55),between(idle2,drawback,.6)]):
        img,_=render(phase=2 if i in (1,2,5,8,9,11) else 1,**key)
        panel.paste(img,(i%3*256,i//3*224),img)
        print(i,img.getbbox())
    panel.save(OUT/'study.png')

def lift_pose(a,n):
    gx,gy,ga=a['guard']; fx,fy=a['fist']
    return dict(a, y=a['y']-n, guard=(gx,gy-n,ga),fist=(fx,fy-n),lift=a['lift']+2*n)

def steps(a,b,holds,weights):
    assert len(holds)==len(weights)
    return [(ms,between(a,b,t)) for ms,t in zip(holds,weights)]

def gait(a,speed):
    walking=speed==96
    holds=[100]*8 if walking else [40,40,45,40,40,45]*2
    out=[]
    cycle=sum(holds) if walking else 250
    clock=0
    for i,ms in enumerate(holds):
        # Fixed feet during contact; forward velocity exists only in EnemyBrain.
        def foot(at,side):
            t=at%cycle/cycle
            x=round((t-.25 if t<=.5 else .75-t)*cycle*speed/1000)
            return x+side,-round(max(0,-math.sin(2*math.pi*t))*(11 if walking else 15))
        up=([0,2,4,2] if walking else [0,4,3])[i%(4 if walking else 3)]
        q=lift_pose(a,up)
        fx,fy=q['fist']
        q.update(front=foot(clock,-4),rear=foot(clock+cycle/2,4),
                 fist=(fx+round(7*math.cos(2*math.pi*clock/cycle)),fy))
        out.append((ms,q));clock+=ms
    return out

def actions(phase):
    idle=idle1 if phase==1 else idle2
    flinch=pose(3,1,5,13,17,25,(-38,-61,-9),(43,-41),eye=0)
    broken=pose(4,15,6,13,26,10,(-36,-49,42),(50,-26),(-20,-1),(23,0),0)
    hit=pose(7,5,11,26,30,41,(-40,-64,29),(52,-52),(-20,-1),(23,0),0)
    wake=steps(broken,idle,[120,90,60],[.18,.68,1])
    collapse=[(80,hit)]+steps(hit,broken,[80,110,120],[.31,.77,1])
    yield 'idle',{'loop':[(ms,lift_pose(idle,n)) for ms,n in zip([170,130,100,170,130,100],[0,1,2,3,2,1])]}
    yield 'move',{'loop':gait(idle,96)}
    yield 'hurt',{'flash':steps(flinch,idle,[50,60,90,120],[0,.31,.74,1])}
    yield 'break',{'stagger':collapse+[(240,broken)]+wake}
    yield 'bell',{'stagger':collapse+[(180,lift_pose(broken,n)) for n in (0,2,0,2,1,0)]+[(60,broken)]+wake}
    yield 'death',{'candidate':[(70,hit)]+steps(hit,fall,[80,100,110,240],[.18,.57,.87,1])}
    if phase==2:
        yield 'phase',{'stagger':steps(dict(idle1,fin=0),dict(hit,fin=11),[60,90,120],[.3,.81,1])+[
            (100,dict(broken,fin=17)),(130,dict(broken,fin=35))]+steps(broken,idle2,[90,100,110,100],[.28,.68,1,1])}
        yield 'wall_stun',{'stagger':[(60,dict(ram,eye=0)),(90,dict(hit,guard=(-54,-53,79)))]+
            steps(dict(hit,guard=(-54,-53,79)),stun,[80,110,170],[.36,.8,1])+
            [(150,lift_pose(stun,n)) for n in [2,0,2,0]]+steps(stun,idle,[100,100,90],[.2,.74,1])}
    b=brace if phase==1 else dict(brace,x=3,lean=-3,tilt=-12,lift=12)
    r=rush if phase==1 else dict(rush,y=11,tilt=-17,lift=46)
    stop=dict(r,x=-4,lean=-5,roll=10,front=(-30,-1),rear=(24,0))
    yield 'gate_charge',{
        'warning':steps(idle,b,[100,120,120,180,170],[.17,.46,.82,1,1])+steps(b,r,[80,50],[.2,.52]),
        'active':gait(r,560),
        'recovery':steps(stop,idle,[90,130,180,200,200,150],[0,.09,.23,.53,.9,1])}
    lift=pose(0,5,-3,-3,0,9,(-65,-106,30),(5,-72),(-24,-1),(24,0))
    yield 'gate_slam',{
        'warning':[(60,between(idle,lift,.42)),(70,lift),(60,between(lift,above,.58)),(180,above)]+
            steps(above,impact,[60,50,40],[.05,.35,.74]),
        'active':[(70,impact),(60,dict(impact,tilt=-25,lift=50))],
        'recovery':[(120,dict(impact,lift=24)),(120,dict(impact,lift=4))]+
            steps(impact,idle,[140,170,180,150],[.21,.65,.91,1])}
    if phase==2:
        yield 'gate_wall_charge',{
            'warning':steps(idle,drawback,[90,100,130,140,140],[.15,.47,.87,1,1])+
                steps(drawback,ram,[70,50],[.2,.61]),
            'active':gait(ram,620),
            'recovery':steps(ram,idle,[100,140,140,150,120,70],[0,.15,.46,.71,.93,1])}

if __name__=='__main__':control()
