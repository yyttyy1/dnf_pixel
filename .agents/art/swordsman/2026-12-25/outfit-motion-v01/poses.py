"""Read source actors. Preserve final paint order as well as the hidden pixels of each part."""
from pathlib import Path
from types import FunctionType
import importlib.util,sys
from PIL import Image,ImageDraw,ImageChops as C, ImageFilter

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
DAY=OUT.parent
ROOT=next(p for p in DAY.parents if (p/'AGENTS.md').exists())
M=DAY/'motion-v06'
LINK=DAY/'motion-link-v01'
IDLE=ROOT/'Assets/Art/Characters/Swordsman/IdleV2'

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod
    spec.loader.exec_module(mod)
    return mod

fit=module('h11',DAY/'H11/source/fit.py')
R=fit.R
walk=module('walk6',M/'walk/walk.py')
run=module('run6',M/'run/run.py')
H,E,U,L,W=R.PARTS
ALT={U:'UpperBody-wide',W:'Weapon-wide'}
COMBOS={'base':(), 'sleeve':(U,), 'sword':(W,), 'both':(U,W)}
WALK=R.read(M/'walk/clock.json')
RUN=R.read(M/'run/anchors.json')
IDLE_HOLD=R.read(IDLE/'provenance.json')['durationsMs']

def trace(fn,n):
    # Capture the inputs of the generator's final composites, with a private globals dict.
    layers=[]
    def composite(*parts):
        layers.append(parts)
        return walk.over(*parts)
    view=FunctionType(fn.__code__,{**fn.__globals__,'over':composite})
    result=view(n)
    return result[0],layers

def idle(n):
    # IdleV2 is a flat approved PNG. Trace the visible silhouette and restore a hidden hilt.
    path=IDLE/f'hero_idle_{n}.png'
    im=R.load(path)
    ref=walk.moved(im,64,64)
    dy=int(n>=2)
    mx=Image.new('L',im.size)
    d=ImageDraw.Draw(mx)
    d.rectangle((35,8+dy,91,49+dy),fill=1)
    limits=[(44,83),(44,83),(46,83),(47,83),(49,83),(49,83),(54,82),(55,81),(55,81),
            (56,79),(60,76),(62,76),(65,74)]
    for y,(a,b) in enumerate(limits,50+dy):d.line((a,y,b,y),fill=1)
    ex=R.mask(R.load(DAY/'basic-v1/identity/expression.png'))
    mx.paste(2,(35,8+dy,92,63+dy),ex)
    if n in (3,4):
        diff=C.difference(im,R.load(IDLE/'hero_idle_2.png')).convert('RGB')
        dark=im.convert('L').point(lambda p:255 if p<113 else 0)
        area=Image.new('L',im.size)
        ImageDraw.Draw(area).rectangle((58,47,82,53),fill=255)
        mx.paste(1,(0,0,128,128),area)
        mx.paste(2,(0,0,128,128),C.multiply(area,C.multiply(dark,C.lighter(diff.getchannel(0),diff.getchannel(2)).point(bool_to_alpha))))
    d.rectangle((56,81,78,100),fill=4)
    d.rectangle((51,90+dy,81,96+dy),fill=4)
    d.rectangle((35,97,92,121),fill=4)
    # The sword and forearm sit in front of the shorts. Trace row limits in unpadded pixels.
    steel=[(38,39),(37,40),(37,42),(37,42),(37,42),(38,42),(40,42),(40,40),None,
           (53,54),(51,55),(47,55),(47,55),(47,55),(47,55),(46,55),(46,56),(45,58),
           (46,58),(46,58),(51,59),(52,61),(52,61),(54,63),(55,64),(56,65),(56,65),
           (58,66),(58,67),(58,67),(59,69),(61,70),(61,70),(62,70),(64,70),(64,70),
           (64,70),(65,73),(67,73),(67,73),(68,73),(70,73),(70,73)]
    for y,bounds in enumerate(steel,77+dy):
        if bounds:
            a,b=bounds
            d.line((a,y,b,y),fill=5)
    groups={}
    for k,j in zip((U,H,E,L,W),(0,1,2,4,5)):
        region=mx.point(lambda v:255 if v==j else 0)
        part=Image.new('RGBA',im.size)
        part.paste(im,mask=region)
        groups[k]=walk.moved(part,64,64)
    # Only the concealed part of the handle is inferred from the visible blue grip.
    behind=walk.empty()
    for c,w in [('0',4),('6',3),('9',1)]:
        walk.line(behind,c,(105,145+dy),(112,153+dy),w)
    handle=walk.empty();handle.paste(behind,mask=R.mask(groups[U]))
    groups[W]=walk.over(handle,groups[W])
    a={'Grip_Main':(111,149+dy),'Grip_Off':None,'Guard':(114,154+dy),'Tip':(136,183+dy),
       'Pommel':(103,143+dy),'shoulder.R':(119,128+dy),'elbow.R':(114,138+dy),
       'neck':(131,124+dy),'waist':(128,145),'heel.R':(117,180),'ball.R':(121,180),
       'heel.L':(140,179),'ball.L':(145,179)}
    return ref,path,a,[(k,groups[k]) for k in (L,W,U,H,E)]

def bool_to_alpha(x):return 255 if x else 0

def main_poses():
    for n,q in enumerate(WALK['timeline']):
        im,calls=trace(walk.render,n)
        parts=list(zip([U,L,L,U,U,U,H,E],calls[-2]))+[(W,calls[-1][1]),(U,calls[-1][2])]
        a=q['anchors'].copy()
        for side,foot in a.pop('feet').items():
            for key,v in foot.items():
                if key!='contact':a[key+'.'+side]=v
        for k in ('shoulder_R','elbow_R','shoulder_L','elbow_L','hand_L'):a[k.replace('_','.')]=a.pop(k)
        contacts=[k+'.'+s for s,f in q['anchors']['feet'].items() for k in
                  {'heel':['heel'],'flat':['heel','ball'],'toe':['ball'],None:[]}[f['contact']]]
        yield f'w{n:02}',im,M/'walk'/q['path'],parts,a,q['start_ms'],q['duration_ms'],contacts
    for n,q in enumerate(RUN['frames']):
        im,calls=trace(run.draw,n)
        parts=list(zip([L,L,U,U,U,U,H,E,W,U],calls[-1]))
        yield f'r{n:02}',im,M/'run'/q['frame'],parts,q['anchors'],q['t_ms'],q['hold_ms'],q['contacts']
    for n,t in enumerate(IDLE_HOLD):
        im,path,a,parts=idle(n)
        yield f'i{n:02}',im,path,parts,a,sum(IDLE_HOLD[:n]),t,['heel.R','ball.R','heel.L','ball.L']

def links():
    link=module('motion_link',LINK/'build.py')
    for name,p,a in link.bridges():
        layers=[*p['body_parts'],(U,p['arm']),*p['head_parts'],(W,p['sword']),(U,p['fist'])]
        yield name,link.compose(p),None,layers,a,None,None,list(a['contacts'])

def dress(im,layers,a):
    owner=Image.new('L',im.size)
    raw={k:walk.empty() for k in R.PARTS}
    for k,piece in layers:
        raw[k].paste(piece,mask=piece)
        owner.paste(R.PARTS.index(k)+1,mask=R.mask(piece),box=(0,0,*im.size))
    masks={k:owner.point(lambda n:255 if n==idx else 0) for idx,k in enumerate(R.PARTS,1)}
    assert fit.composite({k:(raw[k],masks[k]) for k in R.PARTS}).tobytes()==im.tobytes()
    free=C.invert(R.mask(im))
    # H11's walking tunic has an 8 px shoulder. Tell its two-hand guard to protect
    # the *same* fist twice; the unused off-hand stays null on the actor.
    raw[ALT[U]]=fit.sleeve(4,{**a,'Grip_Off':a['Grip_Main']},raw[U])
    raw[ALT[W]]=fit.blade(5,a,raw[W])
    existing={p for g in R.holes(im) for p in g}
    for k in (W,U):
        more=C.multiply(free,R.mask(raw[ALT[k]]))
        # Preserve open gaps adjacent to a moving knee, hand or boot. Remove only
        # the newly extended rim where it would trap background pixels.
        for _ in range(12):
            closed=[g for g in R.holes(C.lighter(R.mask(im),more)) if any(p not in existing for p in g)]
            if not closed:break
            trim=Image.new('L',im.size)
            for g in closed:ImageDraw.Draw(trim).point(g,fill=255)
            trim=C.multiply(more,trim.filter(ImageFilter.MaxFilter(3)))
            more=C.subtract(more,trim)
            raw[ALT[k]].paste((0,0,0,0),mask=trim,box=(0,0,*im.size))
        else:raise RuntimeError('Cannot restore clearance')
        masks[ALT[k]]=C.lighter(masks[k],more)
        free=C.subtract(free,more)
    return raw,masks

def flatten(raw,masks,keys):
    choose=[ALT[k] if k in keys else k for k in R.PARTS]
    return fit.composite({k:(raw[k],masks[k]) for k in choose})
