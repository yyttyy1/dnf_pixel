"""Rigid GLB 2.0 animation; local +Y along part, +X forward, +Z right."""
import json
import math
import struct
from statistics import median

X, Y, Z = (1,0,0), (0,1,0), (0,0,1)
M = .015  # metres per pixel


def add(a,b): return tuple(i+j for i,j in zip(a,b))
def mul(a,k): return tuple(i*k for i in a)
def sub(a,b): return add(a,mul(b,-1))
def dot(a,b): return sum(i*j for i,j in zip(a,b))
def cross(a,b):
    x,y,z = a
    u,v,w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def unit(a, fallback=Y):
    d = math.hypot(*a)
    return mul(a,1/d) if d > 1e-8 else fallback


def basis(axis, right=Z, prev=None):
    y = unit(axis, prev[1] if prev else Y)
    if prev:
        # Parallel transport avoids a roll flip near the reference axis.
        _, old, right = prev
        v = cross(old,y)
        k = 1+dot(old,y)
        if k > 1e-7:
            right = add(right,add(cross(v,right),mul(cross(v,cross(v,right)),1/k)))
    x = cross(y,right)
    if dot(x,x) < 1e-8:
        x = cross(y,min((X,Y,Z),key=lambda a: abs(dot(a,y))))
    x = unit(x)
    return x,y,cross(x,y)


def quat(b,last):
    # Largest component, xyzw, continuous hemisphere.
    (a,d,g),(c,e,h),(f,i,j) = b
    q = unit(max(((1+a-e-j,c+d,f+g,h-i), (c+d,1-a+e-j,i+h,f-g),
                  (f+g,i+h,1-a-e+j,d-c), (h-i,f-g,d-c,1+a+e+j)),
                 key=lambda v: dot(v,v)))
    return mul(q,-1) if last and dot(q,last)<0 else q


class Mesh:
    def __init__(self):
        self.groups = {}

    def face(self,mat,*points):
        pos,normals = self.groups.setdefault(mat,([],[]))
        a = points[0]
        for b,c in zip(points[1:],points[2:]):
            n = cross(sub(b,a),sub(c,a))
            if dot(n,n)>1e-14:
                pos.extend(mul(p,M) for p in (a,b,c))
                normals.extend([unit(n)]*3)

    def loft(self,mat,rows,n=10,origin=(0,0,0),axes=(X,Y,Z)):
        # height, forward radius, width radius, optional offsets
        x,y,z = axes
        rings = []
        for height,rx,rz,*shift in rows:
            dx,dz = shift or (0,0)
            center = add(origin,mul(y,height))
            ring = []
            for k in range(n):
                t = math.tau*k/n
                ring.append(add(center,add(mul(x,dx+rx*math.cos(t)),mul(z,dz+rz*math.sin(t)))))
            rings.append(ring)
        self.face(mat,*rings[0])
        for low,high in zip(rings,rings[1:]):
            for k in range(n):
                self.face(mat,low[k-1],high[k-1],high[k],low[k])
        self.face(mat,*reversed(rings[-1]))

    def rod(self,mat,a,b,r,end=None,n=8):
        v = sub(b,a)
        s = r if end is None else end
        self.loft(mat,[(0,r,r),(math.hypot(*v),s,s)],n,a,basis(v))

    def oval(self,mat,center,rx,ry,rz,n=12):
        self.loft(mat,[(ry*math.sin(t),rx*math.cos(t),rz*math.cos(t))
                       for t in (-math.pi/2,-1,-.5,0,.5,1,math.pi/2)],n,center)


COLORS = dict(skin='ffdbbd',rose='e9977a',ink='182139',iris='1688be',snow='fffdf6',
              silver='d7e5f4',shade='9db4d2',navy='22355c',blue='2456bd',azure='409bff',
              gold='ffc15a',leather='593e49',steel='688ab6',edge='ebffff',jewel='25ebef')


def material(name):
    def linear(c):
        s = c/255
        return s/12.92 if s<=.04045 else ((s+.055)/1.055)**2.4
    metal = name in ('steel','edge','gold')
    return dict(name=name,pbrMetallicRoughness=dict(
        baseColorFactor=[*map(linear,bytes.fromhex(COLORS[name])),1],
        metallicFactor=.48 if metal else 0,roughnessFactor=.3 if metal else .78))


def export(path,frames):
    """Write a GLB to pathlib.Path. Input (time_ms, {joint:(forward,right,up)})."""
    poses,times = [],[]
    for ms,joints in frames:
        t, = struct.unpack('<f',struct.pack('<f',ms/1000))
        if not math.isfinite(t) or t<0 or (times and t<=times[-1]):
            raise ValueError('Expected increasing nonnegative times')
        times.append(t)
        poses.append({k:(x,z,y) for k,(x,y,z) in joints.items()})
    if not poses:
        raise ValueError('No poses')
    nodes,meshes,views,accessors,channels,samplers = [],[],[],[],[],[]
    blob = bytearray()
    doc = dict(asset=dict(version='2.0',generator='Swordsman basic-v1'),scene=0,
               nodes=nodes,meshes=meshes,bufferViews=views,accessors=accessors,
               materials=list(map(material,COLORS)),animations=[dict(
                   name='Basic Attack',channels=channels,samplers=samplers)])

    def data(rows,vertex=False):
        n = len(rows[0])
        offset = len(blob)
        pack = struct.Struct('<%df'%n).pack
        for row in rows:
            if not all(map(math.isfinite,row)):
                raise ValueError('Nonfinite coordinate')
            blob.extend(pack(*row))
        view = dict(buffer=0,byteOffset=offset,byteLength=len(blob)-offset)
        if vertex:
            view['target'] = 34962
        views.append(view)
        accessors.append(dict(bufferView=len(views)-1,componentType=5126,count=len(rows),
                              type='SCALAR' if n==1 else 'VEC%d'%n,
                              min=list(map(min,zip(*rows))),max=list(map(max,zip(*rows)))))
        return len(accessors)-1

    timeline = data([(t,) for t in times])
    parts = []

    def axes(a,b,side=None):
        out = []
        for p in poses:
            right = sub(p[side+'.R'],p[side+'.L']) if side else Z
            out.append(basis(sub(p[b],p[a]),right,None if side or not out else out[-1]))
        return out

    def length(a,b):
        return median(math.dist(p[a],p[b]) for p in poses)

    def part(name,pivot,orient):
        mesh = Mesh()
        parts.append((mesh,name,pivot,orient))
        return mesh

    torso = axes('pelvis','neck','shoulder')
    hips = axes('pelvis','chest','hip')
    head = axes('neck','head','shoulder')
    m = part('Face','head',head)
    m.loft('skin',[(-17,6,7,4,0),(-13,14,15,2,0),(-6,18,19),
                   (4,18,19),(12,12,14),(15,4,6)],16)
    for s in (-1,1):
        m.oval('skin',(0,-5,18*s),4,5,3)
        m.oval('ink',(16.4,-4,7*s),1.7,4.5,2.7)
        m.oval('iris',(17.4,-5,7*s),1,2.5,1.8)
        m.oval('snow',(18,-3,6.6*s),.7,1,.8,6)
        m.rod('ink',(17.8,-1,4*s),(14.8,1,11*s),.8,.45)
        m.rod('rose',(14,-9,10*s),(11,-9,13*s),.55,.25)
    m.rod('ink',(16.3,-11,-2),(16.3,-11,2),.45,.28)
    m = part('Frost Hair','head',head)
    m.loft('silver',[(-13,7,13,-10,0),(-4,12,21,-9,0),(4,20,22,-1,0),
                     (12,18,20),(18,13,14),(20,6,8)],16)
    for i in range(13):
        t = math.tau*i/13
        c,s = math.cos(t),math.sin(t)
        m.rod('snow' if i%3 else 'silver',(12*c,10,14*s),
              (21*c-4,13+i%3*3,22*s),6,0,5)
        m.rod('shade' if c<0 else 'snow',(15*c,8,16*s),
              (20*c-2,(-12 if c<.4 else -2)-i%3*2,21*s+2),6,0,5)
    m.rod('snow',(3,14,1),(-10,22,5),7,0,5)
    m.rod('snow',(15,10,-6),(20,-6,1),6,0,5)
    m = part('Jacket','pelvis',torso)
    h = length('pelvis','neck')
    m.loft('blue',[(-4,9,13),(5,7,10),(h*.7,10,12),(h,7,10)])
    m.loft('snow',[(h*.56,9.5,12),(h*.84,10.4,13),(h,7.5,10)])
    for s in (-1,1):
        m.rod('navy',(7,h,6*s),(10.5,h*.5,0),2.4,1.2)
    m.oval('gold',(10.7,h*.5,0),1.4,2.4,2)
    m.oval('jewel',(12,h*.5,0),.7,1.5,1)
    m.loft('azure',[(h-3,8,10),(h+2,9,11),(h+4,7,9)])
    m = part('Belt','pelvis',hips)
    m.oval('navy',(0,0,0),8,7,11)
    m.loft('leather',[(0,9,13),(4,8.8,12)])
    m.oval('gold',(9,2,0),1.5,2.6,3.3,6)

    for side in ('.R','.L'):
        for a,b,label,color,r in [('shoulder','elbow','Sleeve','blue',6),
                                  ('elbow','wrist','Bracer','skin',4.5),
                                  ('hip','knee','Trouser','navy',6),
                                  ('knee','ankle','Boot','ink',5)]:
            start,end = a+side,b+side
            l = length(start,end)
            m = part(label+side,start,axes(start,end))
            m.oval(color,(0,0,0),r,r*.85,r,8)
            m.loft(color,[(0,r,r),(l*.64,r*.94,r*.94),(l,r*.78,r*.78)],8)
            if a=='shoulder':
                m.loft('snow',[(-3,5.7,5.7),(1,6.7,6.7),(l*.55,6,6)],8)
                m.loft('azure',[(l*.5,6.3,6.3),(l*.66,6,6)],8)
            elif a!='hip':
                m.loft('navy',[(l*.25,r+1,r+1),(l*.85,r,r),(l,r,r)],8)
                m.loft('gold',[(l*.23,r+1.1,r+1.1),(l*.32,r+1.1,r+1.1)],8)
                m.loft('blue',[(l*.69,r+.6,r+.6),(l*.87,r+.4,r+.4)],8)
        wrist = 'wrist'+side
        m = part('Glove'+side,wrist,axes('elbow'+side,wrist))
        m.oval('leather',(0,1,0),4.4,5,4.4,8)
        m.oval('skin',(2,3,0),3,3,4,8)
        ankle,toe = 'ankle'+side,'toe'+side
        l = length(ankle,toe)
        m = part('Shoe'+side,ankle,axes(ankle,toe,'hip'))
        m.loft('ink',[(-4,4,4),(0,5,5),(l*.8,3.8,5),(l,2.5,4)],8)
        m.loft('steel',[(l*.7,4.2,5.3),(l,2.8,4.4),(l+.7,2,3)],8)

    sword = axes('guard','tip')
    l = length('guard','tip')
    m = part('Blade','guard',sword)
    # Diamond section with a raised central ridge and bright bevels.
    m.loft('edge',[(0,3.4,1),(l*.8,2.4,.75),(l*.94,1.8,.5),(l,0,0)],4)
    m.loft('steel',[(0,2,1.3),(l*.8,1.3,.96),(l*.94,0,0)],4)
    m.loft('gold',[(0,3.8,1.6),(4,3.5,1.5),(6,0,0)],4)
    m = part('Crossguard','guard',sword)
    for s in (-1,1):
        m.rod('gold',(0,0,0),(8*s,1,0),2.7,1.6,6)
        m.rod('gold',(8*s,1,0),(11*s,4,0),1.6,0,6)
        m.oval('jewel',(0,0,2.3*s),2.1,2.5,1,6)
    m.oval('navy',(0,0,0),4,3.5,2.6,8)
    m = part('Hilt','grip',sword)
    low,high = -length('pommel','grip'),length('grip','guard')
    m.loft('leather',[(low,1.7,1.7),(high,1.7,1.7)],8)
    for k in range(6):
        u = low+(high-low)*k/6
        m.loft('navy',[(u,1.9,1.9),(u+.85,1.9,1.9)],8)
    m = part('Pommel','pommel',sword)
    m.oval('gold',(0,0,0),2.6,3,2.6,8)

    for m,name,pivot,orient in parts:
        primitives = []
        for color,(pos,normals) in m.groups.items():
            if pos:
                attrs = dict(POSITION=data(pos,True),NORMAL=data(normals,True))
                primitives.append(dict(attributes=attrs,material=list(COLORS).index(color)))
        idx = len(nodes)
        meshes.append(dict(name=name,primitives=primitives))
        translations = [mul(p[pivot],M) for p in poses]
        rotations = []
        for b in orient:
            rotations.append(quat(b,rotations[-1] if rotations else None))
        nodes.append(dict(name=name,mesh=idx,translation=translations[0],rotation=rotations[0]))
        for key,rows in [('translation',translations),('rotation',rotations)]:
            channels.append(dict(sampler=len(samplers),target=dict(node=idx,path=key)))
            samplers.append(dict(input=timeline,output=data(rows),interpolation='LINEAR'))

    doc['scenes'] = [dict(name='Swordsman',nodes=list(range(len(nodes))))]
    doc['buffers'] = [dict(byteLength=len(blob))]
    text = json.dumps(doc,separators=(',',':'),allow_nan=False).encode()
    text += b' '*(-len(text)%4)
    header = struct.pack('<4sIII4s',b'glTF',2,28+len(text)+len(blob),len(text),b'JSON')
    path.write_bytes(header+text+struct.pack('<II',len(blob),0x004e4942)+blob)
