"""The F1 interface is a snapped copy of H9's fixed-camera, re-opened poses."""
import csv, json, math, sys
from pathlib import Path

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parents[1]
H9 = OUT.parent
H7 = H9.parent / 'H7/v02'
ROOT = H9.parents[4]
SRC = json.loads((H9/'samples.json').read_text('utf8'))['ms']
with (H9/'frames.csv').open(encoding='utf8') as f:
    ROWS = {int(row['source_frame']):row for row in csv.DictReader(f)}
TIMES = [*ROWS]
MS = {t:int(row['hold_ms']) for t, row in ROWS.items()}
GEOM = {t: {k:tuple(map(round,v)) for k,v in SRC[str(t)]['game'].items()} for t in TIMES+[600]}
SLOTS = ('Head', 'Expression', 'UpperBody', 'LowerBody', 'Weapon')

# Native pixels: the 72 px profile is translated only. Settle the brow behind
# the blade on the high guard. Send it forward, one beat after the hip.
#          t   neck x,y    exposed heel lift, boot angle index
PLAN = [
    (0,   131,120, 0,0), (30,  131,121, 0,0), (65,  130,124, 0,0),
    (76,  129,124, 0,0), (105, 127,125, 0,0), (115, 126,125, 0,0),
    (137, 124,124, 0,0), (160, 120,123, 0,0), (185, 117,122, 0,0),
    (215, 113,121, 0,0), (235, 113,121, 0,0), (256, 113,121, 0,0),
    (280, 116,120, 1,1), (294, 120,120, 1,1), (307, 127,121, 1,1),
    (317, 132,122, 1,1), (334, 141,126, 2,2), (343, 145,128, 2,2),
    (353, 147,130, 2,2), (369, 149,132, 2,3), (383, 150,133, 2,3),
    (395, 150,134, 2,3), (420, 150,134, 2,3), (447, 149,133, 2,3),
    (477, 146,132, 1,2), (502, 143,130, 1,2), (526, 139,127, 1,1),
    (550, 136,124, 1,1), (575, 133,122, 0,0), (600, 131,120, 0,0),
]
assert [p[0] for p in PLAN] == TIMES+[600]
POSE = {t:((x,y),rise,angle) for t,x,y,rise,angle in PLAN}

def save():
    frames = []
    for t, src in ROWS.items():
        row = {k:src[k] for k in ('pose_id','source_frame','hold_ms','contacts','event','root_offset','phase','file')}
        g = GEOM[t]
        for k, v in {**g, 'pivot':(128,192), 'neck':POSE[t][0]}.items():
            row[k+'_x'],row[k+'_y'] = v
        row.update(pose_id=f'H9_B1_{t:03}',end_exclusive_ms=t+MS[t],hitstop_if_hit_ms=90 if t==343 else 0,
                   piece_dir=f'pixel/{t:03}',scale_ppu=32,
                   blade_deg=round(math.degrees(math.atan2(g['Tip'][1]-g['Guard'][1],g['Tip'][0]-g['Guard'][0])),3))
        frames.append(row)
    with (OUT/'frames.csv').open('w',encoding='utf8',newline='') as fp:
        w=csv.DictWriter(fp, fieldnames=list(frames[0]))
        w.writeheader();w.writerows(frames)
    print('Timeline:',len(frames),sum(MS.values()),'ms',GEOM[343]['Guard'],GEOM[343]['Tip'])

if __name__ == '__main__': save()
