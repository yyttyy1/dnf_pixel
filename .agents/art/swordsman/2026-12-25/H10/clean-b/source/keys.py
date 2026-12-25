"""B1 guard exposure sheet. Source frames are milliseconds on the H10 rig."""
import json, csv
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
RIG = OUT.parent
BASE = RIG.parent / 'H7/v02'
NAMES = ('Head','Expression','UpperBody','LowerBody','Weapon')
TIMES = {'perfect':(0,150), 'guard':(150,160), 'recovery':(310,100), 'exit':(410,0)}
# A profile wider than the maquette needs clearance from the rising sword. Lean
# behind the near shoulder, then let the head lead the release by one drawing.
# time: dx,dy of B1 head; near shoulder x,y; pelvis shift; elbow correction y.
KEYS = {
    0: (-8,0, 125,124, -3,0, 1),
   20: (-11,0,125,124, -3,0, 1),
   40: (-13,1,125,125, -2,1, 1),
   60: (-14,2,125,126, -2,1, 1),
   80: (-15,2,125,126, -2,2, 1),
  110: (-16,2,124,126, -3,2, 1),
  130: (-17,2,123,126, -4,2, 1),
  150: (-18,2,122,126, -4,2, 1),
  180: (-18,2,121,126, -5,2, 1),
  210: (-18,2,121,126, -5,2, 1),
  240: (-18,2,121,126, -5,2, 1),
  270: (-18,2,121,126, -5,2, 1),
  310: (-18,2,121,126, -5,2, 1),
  330: (-16,1,122,125, -4,1, 1),
  350: (-13,1,123,125, -4,0, 1),
  370: (-10,0,124,124, -3,0, 1),
  390: (-8,0, 125,124, -3,0, 1),
  410: (-8,0, 125,124, -3,0, 1),
}

def save(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def anchors():
    readings = json.loads((RIG/'samples.json').read_bytes())
    records = []
    for spec in csv.DictReader((RIG/'frames.csv').read_text(encoding='utf-8-sig').splitlines()):
        t = int(spec['source_frame'])
        segment = spec['segment']
        start,duration = TIMES[segment]
        screen = readings[t]['screen']
        def pos(key): return list(map(round,screen[key]))
        dx,dy,sx,sy,hx,hy,ey = KEYS[t]
        points = {k: pos(k) for k in ('Grip_Main','Grip_Off','Pommel','Guard','Tip')}
        points.update({'ball.R':[125,180], 'ball.L':[145,179], 'heel.R':[114,180], 'heel.L':[135,179]})
        anchors = {'near_eye':[155+dx,105+dy],'neck':[136+dx,120+dy],
                   'shoulder.R':[sx,sy], 'elbow.R':[pos('elbow.R')[0],pos('elbow.R')[1]+ey],
                   'elbow.L':pos('elbow.L'), 'waist':[131+hx,143+hy],
                   'knee.R':pos('knee.R'), 'knee.L':pos('knee.L')}
        records.append(dict(pose_id='H10-B1-'+spec['pose_id'],source_frame=t,hold_ms=int(spec['hold_ms']),
                segment=segment,segment_ms=t-start,segment_duration_ms=duration,
                phase='raise' if t<80 else 'brace' if t<310 else 'yield' if t<370 else 'return',
                guard=segment in ('perfect','guard'), perfect=segment=='perfect',
                contacts=spec['contacts'],event=spec['event'],root_offset=[0,0],
                measured=points,art_anchors=anchors,blade_pitch_deg=float(spec['pitch_deg']),
                file=f'pixel/{t:03}.png',parts=f'pixel/{t:03}/',masks=f'pixel/{t:03}/masks/'))
    return dict(version='H10-clean-b',identity='H7/v02/B1',canvas=[256,192],pivot=[128,192],ppu=32,
                convention='right; x right, y down; full-frame pixel indices, mirrored x=255-x; soles are bottom-exclusive y; ground at 179.5',
                layers=NAMES,clock='SegmentId + ActionProgress; step, no interpolation; exit is not an exposure',
                duration_ms=410,frames=records)

if __name__=='__main__': save(OUT/'anchors.json',anchors())
