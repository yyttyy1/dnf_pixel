"""A heavier, longer wind-up using the project's original pixel parts."""
import csv, json, sys, importlib.util
from pathlib import Path
from PIL import Image, ImageDraw
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent
DRAW=OUT.parent/'draw'
spec=importlib.util.spec_from_file_location('short_cut',DRAW/'build.py')
cut=importlib.util.module_from_spec(spec);spec.loader.exec_module(cut)
body,poses=cut.body,cut.poses

# t  base   grip   near elbow  chest   waist    knee.R  knee.L  shoulder separation
COIL=[
 (240,104,130,139,131,132,125,125,124,146,129,164,137,158,3),
 (280,104,128,140,127,133,124,126,124,146,129,164,137,158,3),
 (330,104,125,141,122,134,123,126,124,146,130,164,137,158,3),
 (380,104,123,142,118,134,122,127,125,147,130,164,137,158,4),
 (430,104,122,142,116,133,121,127,125,147,131,164,137,158,4),
 (480,104,121,143,114,132,121,127,126,147,131,164,137,158,4),
 (700,104,121,143,115,133,122,127,127,147,131,164,137,158,4),
 (708,128,122,143,117,134,124,127,127,147,131,164,137,158,4),
 (725,145,126,142,124,134,127,126,128,147,130,164,137,157,3),
 (740,160,133,141,135,132,130,126,129,146,130,164,139,156,2),
 (756,176,141,138,145,129,133,125,129,146,129,164,141,156,1),
 (770,190,150,136,154,127,135,125,130,146,128,164,143,157,0),
]

# t, source, chest offset, hip offset, grip offset, near elbow offset.
# All offsets are relative to the same v05 projection, never scaled.
SWEEP=[
 (780,200, 3,1, 2,1, 3,1, 3,2),
 (785,205, 3,1, 2,1, 4,1, 3,2),
 (790,210, 4,1, 2,1, 5,0, 4,2),
 (795,215, 4,1, 2,1, 5,0, 4,2),
 (800,220, 5,1, 2,1, 6,-1,5,1),
 (805,225, 5,1, 2,1, 6,-1,5,1),
 (815,235, 6,1, 2,1, 7,-2,6,0),
 (829,249, 6,0, 2,1, 8,-2,7,-1),
 (840,260, 6,0, 2,1, 8,-2,7,-1),
 (850,270, 6,0, 2,1, 7,-2,6,-1),
 (865,285, 6,0, 2,1, 6,-1,6,-1),
 (880,300, 6,0, 2,1, 6,0,6,0),
 (895,315, 5,0, 2,1, 5,0,5,0),
 (913,328, 5,1, 2,1, 3,1,3,1),
 (930,340, 4,2, 2,1, 1,2,1,2),
 (945,350, 4,2, 2,1,-1,3,-1,3),
 (953,356, 3,3, 2,1,-2,3,-2,3),
 (961,362, 3,3, 2,1,-2,4,-2,4),
 (969,368, 3,3, 2,1,-3,4,-3,4),
 (980,373, 3,3, 2,1,-3,4,-3,4),
 (1005,392,3,3, 2,1,-4,4,-3,4),
 (1040,420,2,3, 2,1,-4,4,-3,4),
 (1080,448,2,2, 1,1,-3,3,-2,3),
 (1110,472,1,1, 1,1,-1,2,-1,2),
 (1140,490,0,0, 0,0, 0,0,0,0),
 (1200,520,0,0, 0,0, 0,0,0,0),
]

def sweep(row):
    t,s,cx,cy,hx,hy,gx,gy,ex,ey=row
    p=poses.pose(s); j=p['joints']
    def move(names,dx,dy):
        for name in names.split():
            j[name][0]+=dx; j[name][1]+=dy
    move('Grip_Main Grip_Off Guard Pommel Tip Sword_CTRL hand.L hand.R wrist.L wrist.R',gx,gy)
    move('Chest shoulder.R shoulder.L',cx,cy)
    move('Pelvis hip.L hip.R',hx,hy)
    move('elbow.R',ex,ey)
    move('elbow.L',round((cx+gx)/2),round((cy+gy)/2))
    p['head_delta']=[j['Chest'][0]-136,j['Chest'][1]-123]
    p['waist_delta']=[j['Pelvis'][0]-131,j['Pelvis'][1]-145]
    return t,p

def samples():
    sequence=dict(cut.sequence())
    for row in csv.DictReader((DRAW/'snap/timeline.csv').read_text('utf8').splitlines()):
        t=int(row['t_ms'])
        if t>200:break
        yield t,sequence[int(row['a_ms'])]
    for row in COIL: yield cut.adjust(row)
    for row in SWEEP: yield sweep(row)

SEAMS={708:(133,165,'k'),785:(152,134,'k'),790:(152,133,'kkk'),829:(136,152,'Z'),
       953:(146,135,'k'),961:(145,136,'k'),969:(145,136,'k'),980:(145,136,'k'),
       1080:(136,152,'Z'),1110:(135,152,'Z')}

def render(t,p):
    s=p['source_frame']; j=p['joints']
    if t<=200 or s>=490:
        _,_,_,im,w=body.create(p)
        return im,w
    # v05 wrist fixes were authored in absolute canvas coordinates. Shift the
    # two painted reach cels intact; use the joint-driven inks elsewhere.
    if s in (300,315):
        q=poses.pose(s)
        x=j['Grip_Main'][0]-q['joints']['Grip_Main'][0];y=j['Grip_Main'][1]-q['joints']['Grip_Main'][1]
        front,rear,left,right=[body.shift(im,x,y) for im in body.following(q)]
        sword=body.shift(body.blade(q),x,y)
    else:
        flags={205:204,210:211,215:216,356:355,362:363,368:367,373:372}
        ink=dict(p,time_ms=flags.get(s,s))
        front=body.arm(ink,'R');rear=body.arm(ink,'L')
        left,right=body.grip(p);sword=body.blade(p)
    # Waist displacement must taper back to the original fixed sole pixels.
    moving=dict(p,time_ms=380)
    near,far,pants,belt=body.legs(moving)
    vest=body.coat(moving)
    head=body.shift(body.HEAD,*p['head_delta']);expr=body.shift(body.EXP,*p['head_delta'])
    hands=body.compose(right,left) if s<=205 else body.compose(left,right)
    if s>=392:sword.paste((0,0,0,0),mask=left.getchannel('A'))
    # The deeper wind-up and braking hands cross the belt line. Keep the far
    # elbow behind the shorts, then reveal the grip between the two fists.
    order=[rear,far,near,pants,vest,front,belt,head,expr]
    if s<=190:
        hilt=body.canvas(); x,y=j['Grip_Main']; z=j['Grip_Off'][0]
        hilt.paste(sword.crop((x-1,y-2,z+2,y+3)),(x-1,y-2))
        order.append(hilt)
    if s>328:order.append(hands)
    if s<=205:order.insert(0,sword)
    else:order.append(sword)
    if s<=328:order.append(hands)
    im=body.compose(*order)
    if t in SEAMS:
        x,y,colors=SEAMS[t]
        for i,k in enumerate(colors):
            if not im.getpixel((x+i,y))[3]:im.putpixel((x+i,y),body.colors[k])
    return im,dict(handR=right,handL=left,near=near,far=far)

def write(name,rows):
    with (OUT/name).open('w',encoding='utf8',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

def media(ims):
    stamps=list(ims)[:17]+[700,720,740,770,790,810,830,850,870,890,910,930,950,980,1010,1040,1080,1110,1140,1200]
    pick=list(ims)[:17]+[700,725,740,770,790,805,829,850,865,895,913,930,953,980,1005,1040,1080,1110,1140]
    gif=[cut.present(ims[k],4) for k in pick];delay=[b-a for a,b in zip(stamps,stamps[1:])]
    gif[0].save(OUT/'real.gif',save_all=True,append_images=gif[1:],duration=delay,loop=0,disposal=1,optimize=False)
    write('gif.csv',[dict(t_ms=t,hold_ms=d,exact_ms=a,frame=f'frames/{a:04}.png') for t,d,a in zip(stamps,delay,pick)])
    full=[cut.present(im,4) for t,im in ims.items() if t<1200]
    full[0].save(OUT/'real.apng',save_all=True,append_images=full[1:],duration=[b-a for a,b in zip(ims,list(ims)[1:])],loop=0)
    for name,points,n,c in [('keys.png',[0,200,330,480,740,770,800,829,895,980,1040,1140],2,4),('native.png',list(ims),1,8)]:
        page=Image.new('RGB',((190*n+2)*c,(153*n+20)*((len(points)+c-1)//c)),'#192538')
        for i,t in enumerate(points):
            x,y=i%c*(190*n+2),i//c*(153*n+20)
            page.paste(cut.present(ims[t],n),(x,y))
            ImageDraw.Draw(page).text((x+8,y+153*n+2),f'{t} ms',fill='#cee3fa')
        page.save(OUT/name)
    pg=Image.new('RGB',(4*352,3*252),'#181b2b')
    for i,t in enumerate([200,380,480,725,756,785,829,865,913,980,1040,1140]):
        pg.paste(cut.present(ims[t],4,(94,112,181,174)),(i%4*352,i//4*252))
    pg.save(OUT/'arms4.png')

def main():
    (OUT/'frames').mkdir(exist_ok=True)
    poses_by_time=dict(samples());ims={};rows=[];anchors=[]
    for (t,p),end in zip(poses_by_time.items(),list(poses_by_time)[1:]+[1200]):
        im,_=render(t,p);ims[t]=im
        file=f'frames/{t:04}.png';im.save(OUT/file)
        phase='enter' if t<200 else 'coil' if t<480 else 'lock' if t<700 else 'strike' if t<829 else 'carry' if t<980 else 'brake' if t<1140 else 'settle' if t<1200 else 'exit'
        rows.append(dict(t_ms=t,hold_ms=end-t,frame=file,phase=phase,v05_cel_ms=p['source_frame'],
                         v05_event=p['event'],contacts=p['contacts'],**p['measured']))
        anchors.append(dict(t_ms=t,hold_ms=end-t,joints_px=p['joints'],source_blade_yaw_deg=p['yaw_deg']))
    write('timeline.csv',rows)
    doc=dict(canvas=[256,192],pivot=[128,192],ppu=32,duration_ms=1200,contact_pose_only_ms=829,hit_event=False,frames=anchors)
    (OUT/'anchors.json').write_text(json.dumps(doc,indent=2)+'\n','utf8')
    media(ims)

if __name__=='__main__':main()
