"""Review-only charged cut. Edit the 2-D offsets here, never the source poses."""
import sys, csv, json
from pathlib import Path
from PIL import Image, ImageDraw
sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
BASE = OUT.parents[1]
H7 = BASE/'H7/clean-b'
B1 = BASE/'B1-recovery/H7'
sys.path.insert(0,str(H7/'source'))
import body, poses

# Times are local. Keys use the v05 cel as a drawing recipe, not as a continuous 3-D pose.
# t     source   grip    elbow.R   chest    hip   right knee  left knee  arm turn
KEYS = [
 (0,       0, 143,131, 147,124, 130,122, 127,144, 128,162, 137,157, 0),
 (30,     32, 146,130, 149,124, 131,122, 127,144, 128,162, 137,157, 0),
 (60,     56, 148,129, 150,124, 132,122, 127,144, 128,162, 137,157, 0),
 (90,     80, 149,129, 151,124, 132,122, 127,144, 128,162, 137,157, 0),
 (120,   104, 148,130, 150,124, 132,123, 127,144, 128,162, 137,157, 0),
 (150,   104, 145,132, 148,125, 131,123, 126,144, 128,162, 137,157, 0),
 (180,   104, 142,134, 145,126, 130,124, 126,145, 129,163, 137,158, 0),
 (210,   104, 139,136, 142,127, 129,124, 125,145, 129,163, 137,158, 1),
 (250,   104, 136,137, 139,129, 128,124, 125,145, 129,163, 137,158, 1),
 (290,   104, 134,138, 137,130, 127,125, 125,146, 129,164, 137,158, 2),
 (330,   104, 132,139, 135,131, 126,125, 124,146, 129,164, 137,158, 2),
 (380,   104, 131,139, 133,132, 126,125, 124,146, 129,164, 137,158, 2),
 (430,   104, 130,139, 131,133, 125,125, 124,146, 129,164, 137,158, 3),
 (470,   104, 130,140, 130,134, 125,126, 125,146, 130,164, 137,158, 3),
 (500,   104, 131,140, 131,133, 126,126, 126,146, 130,164, 137,158, 3),
 (508,   128, 132,140, 133,133, 127,126, 126,146, 130,164, 137,158, 3),
 (525,   145, 134,139, 137,131, 128,125, 126,146, 130,164, 137,157, 2),
 (540,   160, 138,137, 142,129, 130,125, 126,146, 130,164, 139,156, 1),
 (556,   176, 143,135, 148,126, 132,124, 127,146, 129,164, 141,156, 0),
]

def adjust(row):
    t,s,gx,gy,ex,ey,cx,cy,hx,hy,rx,ry,lx,ly,turn = row
    p=poses.pose(s)
    j=p['joints']
    def move(names, dx, dy):
        for name in names.split():
            j[name][0]+=dx
            j[name][1]+=dy
    dx,dy=gx-j['Grip_Main'][0],gy-j['Grip_Main'][1]
    move('Grip_Main Grip_Off Guard Pommel Tip Sword_CTRL hand.L hand.R wrist.L wrist.R',dx,dy)
    j['elbow.R']=[ex,ey]
    move('elbow.L',round(dx*.68),round(dy*.56))
    # Keep the far elbow tucked above the belt; otherwise a skin pixel row
    # escapes beneath the waistband at the deepest point of the wind-up.
    j['elbow.L'][1]=min(j['elbow.L'][1],hy-6)
    move('shoulder.L shoulder.R Chest',cx-j['Chest'][0],cy-j['Chest'][1])
    move('shoulder.R',turn,0)
    move('shoulder.L',-turn,0)
    move('hip.L hip.R Pelvis',hx-j['Pelvis'][0],hy-j['Pelvis'][1])
    j['knee.R'],j['knee.L']=[rx,ry],[lx,ly]
    p['head_delta'],p['waist_delta']=[cx-136,cy-123],[hx-131,hy-145]
    return t,p

def sequence():
    yield 0,poses.pose(0)
    for row in KEYS[1:]: yield adjust(row)
    for s in poses.TIMES:
        if s>=190: yield s+380,poses.pose(s)

def write_csv(name, rows):
    with (OUT/name).open('w',encoding='utf8',newline='') as f:
        tab=csv.DictWriter(f,fieldnames=rows[0].keys())
        tab.writeheader();tab.writerows(rows)

def timeline(samples):
    # The 104 ms cel supports the extra samples. It maps to 120 ms exactly
    # once; repeated uses are new drawings, never repeated gameplay events.
    rows=[]; mapping=[]; anchors=[]; seen=set()
    beats={0:'prepare',120:'tighten',430:'fully drawn',470:'hip lead',500:'release',
           600:'step lands',629:'contact pose only',753:'brake',870:'settled',900:'exit'}
    ends=[t for t,_ in samples[1:]]+[900]
    for (t,p),end in zip(samples,ends):
        s=p['source_frame']; original=poses.TIMES[s]
        stage='prepare' if t<120 else 'tighten' if t<500 else 'strike' if t<629 else 'carry' if t<753 else 'settle' if t<900 else 'exit'
        new=s in seen
        kind='insert' if new else 'redraw' if 0<t<570 else 'reference'
        if not new:
            mapping.append(dict(v05_ms=s,candidate_ms=t,shift_ms=t-s,v05_event=original['event'],
                                v05_hold_ms=int(original['hold_ms']),mapped_span_ms=0,kind=kind))
        mapping[-1]['mapped_span_ms']+=end-t
        seen.add(s)
        rows.append(dict(t_ms=t,hold_ms=end-t,phase=stage,beat=beats.get(t,''),kind=kind,
                         source_cel_ms=s,v05_event='' if new else original['event'],contacts=p['contacts'],
                         **p['measured'],frame=f'frames/{t:03}.png'))
        art={k:[a+b for a,b in zip(v,p['waist_delta'] if k in ('waist','buckle') else p['head_delta'])]
             if v else None for k,v in poses.REF['art_anchors'].items()}
        anchors.append(dict(t_ms=t,hold_ms=end-t,source_cel_ms=s,kind=kind,
                            joints_px=p['joints'],art_anchors_px=art,source_blade_yaw_deg=p['yaw_deg']))
    write_csv('timeline.csv',rows)
    write_csv('v05-map.csv',mapping)
    data=dict(canvas=[256,192],pivot=[128,192],ppu=32,coords='x right, y down; root displacement already drawn',
              notes='2D review only. Yaw refers to the v05 blade; shifted joints do not imply a 3D solve.',
              duration_ms=900,exit_exclusive=True,contact_pose_ms=629,hit_event=False,hitstop_ms=0,frames=anchors)
    (OUT/'anchors.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')

BG='#29384e'
BOX=(53,39,243,192)
def present(im, scale, crop=BOX):
    ink=im.crop(crop)
    bg=Image.new('RGB',ink.size,BG)
    bg.paste(ink,mask=ink.getchannel('A'))
    return bg.resize((ink.width*scale,ink.height*scale),Image.Resampling.NEAREST)

def write_previews(ims):
    # No 10 ms GIF delays: common viewers stretch them to 100 ms.
    gif_points=list(ims)[:14]+[500,525,540,570,590,605,629,650,680,708,730,753,772,800,828,852,870]
    gif_clock=[*gif_points[:14],500,520,540,570,590,610,630,650,680,710,730,750,770,800,830,850,870,900]
    gif=[present(ims[t],4) for t in gif_points]
    durations=[b-a for a,b in zip(gif_clock,gif_clock[1:])]
    gif[0].save(OUT/'real.gif',save_all=True,append_images=gif[1:],duration=durations,loop=0,disposal=1,optimize=False)
    write_csv('gif.csv',[dict(start_ms=t,hold_ms=d,reference_ms=r) for t,d,r in zip(gif_clock,durations,gif_points)])
    exact=[present(im,4) for t,im in ims.items() if t<900]
    exact[0].save(OUT/'real.apng',save_all=True,append_images=exact[1:],duration=[b-a for a,b in zip(ims,list(ims)[1:])],loop=0)
    for name,points,n,c,r in [('keys.png',[0,90,210,330,470,540,570,600,629,695,753,870],2,4,3),
                              ('native.png',list(ims),1,8,6)]:
        page=Image.new('RGB',((190*n+2)*c,(153*n+20)*r),'#192538')
        for i,t in enumerate(points):
            x,y=i%c*(190*n+2),i//c*(153*n+20)
            page.paste(present(ims[t],n),(x,y))
            ImageDraw.Draw(page).text((x+8,y+153*n+2),f'{t} ms',fill='#cee3fa')
        page.save(OUT/name)
    page=Image.new('RGB',(4*288,4*252),'#181b2b')
    for i,t in enumerate([0,60,90,120,150,180,210,250,290,330,380,430,470,500,540,556]):
        page.paste(present(ims[t],4,(102,112,173,174)),(i%4*288,i//4*252))
    page.save(OUT/'arms4.png')

if __name__=='__main__':
    (OUT/'frames').mkdir(exist_ok=True)
    frames={}
    samples=list(sequence())
    timeline(samples)
    for t,p in samples:
        s=p['source_frame']
        frames[t]=body.create(p)[3] if 0<t<570 else Image.open(B1/f'pixel/{s:03}/Full.png').convert('RGBA')
        frames[t].save(OUT/f'frames/{t:03}.png')
    write_previews(frames)
