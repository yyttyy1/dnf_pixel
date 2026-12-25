"""Reproducible Blender model study; the caller supplies --factory-startup."""
import bpy, bmesh, hashlib, json, math, os, sys
from math import sin, cos, sqrt, radians, pi, atan2
from mathutils import Vector as V, Matrix as M
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view

OUT = Path(__file__).resolve().parent
ROOT = next(f for f in OUT.parents if (f / 'AGENTS.md').exists())
REF = ROOT / 'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'
FAST = '--quick' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
sc = bpy.context.scene
sc.unit_settings.system = 'NONE'
sc.render.engine = 'CYCLES'
sc.cycles.samples = 1 if FAST else 3
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 0
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGBA'
sc.render.film_transparent = True
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_percentage = 100
sc.render.resolution_x, sc.render.resolution_y = 1024, 768
sc.render.threads_mode = 'FIXED'
sc.render.threads = 4
sc.render.use_persistent_data = True
sc.world = bpy.data.worlds.new('Neutral preview')
sc.world.color = (.32,.34,.42)
X,Y,Z = V((1,0,0)), V((0,1,0)), V((0,0,1))
K,H = .29,.085
U,N = sqrt(1-K*K),sqrt(1+H*H)
E, D = V((U,K,0)), V((K,-U,0)) # right on screen, horizontal depth toward camera
A, C = (Z-D*H)/N, (D+H*Z)/N
T = -Z * (83.5*N)
def xyz(x,y,z): return V((x,-y,z)) # motion coordinates -> Blender
def img(x,y,depth): return (x-64)*E + depth*D + ((115.5-y)*N+H*depth)*Z
def val(p): return [round(n,5) for n in (p.x,-p.y,p.z)]
def basis(yaw):
    a = radians(yaw)
    return xyz(cos(a),sin(a),0),xyz(-sin(a),cos(a),0)
def orient(u,v):
    u=u.normalized(); w=u.cross(v).normalized()
    return M((u,w.cross(u),w)).transposed()
def ik(a,b,pole,l0,l1):
    r=(b-a).length
    assert abs(l0-l1)<r<l0+l1,(a,b,r,l0,l1)
    n=(b-a)/r; m=(r*r+l0*l0-l1*l1)/(2*r)
    return a+m*n+sqrt(l0*l0-m*m)*(pole-n*pole.dot(n)).normalized()
def sword(start,axis,up):
    a = axis.normalized(); w=(up-a*a.dot(up)).normalized()
    return dict(grip=start,axis=a,width=w,normal=a.cross(w),main=start+4*a,
                off=start-4*a,guard=start+9*a,tip=start+70*a,pommel=start-10*a)
def geometry(finish=False):
    pel = xyz(0,0,29 if finish else 30)
    chest=pel+(xyz(3,0,sqrt(22**2-9)) if finish else Z*22)
    hy,cy=(-6,-11) if finish else (52,51)
    front,side=basis(cy); fwd,across=basis(hy)
    if finish:
        sw=sword(chest+xyz(20,4,-15),X+H*K*Z,Z)
    else:
        # Orthographic inverse: 66 units from palm to tip. Positive depth keeps the tip above ground.
        palm=img(46.5,85.5,33.8)
        horiz,vert=26.,-34.
        axis=(E*horiz + A*vert + C*sqrt(66**2-horiz**2-vert**2))/66
        sw=sword(palm-4*axis,axis,E*34+A*26)
    g=dict(pelvis=pel,chest=chest,hy=hy,cy=cy,**sw)
    for s,k in [('R',1),('L',-1)]:
        shoulder=chest+side*k*10; hip=pel+across*k*6
        hand=sw['main' if k==1 else 'off']
        wrist_offset=xyz(0,1.35,3.38) if k==1 else xyz(-2,-3,.5)
        home_sw=orient(X+H*K*Z,Z)
        wrist=hand+orient(sw['axis'],sw['width'])@home_sw.transposed()@wrist_offset
        if not finish and k<0:
            hand=img(82.5,85,25.5); wrist=hand+wrist_offset.length*Z
        if finish:
            ankle=xyz(-13 if k==1 else 16,9*k,5)
            e_pole=(-.38*front+1.1*side-.72*Z if k==1 else .72*front-side-.88*Z)
            k_pole=fwd+across*.48*k+.05*Z
        else:
            ankle=E*(-9.5 if k==1 else 11.3)+D*5.5*k+5*Z
            e_pole=-E*k*.85-Z*.46
            k_pole=D-E*.09*k
        elbow=ik(shoulder,wrist,e_pole,18,18)
        knee=ik(hip,ankle,k_pole,18,17)
        footdir=X if finish else (D*.88+E*(.21 if k==1 else .69)).normalized()
        g[s]=dict(shoulder=shoulder,elbow=elbow,wrist=wrist,hand=hand,hip=hip,
                  knee=knee,ankle=ankle,toe=ankle+footdir*8-Z*2,direction=footdir,
                  heel=ankle-3*footdir-5*Z,ball=ankle+8*footdir-5*Z,
                  elbowPole=shoulder+18*e_pole,kneePole=hip+18*k_pole)
    return g
idle,low=geometry(),geometry(True)
def group(name):
    c=bpy.data.collections.new(name); sc.collection.children.link(c); return c
parts={n:group(n) for n in ('00 Rig','01 Head','02 Expression','03 Upper','04 Lower','05 Sword','06 Cameras')}
def camera(name,direction,up,target,span):
    cam=bpy.data.objects.new(name,bpy.data.cameras.new(name));parts['06 Cameras'].objects.link(cam)
    cam.location=target+direction*350
    cam.rotation_euler=orient(up.cross(direction),up).to_euler()
    cam.data.type='ORTHO';cam.data.ortho_scale=span
    cam.data.clip_end=900
    cam.lock_location=cam.lock_rotation=cam.lock_scale=[True]*3
    return cam
cams={'game':camera('Game | +X right', C,A,-T,256),
      'side':camera('Side | from +X', X,Z,-T,256),
      'top':camera('Top | -Z', Z,Y,V(),256)}
sc.camera=cams['game']

rig=bpy.data.objects.new('H03 | Swordsman',bpy.data.armatures.new('H03 | Body and grip controls'))
parts['00 Rig'].objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True); rig.show_in_front=True; rig.data.display_type='STICK'
bpy.ops.object.mode_set(mode='EDIT')
def bone(name,start,end,parent=None,skin=False,connect=False):
    b=rig.data.edit_bones.new(name); b.head=start; b.tail=end; b.use_deform=skin
    if parent:
        b.parent=rig.data.edit_bones[parent]; b.use_connect=connect
def target(name,pos,parent='ROOT'):
    bone(name,pos,pos+Z*2,parent)
p,c=idle['pelvis'],idle['chest']
bone('ROOT',V(),Z*10)
bone('COG',p,p+Z*7,'ROOT')
bone('Pelvis',p,p+Z*6,'COG',True)
bone('Spine',p,c,'Pelvis',True)
bone('Chest',c,c+Z*3,'Spine',True,True)
bone('Neck',c+Z*3,c+Z*7,'Chest',True,True)
bone('Head',c+Z*7,c+Z*30,'Neck',True,True)
bone('Hair',c+Z*30,c+Z*48,'Head',True,True)
bone('Sword_CTRL',idle['grip'],idle['tip'],'ROOT',True)
for label,key in [('Grip_Main','main'),('Grip_Off','off'),('Guard','guard'),('Pommel','pommel'),('Tip','tip')]:
    target(label,idle[key],'Sword_CTRL')
for side in ('R','L'):
    j=idle[side]; suf='.'+side
    bone('Clavicle'+suf,c,j['shoulder'],'Chest',True)
    for name,start,end,link in [('UpperArm','shoulder','elbow','Clavicle'),('Forearm','elbow','wrist','UpperArm'),
                                ('Hand','wrist','hand','Forearm'), ('Thigh','hip','knee','Pelvis'),
                                ('Shin','knee','ankle','Thigh'),('Foot','ankle','toe','Shin')]:
        bone(name+suf,j[start],j[end],link+suf if link!='Pelvis' else link,True,link!='Pelvis')
    bone('Toe'+suf,j['toe'],j['toe']+j['direction']*3,'Foot'+suf,True,True)
    bone('FootTarget'+suf,j['ankle'],j['toe'],'ROOT')
    bone('HandTarget'+suf,j['wrist'],j['hand'],'Sword_CTRL' if side=='R' else 'ROOT')
    for nm,loc in [('Heel','heel'),('Ball','ball')]: target(nm+suf,j[loc],'Foot'+suf)
    target('ElbowPole'+suf,j['elbowPole'],'Chest')
    target('KneePole'+suf,j['kneePole'],'Pelvis')
bpy.ops.object.mode_set(mode='OBJECT')
pb=rig.pose.bones
update=bpy.context.view_layer.update
rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
for side in ('R','L'):
    for lower,end,pole in [('Forearm','Hand','ElbowPole'),('Shin','Foot','KneePole')]:
        suffix='.'+side
        cons=pb[lower+suffix].constraints.new('IK');cons.target=cons.pole_target=rig
        cons.subtarget=end+'Target'+suffix;cons.pole_subtarget=pole+suffix
        cons.chain_count=2;cons.use_stretch=False;cons.iterations=256
        cp=pb[end+suffix].constraints.new('COPY_ROTATION'); cp.target=rig;cp.subtarget=cons.subtarget
for b in pb: b.ik_stretch=0.
update()

# Blender rolls the IK plane relative to its local bone basis. Match each rest plane numerically.
for s in ('R','L'):
    for b,a,m,t in [('Forearm','shoulder','elbow','wrist'),('Shin','hip','knee','ankle')]:
        j=idle[s]; bn=pb[b+'.'+s]; ikc=bn.constraints[0]
        u=(j[t]-j[a]).normalized(); z=j[m]-j[a]
        for _ in range(10):
            q=bn.head-j[a]
            theta=atan2(q.cross(z).dot(u),q.dot(z)-q.dot(u)*z.dot(u))
            ikc.pole_angle+=theta;update()
            if (bn.head-j[m]).length<.0001: break
        assert (bn.head-j[m]).length<.005,(b,s,bn.head,j[m])

def pose(g):
    """Apply world-space controls, then read the live IK result. Never scale the skeleton."""
    def put(name,loc,rotation=M.Identity(3)):
        m=(rotation@rest[name].to_3x3()).to_4x4();m.translation=loc
        pb[name].matrix=m
    def yaw(angle):return M.Rotation(radians(-angle),3,'Z')
    delta=orient(g['axis'],g['width'])@orient(idle['axis'],idle['width']).transposed()
    put('COG',g['pelvis']); put('Sword_CTRL',g['grip'],delta); update()
    put('Pelvis',g['pelvis'],yaw(g['hy']-idle['hy']));update()
    lean=Z.rotation_difference(g['chest']-g['pelvis']).to_matrix()
    put('Spine',g['pelvis'],lean@yaw(g['cy']-idle['cy']));update()
    put('Chest',g['chest'],yaw(g['cy']-idle['cy'])); update()
    put('Head',pb['Neck'].tail,yaw(g.get('head_yaw_delta',0)))
    for s in ('R','L'):
        suffix='.'+s;j=g[s];r=idle[s]
        put('ElbowPole'+suffix,j['elbowPole']);put('KneePole'+suffix,j['kneePole'])
        foot=orient(j['direction'],j.get('foot_up',Z))@orient(r['direction'],Z).transposed()
        put('FootTarget'+suffix,j['ankle'],foot)
        if s=='L':
            # The off hand is free at rest and tracks the off grip in the low test.
            across=g['axis'] if (j['hand']-g['off']).length<.1 else E
            twist=orient(j['hand']-j['wrist'],across)@orient(r['hand']-r['wrist'],E).transposed()
            put('HandTarget.L',j['wrist'],twist)
    update()
    return measurements()

def measurements():
    result={n: pb[n].head.copy() for n in ['Pelvis','Chest','Grip_Main','Grip_Off','Guard','Tip','Pommel','Sword_CTRL']}
    for s in ('R','L'):
        for k,b in [('shoulder','UpperArm'),('elbow','Forearm'),('wrist','Hand'),('hip','Thigh'),('knee','Shin'),('ankle','Foot'),('toe','Toe'),('heel','Heel'),('ball','Ball')]:
            result[k+'.'+s]=pb[b+'.'+s].head.copy()
        result['hand.'+s]=pb['Hand.'+s].tail.copy()
    return result

def residuals(g):
    expected={'Pelvis':g['pelvis'],'Chest':g['chest'],'Grip_Main':g['main'],'Grip_Off':g['off'],'Tip':g['tip'],'Guard':g['guard'],'Pommel':g['pommel'],'Sword_CTRL':g['grip']}
    for s in ('R','L'):
        for k in ('shoulder','elbow','wrist','hand','hip','knee','ankle','toe','ball','heel'):
            expected[k+'.'+s]=g[s][k]
    return {k:round((v-expected[k]).length,6) for k,v in measurements().items()}

palette=dict(ink='29223e',navy='172857',edge='413953',ash='66627f',shadow='938eac',pearl='d7d5eb',
             snow='f6f4ff',white='fffdf8',skin='ffbd91',cheek='fc9b72',burn='b35952',mouth='a34348',
             iris='1550d7',blue='2480ff',eye='081b56',cream='fff2da',fold='d9b48e',
             jacket='5571a2',seam='8fa8d1',trim='344979',belt='183e94',short='224db5',
             hem='3990f5',slate='54577a',sole='282842',steel='9696b1',silver='d0d4e9',shine='f5fbff')
def linear(c):
    x=int(c,16)/255; return x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4
def rgb(h):return tuple(linear(h[i:i+2]) for i in (0,2,4))+(1.,)
mats={}
for n,h in palette.items():
    m=mats[n]=bpy.data.materials.new(n);m.diffuse_color=rgb(h)
    m.use_nodes=True;bs=m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=rgb(h)
    bs.inputs['Roughness'].default_value=.45 if n in ('silver','shine','steel') else .78
def shaded():
    # A small three-tone light ramp follows true surface normals, including the side and rear surfaces.
    for n,m in mats.items():
        nt=m.node_tree
        if nt.nodes.get('Toon'):continue
        geo=nt.nodes.new('ShaderNodeNewGeometry'); dot=nt.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT'
        dot.inputs[1].default_value=(-.24,-.56,.79)
        ramp=nt.nodes.new('ShaderNodeValToRGB');r=ramp.color_ramp;r.interpolation='EASE'
        for pos,coeff in [(0,(.46,.44,.63)),(.24,(.76,.77,.88)),(.39,(.96,.96,.99)),(1,(1.13,1.08,1.04))]:
            elem=r.elements[0] if pos==0 else (r.elements[-1] if pos==1 else r.elements.new(pos))
            elem.color=tuple(x*y for x,y in zip(rgb(palette[n]),coeff))+(1.,)
        em=nt.nodes.new('ShaderNodeEmission');em.name='Toon'
        nt.links.new(geo.outputs['Normal'],dot.inputs[0]);nt.links.new(dot.outputs['Value'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],em.inputs[0]);nt.links.new(em.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
        for i,node in enumerate((geo,dot,ramp,em,nt.nodes['Material Output'])):node.location=(i*290-950,520)
def render(file,view='game',scale=4):
    shaded();sc.camera=cams[view] if isinstance(view,str) else view
    sc.render.resolution_x=256*scale; sc.render.resolution_y=192*scale
    sc.render.filepath=str(file);bpy.ops.render.render(write_still=True)

objs=[];part='01 Head'
def mesh(name,bn,col,vs,fs,smooth=False):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    o=bpy.data.objects.new(name,me);parts[part].objects.link(o);o.parent=rig
    me.materials.append(mats[col]);o['section']=part;o['driver']=bn
    for poly in me.polygons: poly.use_smooth=smooth
    o.vertex_groups.new(name=bn).add(list(range(len(vs))),1.,'REPLACE')
    o.modifiers.new('Joint | rigid weighting','ARMATURE').object=rig
    objs.append(o);return o
def rings(name,bn,col,rows,smooth=False):
    n=len(rows[0]);v=sum(rows,[]);f=[list(reversed(range(n))), list(range(len(v)-n,len(v)))]
    for i in range(0,len(v)-n,n):
        for j in range(n):
            a=i+j;b=i+(j+1)%n;f.append([a,b,b+n,a+n])
    return mesh(name,bn,col,v,f,smooth)
def loft(name,bn,col,rows,u=E,v=D,n=16,smooth=False):
    return rings(name,bn,col,[[o+u*r*cos(t*2*pi/n)+v*s*sin(t*2*pi/n) for t in range(n)] for o,r,s in rows],smooth)
def ball(name,bn,col,o,rx,ry,rz,u=E,v=D,w=Z,n=16):
    return loft(name,bn,col,[(o+w*rz*sin(t),rx*cos(t),ry*cos(t)) for t in (-1.55,-1.2,-.78,-.4,0,.4,.78,1.2,1.55)],u,v,n,True)
def beam(name,bn,col,start,end,r0,r1=None,n=12):
    if r1 is None:r1=r0
    axis=(end-start).normalized();u=axis.orthogonal().normalized();v=u.cross(axis)
    return loft(name,bn,col,[(start,r0*.88,r0*.88),(start.lerp(end,.09),r0,r0),(start.lerp(end,.91),r1,r1),(end,r1*.88,r1*.88)],u,v,n)
def line(name,bn,col,points,r):
    for i,(a,b) in enumerate(zip(points,points[1:])):beam(name+'.'+str(i),bn,col,a,b,r,n=8)
def wedge(name,bn,col,points,d=2.,normal=C):
    n=len(points);center=sum(points,V())/n
    return mesh(name,bn,col,points+[center+normal*d,center-normal*d],[[i,(i+1)%n,k] for i in range(n) for k in (n,n+1)])

part='01 Head'
loft('Face | jaw','Head','skin',[(img(x,y,d),w,h) for x,y,d,w,h in [
    (69,62,6,3.4,4.2),(68,60,3,10,10.8),(66,56,1,15,14.5),(65,51,0,18,16.5),
    (65,45,0,19,17.5),(65,36,0,18,16),(64,29,0,12,11),(64,23,0,5,4)]],n=28,smooth=True)
for x,d in [(49,8),(82,-4)]:
    ball('Ear','Head','skin',img(x,49.5,d),3.6,2.8,4.1)
    ball('Ear | inner','Head','cheek',img(x,49.4,d+2),2,1.1,2.5)
ball('Cap | shadow','Hair','shadow',img(61,33,-4),21,17,17)
ball('Cap | crown','Hair','snow',img(63,27,0),20,17,13)
def lock(i,src,dst,r,col):
    a=img(*src);b=img(*dst);m=a.lerp(b,.4)+Z*1.2
    u=(b-a).cross(C).normalized();v=u.cross((b-a).normalized())
    shape=[(a,.8,.6),(m,1.,.74),(m.lerp(b,.62)+Z*.8,.41,.38),(b,.014,.014)]
    ob=loft('Hair | %02d'%i,'Hair',col,[(o,w*r,h*r) for o,w,h in shape],u,v,7)
    ob.data.materials.append(mats['pearl' if col in ('snow','white') else 'ash'])
    for face in ob.data.polygons:
        if face.normal.z<-.35: face.material_index=1
for index,item in enumerate([
 ((55,34,0),(41,43,-11),6,'shadow'),((54,31,-4),(35,32,-9),7,'pearl'),
 ((56,29,0),(39,22,-6),7,'pearl'),((62,23,-3),(38,15,-10),9,'snow'),
 ((68,24,-5),(50,8,-7),8,'snow'),((70,27,-3),(70,8,-6),7,'snow'),
 ((70,31,-3),(85,17,-4),7,'pearl'),((73,31,-2),(91,25,-7),6,'snow'),
 ((78,33,0),(92,36,-3),4,'pearl'),((77,31,5),(86,47,5),6,'snow'),
 ((55,28,-8),(50,20,-27),6,'pearl'),((68,27,-9),(70,23,-26),6,'snow'),
 ((63,37,-11),(59,48,-23),6,'shadow'),((56,33,8),(47,43,10),6,'shadow'),
 ((58,34,12),(53,52,13),4.7,'pearl'),((65,25,12),(43,33,9),7,'snow'),
 ((70,26,11),(48,37,15),6,'white'),((70,27,14),(55,42,16),5,'pearl'),
 ((72,27,14),(60,45,19),5.2,'white'),((71,24,14),(68,37,17),4,'snow'),
 ((72,23,12),(75,36,17),4,'snow'),((73,27,12),(83,40,13),4,'white'),
 ((56,18,5),(73,32,15),5,'white'),((46,23,5),(65,28,15),5,'snow')]):lock(index,*item)
beam('Clip | bridge','Hair','ash',img(52,37,10),img(52.75,38,18),1.12)
beam('Clip | bezel','Hair','edge',img(51,37,18),img(54.5,39,18),1.7)
beam('Clip | pin','Hair','silver',img(51,36.8,18.85),img(54.5,38.8,18.85),1.22)
ball('Clip | inset','Hair','white',img(52,37.2,20),.72,.36,.74)

part='02 Expression'
def face(x,y,d=.55):
    depth=17.35*sqrt(max(.04,1-((x-65)/18.5)**2-((y-46)/16.)**2))
    return img(x,y,depth+d)
for i,(x,y,k) in enumerate([(63,49.2,1.),(78.6,48.4,.76)]):
    u=(E-D*((x-65)/14)).normalized();v=u.cross(Z)
    def spot(name,col,offset,rx,rz,thick,dx=0,dy=0):
        ball(name+str(i),'Head',col,face(x,y,offset)+u*dx+Z*dy,rx*k,thick,rz,u,v,Z,18)
    spot('Sclera','white',.15,4.7,3.8,.98)
    spot('Iris | deep','eye',1.,2.86,3.65,.83,.85)
    spot('Iris | blue','iris',1.62,2.45,2.42,.63,.89,-.87)
    spot('Iris | lower','blue',2.,1.9,1.08,.52,.9,-2.16)
    spot('Pupil','eye',2.08,1.27,2.03,.61,1,.7)
    spot('Glint','white',2.75,.78,.86,.34,.18,1.5)
    kx=1 if i==0 else -1
    line('Lid','Head','ink',[face(x+p*kx*k,y+q,1.4) for p,q in [(-4.9,-1.4),(-3,-3.5),(0,-3.65),(4,-2.35)]],.72)
    line('Brow','Head','edge',[face(x+p*kx*k,y+q,1.1) for p,q in [(-4,-6.2),(-2,-6.7),(4.45,-4)]],.64)
ball('Nose','Head','cheek',face(73.5,53,.5),.82,1.04,.81)
ball('Mouth','Head','mouth',img(71,57.6,14.35),1.75,1.6,.83)

part='03 Upper'
F,R=basis(idle['cy']);L=-R
beam('Neck','Neck','skin',Z*49,Z*61,4.5,4.9)
def trunk(name,bn,col,layers):return loft(name,bn,col,[(Z*z,w,h) for z,w,h in layers],L,F,n=20)
trunk('Shirt','Spine','cream',[(30,10,8),(34,11,8.4),(43,10,7.8),(50,11,8.4),(53,8,6),(54,4,4)])
trunk('Collar | inner','Chest','skin',[(48,3,8.8),(52,6,8.1),(55,5,6)])
for s,k in [('R',1),('L',-1)]:
    def coat(name,rows,col):
        return loft(name+s,'Spine',col,[(Z*z+L*x*k+F*y,w,h) for z,x,y,w,h in rows],L,F,n=12)
    coat('Vest | panels.',[(37,7,0,5,7.8),(38,7,0,5.7,8),(44,7,0,4.6,7.6),(51,7,0,5.3,7.3),(54,6,0,3,5)],'jacket')
    coat('Vest | piping.',[(37,4.55,7,1,1.1),(46,4.6,7,1,1.4),(50,5,6,1,1.4),(54.5,4,5,1,1)],'seam')
    coat('Vest | facing.',[(37,7,0,5.6,8.2),(38.2,7,0,5.85,8.4)],'trim')

for s,k in [('R',1),('L',-1)]:
    j=idle[s];sh,e,w,h=[j[key] for key in ['shoulder','elbow','wrist','hand']]
    upper,lower,palm=['%s.%s'%(name,s) for name in ('UpperArm','Forearm','Hand')]
    ball('Shoulder.'+s,upper,'skin',sh-Z*1.9,4.5,4.9,4.2)
    beam('Upper arm.'+s,upper,'skin',sh.lerp(e,.1),e,4.24,3.1)
    ball('Elbow.'+s,upper,'cheek',e,3.36,3.45,3.23)
    beam('Forearm.'+s,lower,'skin',e,w,3.25,2.04)
    inset=2/18 if s=='R' else 0
    beam('Cuff | base.'+s,lower,'steel',e.lerp(w,.31),e.lerp(w,.92-inset),3.8,2.7)
    beam('Cuff | upper.'+s,lower,'silver',e.lerp(w,.33),e.lerp(w,.59),3.88,3.43)
    beam('Cuff | seam.'+s,lower,'pearl',e.lerp(w,.82-inset),e.lerp(w,.9-inset),3.01,2.83)
    radius=2.18 if k==1 else 1.66
    ball('Wrist.'+s,palm,'skin',w,radius,radius,radius)
    a,b=(idle['axis'],idle['width']) if k==1 else (E,Z)
    n=a.cross(b).normalized()
    ball('Palm.'+s,palm,'skin',h+n*.42,3.53,3.24,3.39,a,b,n)
    for i in range(3):
        f=h+a*(i-1)*1.96 +2*n
        beam('Fingers.%s.%d'%(s,i),palm,'skin',f-2.14*b,f+1.28*b,1.23,1.05)
    ball('Thumb.'+s,palm,'cheek',h+a*k*2.04+n*1.91+b,1.53,1.98,1.56,a,b,n)

part='04 Lower'
trunk('Shorts | seat','Pelvis','short',[(21,10,7.5),(26,12.8,9.7),(32,11.35,9)])
trunk('Belt','Pelvis','belt',[(30,11.65,9.22),(31.1,12.1,9.54),(34.6,11.55,9.27)])
ball('Clasp','Pelvis','silver',F*9.2+Z*32.5,2.4,.87,2.1,L,F,Z,8)
ball('Clasp | inset','Pelvis','trim',F*9.85+Z*32.5,1.32,.52,1.23,L,F,Z,8)
for s in ('R','L'):
    j=idle[s]; thigh,shin,foot,toe=['%s.%s'%(n,s) for n in ('Thigh','Shin','Foot','Toe')]
    hip,k,a,f=[j[key] for key in ('hip','knee','ankle','direction')];wd=f.cross(Z)
    ball('Hip.'+s,'Pelvis','short',hip-Z*3,6.75,6.9,6.2)
    beam('Shorts.'+s,thigh,'short',hip-Z*3,hip.lerp(k,.92),6.76,6.12)
    beam('Shorts | hem.'+s,thigh,'hem',hip.lerp(k,.72),hip.lerp(k,.9),6.42,6.24)
    ball('Knee.'+s,thigh,'skin',k,4.52,4.76,4.14)
    ball('Patella.'+s,thigh,'skin',k+3.2*f,3.25,2,2.97,wd,f)
    beam('Calf.'+s,shin,'skin',k,a,4.24,3.41)
    beam('Boot | trim.'+s,shin,'cream',k.lerp(a,.24),k.lerp(a,.44),4.6,4.5)
    beam('Boot | shaft.'+s,shin,'slate',k.lerp(a,.42),a,4.6,3.87)
    beam('Boot | shin.'+s,shin,'steel',k.lerp(a,.5)+2*f,a+1.9*f,3.05,2.82)
    ball('Ankle.'+s,shin,'slate',a,3.8,4.06,3.76)
    def shoe(name,col,sections):
        return loft(name+'.'+s,foot,col,[(a+f*x+Z*(z-5),w,r) for x,z,w,r in sections],wd,Z,12)
    shoe('Boot | outsole','sole',[(-4,1.4,3,.47),(-3,.82,4.06,.82),(8,.82,4.72,.82),(10,1.36,3.25,.38)])
    shoe('Boot | vamp','slate',[(-4,3.14,2.34,1.55),(-2,4,4.35,2.84),(3,4.25,4.91,3.11),(8,3.36,4.9,2.14),(10.3,2.55,2.56,1.31)])
    shoe('Boot | seam','steel',[(2.9,4.12,4.95,3.37),(4.65,4,5.1,3.14)])
    ball('Boot | toe.'+s,toe,'silver',j['toe']+Z*.6,4.62,3.65,2.21,wd,f)

part='05 Sword'
g0,axis,width,norm=[idle[q] for q in ('grip','axis','width','normal')]
def along(t):return g0+axis*t
b='Sword_CTRL'
beam('Hilt | binding',b,'belt',along(-9.5),along(9.18),1.18)
for i in (-7,-5,-3,-1,1,3,5,7):beam('Hilt | wrap',b,'navy',along(i),along(i+.44),1.36)
beam('Pommel',b,'silver',along(-10),along(-9),2.,1.53)
beam('Guard | steel',b,'steel',along(9)-width*7,along(9)+width*7,1.12,1.12)
beam('Guard | polished',b,'silver',along(9.18)-width*6.1,along(9.18)+width*6.1,1.19)
beam('Guard | socket',b,'ash',along(7.7),along(11.),2.96,3.57,8)
# A forged hexagonal cross-section, two bevels and a long central ridge, continuous through the socket.
def section(t,w,d):
    return [along(t)+width*w*u+norm*d*v for u,v in [(-1,0),(-.7,.62),(0,1),(.72,.58),(1,0),(.72,-.58),(0,-1),(-.7,-.62)]]
blade=rings('Blade | fullered steel',b,'silver',[section(*s) for s in [(9.8,3.1,1.15),(12,3.87,1.31),(54,3.44,1.13),(62,2.92,.91),(70,.025,.01)]])
blade.data.materials.append(mats['steel']);blade.data.materials.append(mats['shine'])
for poly in blade.data.polygons:
    if len(poly.vertices)==4:
        k=set(i%8 for i in poly.vertices)
        poly.material_index=2 if 4 in k or 0 in k else (1 if 1 in k or 5 in k else 0)
update()

def project(cam,point):
    p=world_to_camera_view(sc,cam,point)
    return [round(p.x*256,5),round((1.-p.y)*192,5)]
def survey(g):
    from mathutils.bvhtree import BVHTree
    pos=pose(g); errors=residuals(g)
    graph=bpy.context.evaluated_depsgraph_get()
    surfaces={}; floor={}; blade_points=[]
    for obj in objs:
        ev=obj.evaluated_get(graph);v=[ev.matrix_world@pt.co for pt in ev.data.vertices]
        if obj.name.startswith('Boot | outsole.'):floor[obj.name[-1]]=round(min(x.z for x in v),6)
        if obj['driver']=='Sword_CTRL':blade_points.extend(v)
        surfaces[obj]=BVHTree.FromPolygons(v,[p.vertices[:] for p in ev.data.polygons])
    overlaps=[]; neighbors=[]
    for obj in objs:
        if obj['driver']!='Sword_CTRL':continue
        for check in objs:
            if check['driver']=='Sword_CTRL':continue
            if not surfaces[obj].overlap(surfaces[check]):continue
            pair=[obj.name,check.name]
            if check.name.startswith(('Palm.','Fingers.','Thumb.')) and obj.name.startswith('Hilt'):
                neighbors.append(pair)
            else: overlaps.append(pair)
    b_min,b_max=[func(p.dot(g['axis']) for p in blade_points) for func in (min,max)]
    return dict(world={n:val(v) for n,v in pos.items()},views={n:{k:project(cam,v) for k,v in pos.items()} for n,cam in cams.items()},
                residuals=errors,errors_max=max(errors.values()),sole_min_z=floor,sword_min_z=min(p.z for p in blade_points),
                sword_mesh_length=b_max-b_min,hand_contacts=neighbors,other_intersections=overlaps)

def save_glb():
    # Export standard paint colors; the Blender preview uses our custom toon ramp only.
    for m in mats.values():
        nt=m.node_tree
        nt.links.new(nt.nodes['Principled BSDF'].outputs[0],nt.nodes['Material Output'].inputs['Surface'])
    bpy.ops.object.select_all(action='DESELECT')
    for o in [rig]+objs: o.select_set(True)
    status=bpy.ops.export_scene.gltf(filepath=str(OUT/'hero-master-v03.glb'),export_format='GLB',
        export_animations=False,export_skins=True,export_rest_position_armature=True,export_def_bones=False,
        export_apply=False,export_yup=True,use_selection=True,export_extras=True)
    assert 'FINISHED' in status
    for m in mats.values():
        nt=m.node_tree
        nt.links.new(nt.nodes['Toon'].outputs[0],nt.nodes['Material Output'].inputs['Surface'])
    bpy.ops.object.select_all(action='DESELECT')

def diagnostics(name,g):
    for view,cam in cams.items(): render(OUT/f'{name}-{view}.png',cam,4)
    for o in objs: o.hide_render=o['section'] in ('01 Head','02 Expression')
    render(OUT/f'{name}-top-clear.png','top',4)
    for o in objs:o.hide_render=False
    if name=='low':
        # The crop cameras are additional views only, never substituted for Game/Side/Top.
        pp=measurements()
        for label in ('shoulder','elbow','wrist','hip','knee','ankle'):
            target=pp[label+'.R']
            slope=(C*.91+Z*.4).normalized() if label=='wrist' else C
            aux=camera('Detail | '+label,slope,Z,target,39)
            render(OUT/f'detail-{label}.png',aux,2)
    # Object IDs: no recoloring of the saved mesh materials.
    tmp={}; originals={}
    for obj in objs:
        color='b6a59b'
        if obj['section']=='05 Sword':color='efd25d'
        elif obj['driver'].endswith('.R'):color='fb7959'
        elif obj['driver'].endswith('.L'):color='519df0'
        elif obj['section'] in ('01 Head','02 Expression'):color='c9c4ec'
        elif obj['section']=='04 Lower':color='57a796'
        if color not in tmp:
            m=tmp[color]=bpy.data.materials.new('ID | '+color);m.use_nodes=True
            nt=m.node_tree; em=nt.nodes.new('ShaderNodeEmission');em.inputs[0].default_value=rgb(color)
            nt.links.new(em.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
        originals[obj]=list(obj.data.materials)
        for i in range(len(obj.data.materials)):obj.data.materials[i]=tmp[color]
    render(OUT/f'{name}-id.png','game',4)
    for obj,org in originals.items():
        for i,mat in enumerate(org): obj.data.materials[i]=mat
    for mat in tmp.values():bpy.data.materials.remove(mat)

def export():
    report=dict(blender=bpy.app.version_string,source=str(REF.relative_to(ROOT)),
                sha256=hashlib.sha256(REF.read_bytes()).hexdigest(),
                axis='motion +X forward, +Y right, +Z up; Blender = (X,-Y,Z)',
                cameras={k:dict(width=cam.data.ortho_scale,world=[list(v) for v in cam.matrix_world]) for k,cam in cams.items()},
                bones={n:dict(parent=b.parent.name if b.parent else None,length=b.length,
                               deform=b.use_deform,head=val(b.head_local),tail=val(b.tail_local))
                       for n,b in rig.data.bones.items()},
                meshes={o.name:[o['driver'],o['section']] for o in objs},
                ik={b.name:dict(target=c.subtarget,pole=c.pole_subtarget,pole_angle_rad=c.pole_angle,stretch=c.use_stretch)
                    for b in pb for c in b.constraints if c.type=='IK'})
    for key,g in [('idle',idle),('low',low)]:
        data=report[key]=survey(g)
        assert data['errors_max']<.01 and not data['other_intersections'],data
        assert all(abs(v)<.001 for v in data['sole_min_z'].values()) and data['sword_min_z']>0
        assert abs(data['sword_mesh_length']-80)<.001
        game=data['views']['game']
        if key=='low':
            assert abs(game['Tip'][1]-game['Guard'][1])<.01
            for s,grip in [('R','Grip_Main'),('L','Grip_Off')]:
                assert math.dist(data['world']['hand.'+s],data['world'][grip])<.01
                assert 13<data['world']['Chest'][2]-data['world']['hand.'+s][2]<17
        diagnostics(key,g)
        sc.camera=cams['game'];sc.render.filepath='//'+key+'-game.png'
        rig.show_in_front=False
        for area in bpy.context.screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active;view.region_3d.view_perspective='CAMERA'
                view.shading.color_type='MATERIAL';view.overlay.show_overlays=False;view.clip_end=2500
        if key=='idle':save_glb()
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT/('hero-master-v03.blend' if key=='idle' else 'low-finish-v03.blend')))
    (OUT/'calibration.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS | bones, meshes, IK',len(pb),len(objs),len(report['ik']))

if __name__=='__main__':export()
