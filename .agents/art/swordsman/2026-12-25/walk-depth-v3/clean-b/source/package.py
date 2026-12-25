"""Export untrimmed upper/lower/weapon plates and independently visible masks."""
from paint import *

def save(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf8')

def dump(folder,t,frame):
    result,parts,order,k,boots=frame
    owner=Image.new('L',SIZE)
    for idx,plate in order:owner.paste(idx,mask=plate.getchannel('A'))
    (folder/'masks').mkdir(exist_ok=True,parents=True)
    result.save(folder/'Full.png')
    for name,plate in [('waist_over_upper',order[2][1]),('hands_over_weapon',order[-1][1])]:
        matte=empty(); matte.paste((255,)*4,mask=plate.getchannel('A'))
        matte.save(folder/'masks'/f'{name}.png')
    for i,(name,full) in enumerate(zip(SLOTS,parts),1):
        full.save(folder/(name+'.png'))
        matte=empty(); matte.paste((255,)*4,mask=owner.point([255 if i==p else 0 for p in range(256)]))
        matte.save(folder/'masks'/(name+'.png'))
    return k

def straight():
    out=[]
    for t in range(0,440,10):
        k=dump(OUT/'pixel'/f'{t:03d}',t,render(t))
        source=poses[t]
        side='R' if t<220 else 'L'
        # Stable anchor through rolling contact. At toe-off the world ball
        # replaces heel. During flat-foot both points stay stationary.
        active=('heel' if t%220 <110 else 'ball')+'.'+side
        contacts=[n for n in ('heel.R','ball.R','heel.L','ball.L') if source[n][1] >= (179.96 if n.endswith('R') else 179.03)]
        out.append(dict(t_ms=t,hold_ms=10,pose_id='swordsman_walk_'+str(t//110),folder=f'pixel/{t:03d}/',
                        contacts=contacts,plant=active,measured=k,rig=source,root_offset=[0,0]))
    return out

def short():
    # Short gait keeps all four upper plates. Export just the differing lower
    # branch and recomputed mattes; the player can also use drop-in full frames.
    rows=[]
    with (OUT.parent/'compensation.csv').open(encoding='utf8') as f:
        for src in csv.DictReader(f):
            route=dict(feet={s:[float(src[f'{s}_{k}']) for k in ('x','y','lift')] for s in ('L','R')})
            t=int(src['phase_ms']);scene=src['scene'];axis=src['axis']
            result,parts,order,k,boots=render(t,route)
            folder=OUT/'directions'/scene/axis
            (folder/'LowerBody').mkdir(exist_ok=True,parents=True)
            result.save(folder/f'{t:03d}.png')
            parts[3].save(folder/f'LowerBody/{t:03d}.png')
            rows.append([scene,axis,t,src['scale'],src['support'],*[n for s in ('R','L') for n in k['sole.'+s]],
                         *[n for s in ('R','L') for n in k['knee.'+s]]])
    with (OUT/'poses/directions.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f); w.writerow('scene axis phase_ms scale plant sole_R_x sole_R_y sole_L_x sole_L_y knee_R_x knee_R_y knee_L_x knee_L_y'.split());w.writerows(rows)

if __name__=='__main__':
    (OUT/'poses').mkdir(exist_ok=True)
    rows=straight()
    save(OUT/'poses/anchors.json',dict(canvas=SIZE,pivot=[128,192],ground=[128,179.5],ppu=32,period_ms=440,slot_ms=110,
        coordinate_system='right / down, sole y lower EXCLUSIVE edge, all upper anchors pixel indices',
        slots=SLOTS,frames=rows))
    with (OUT/'poses/feet.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow('source_ms pose_id plant contacts heel_R_x heel_R_y ball_R_x ball_R_y heel_L_x heel_L_y ball_L_x ball_L_y'.split())
        for r in rows:
            w.writerow([r['t_ms'],r['pose_id'],r['plant'],'|'.join(r['contacts']),*[v for n in ('heel.R','ball.R','heel.L','ball.L') for v in r['measured'][n]]])
    short()
    print('44 complete sets + 440 short direction variants')
