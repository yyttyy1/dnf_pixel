"""Display-only H4 sampler. Input and planted sole centers are in screen-world px, Y down.
The projected support plane is virtual: see README. No character movement is emitted.
"""
import csv, json, math
from pathlib import Path
from itertools import groupby

HERE = Path(__file__).resolve().parent
HALF = 220.0
PITCH = .085 / math.hypot(1, .085)
SIDES = ('R', 'L')
SIGN = {'R':1, 'L':-1}
OTHER = {'R':'L', 'L':'R'}
IDLE = {'R':(-9.5, 5.5*PITCH), 'L':(11.3, -5.5*PITCH)}
STEP_MS = 110.  # four short transfers over a 440 ms upper-body cycle
SETTLE = 110.


def add(a,b,k=1.): return (a[0]+k*b[0],a[1]+k*b[1])
def sub(a,b): return add(a,b,-1)
def mix(a,b,u): return add(a,sub(b,a),u)
def dist(a): return math.hypot(*a)
def ease(u):
    u = max(0.,min(1.,u))
    return u*u*(3-2*u)


def center(s,face,axis):
    bias = .75 + 2.65*abs(axis[0]*axis[1])/(28*19.04)
    return (-6.*SIGN[s]*face,IDLE[s][1]-bias)
def neutral(s,face): return (face*IDLE[s][0],IDLE[s][1])


class Player:
    def __init__(self,root,face,scale):
        self.scale, self.root, self.face = scale,root,face
        self.town = scale < 1.
        self.stride = (112*.11/scale,76.16*.11/scale) if self.town else (290*.11,170*.11)
        self.ground = {s:add(root,neutral(s,face),scale) for s in SIDES}
        self.lift = dict.fromkeys(SIDES,0.)
        self.load = 'L'
        self.u = self.blend = 0.
        self.mode = 'idle'
        self.travel = self.walk_ms = 0.
        self.step_id = 0
        self.swap_count = self.replans = 0
        self.heading = (0.,0.)

    def local(self,p): return tuple(v/self.scale for v in sub(p,self.root))

    def metric(self,v):
        a,b=(abs(x)/size for x,size in zip(v,self.stride))
        return max(a,b) if self.town else math.hypot(a,b)

    def begin(self,s,progress):
        self.load = s
        self.landing = None
        self.u = self.u0 = progress
        self.free0 = self.ground[OTHER[s]]
        self.height0 = self.lift[OTHER[s]]
        self.lift[s] = 0.
        self.step_id += 1

    def advance(self,root,face,dt,blocked=False):
        delta = tuple(v/self.scale for v in sub(root,self.root))
        ds = self.metric(delta)
        if blocked:
            assert ds < 1e-7
            return self.snapshot('freeze')
        if face != self.face:
            # A horizontal mirror exchanges the screen slots, NOT the world contact.
            for data in (self.ground,self.lift): data['R'],data['L'] = data['L'],data['R']
            self.load = OTHER[self.load]
            self.face = face
            self.swap_count += 1
        if ds > 1e-7:
            axis = tuple(v/ds for v in delta)
            self.travel += ds
            if self.mode!='walk':
                # Enter near mid-support, no lead-in displacement. Pick the forward idle boot.
                s = self.load if self.mode=='settle' else 'L'
                self.begin(s,.62 if axis[1]<-5 else .5)
                self.mode = 'walk'
                self.walk_ms = 0.
                self.heading = axis
            elif self.metric(sub(axis,self.heading))>.03:
                # A corner changes the time until the current planted foot reaches
                # the outside of the stride ellipse. Solve for the exit distance.
                off = sub(self.local(self.ground[self.load]),center(self.load,face,axis))
                b = sum(a*v/(size*size) for a,v,size in zip(axis,off,self.stride))
                reach = b+math.sqrt(max(0.,b*b + .49**2-self.metric(off)**2))
                if self.town:
                    reach=min((v+math.copysign(.49*size,a))/a for v,size,a in zip(off,self.stride,axis) if abs(a)>.001)
                if self.u<.93 or self.metric(sub(axis,self.heading))>1.25:
                    self.begin(self.load,1-min(.84,max(.08,reach)))
                    self.replans += 1
                else:
                    # Finish an almost completed swing where it was aimed.
                    self.landing = add(self.root,add(center(OTHER[self.load],face,self.heading),self.heading,1.5-self.u),self.scale)
            self.walk_ms += dt
            self.blend = min(1., self.blend + dt / 165.)
            self.heading = axis
            remaining = ds
            while remaining > 1e-8:
                stride = min(remaining,1-self.u)
                self.root = add(self.root,axis,stride*self.scale)
                self.u += stride
                remaining -= stride
                s = OTHER[self.load]
                # The endpoint is stationary for straight travel. Retarget only in swing.
                goal = self.landing or add(self.root,add(center(s,face,axis),axis,1.5-self.u),self.scale)
                a = (self.u-self.u0)/(1-self.u0)
                self.ground[s] = mix(self.free0,goal,ease(a))
                self.lift[s] = self.height0*(1-ease(a)) + 4.6*math.sin(math.pi*a)**1.35
                if self.u>=1-1e-8:
                    self.begin(s,0.)
            self.root = root
        else:
            self.walk_ms = 0.
            if self.mode=='walk':
                self.mode = 'settle'
                self.stop = 0.
                self.rest0 = dict(self.ground)
                self.lift0 = dict(self.lift)
            if self.mode=='settle':
                self.stop += dt
                self.blend = max(0.,self.blend - dt / (2*SETTLE))
                for i,s in enumerate((OTHER[self.load],self.load)):
                    a = min(1.,max(0.,self.stop/SETTLE-i))
                    dest = add(root,neutral(s,face),self.scale)
                    self.ground[s] = mix(self.rest0[s],dest,ease(a))
                    self.lift[s] = self.lift0[s]*(1-ease(a)) + min(3.,dist(sub(self.rest0[s],dest))/self.scale*.36)*math.sin(math.pi*a)**2
                if self.stop>=2*SETTLE:
                    self.mode = 'idle'
                    self.u = 0.
            self.root = root
        return self.snapshot(self.mode)

    def snapshot(self,state):
        s = self.load if self.mode!='settle' or self.stop<=SETTLE else OTHER[self.load]
        lower = ((0 if self.load=='R' else 1)+self.u)*HALF if self.mode!='idle' else 0.
        phase = (self.travel*STEP_MS)%440 if self.mode!='idle' else 0.
        feet={}
        for side in SIDES:
            x,y = self.local(self.ground[side])
            feet[side]=[x*self.face,y,self.lift[side]]
        return dict(state=state,phase_ms=phase,legs_ms=lower,frame=int(phase//110)%4,support=s,plant=list(self.ground[s]),
                    distance_steps=self.travel,step=self.step_id,face=self.face,blend=self.blend,
                    feet=feet,root=self.root,scale=self.scale,raw_ms=self.walk_ms)


def routes():
    with (HERE/'controller.csv').open(encoding='utf-8-sig') as file:
        for key,rows in groupby(csv.DictReader(file), lambda row:(row['scene'],row['route'])):
            seq=[]
            for row in rows:
                root=(float(row['x']),float(row['y_screen']))
                face=int(row['facing'])
                if not seq: player=Player(root,face,float(row['scale']))
                p=player.advance(root,face,float(row['dt_ms']),int(row['blocked']))
                seq.append(dict(t=float(row['t_ms']),**p))
            yield key,seq


def cycles():
    # Nominal directional LUT: left variants use the mirrored positive X samples.
    for scene,scale,vx,vy in [('battle',1.,290.,170.), ('town',.44,112.,76.16)]:
        for name,ix,iy in [('right',1,0),('down',0,1),('up',0,-1),('se',1,1),('ne',1,-1)]:
            a = 1/math.sqrt(2) if scene=='battle' and ix*iy else 1.
            speed = (vx*ix*a,vy*iy*a)
            player = Player((0.,0.),1,scale)
            rate = player.metric(speed)/scale*.11
            seq=[]
            for i in range(12*44):
                p=player.advance(tuple(v*(i+1)*.01/rate for v in speed),1,10/rate)
                if 8*44<=i<10*44:
                    seq.append(dict(scene=scene,axis=name,rate=rate,wall_ms=440/rate,vx=speed[0],vy=speed[1],**p))
            frames={int(round(p['phase_ms']))%440:p for p in seq}
            assert len(frames)==44
            for t,p in sorted(frames.items()):
                p.update(phase_ms=t,frame=t//110)
                yield p


if __name__=='__main__':
    out={':'.join(key):seq for key,seq in routes()}
    (HERE/'samples.json').write_text(json.dumps(out,separators=(',',':'))+'\n',encoding='utf-8')
    with (HERE/'compensation.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f)
        w.writerow('scene axis vx_px_s vy_px_s scale rate cycle_wall_ms phase_ms frame support R_x R_y R_lift L_x L_y L_lift'.split())
        for p in cycles():
            w.writerow([p['scene'],p['axis'],*[round(p[k],7) for k in ['vx','vy','scale','rate','wall_ms','phase_ms','frame']],p['support'],
                        *[round(v,6) for s in SIDES for v in p['feet'][s]]])
    print(len(out),'routes',sum(map(len,out.values())),'controller samples')
