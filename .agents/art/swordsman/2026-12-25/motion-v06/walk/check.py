"""Inspect the stored single-handed walk sample on its spatial and temporal grids."""
import json, math
from PIL import Image
from walk import HERE, N, MS, PITCH, render, stage, BACK

meta=json.loads((HERE/'clock.json').read_text(encoding='utf8'))
checks=[]; frames=[]; distances=[]
thumbs=Image.new('RGB',(6*128,4*152),BACK)
detail=Image.new('RGB',(4*101,6*68),'#222b40')
with Image.open(HERE/'real.gif') as film:
    assert film.n_frames==N and film.info['loop']==0
    for f,row in enumerate(meta['timeline']):
        actor=Image.open(HERE/row['path']).convert('RGBA')
        raw,anchor,(boots,sword,grip,body)=render(f)
        assert actor.tobytes()==raw.tobytes() and actor.size==(256,192)
        assert set(actor.getchannel('A').tobytes())=={0,255}
        assert row['start_ms']==f*MS and row['travel_x']==f*PITCH
        assert row['anchors']==json.loads(json.dumps(anchor))
        film.seek(f)
        assert film.info['duration']==MS and film.convert('RGB').tobytes()==stage(actor).resize(film.size,0).tobytes()
        x,y=anchor['Grip_Main']
        assert sword.getpixel((x,y))[3] and grip.getpixel((x,y))[3]
        assert actor.getpixel((x,y))==grip.getpixel((x,y)) and anchor['Grip_Off'] is None
        assert actor.getpixel(anchor['Tip'])==sword.getpixel(anchor['Tip'])
        assert sword.getbbox()[3]<179
        distances.append(math.dist(anchor['Guard'],anchor['Tip']))
        support={}
        for side,foot in anchor['feet'].items():
            gy=180 if side=='R' else 179
            assert boots[side].getbbox()[3]<=gy
            points={}
            for part in ('heel','ball'):
                px,py=foot[part]
                if py!=gy:continue
                sample=boots[side].getpixel((px,py-1))
                assert sample[3] and actor.getpixel((px,py-1))==sample
                points[part]=px+row['travel_x']
            assert bool(points)==bool(foot['contact'])
            if points:support[side]=points
        assert support
        checks.append(dict(frame=f,body=body.getbbox(),eye=anchor['near_eye'],
                           tip=anchor['Tip'],tip_gap_px=179-sword.getbbox()[3],support=support))
        frames.append(actor)
        thumbs.paste(stage(actor,(78,37,206,189)),(128*(f%6),152*(f//6)))
        detail.paste(stage(actor,(95,115,194,182)),(101*(f%4),68*(f//4)))

assert frames[0].tobytes()==render(N)[0].tobytes()
assert len({im.tobytes() for im in frames})==N
for i,right in enumerate(checks):
    left=checks[(i-1)%N]
    offset=N*PITCH if i==0 else 0
    for leg,points in right['support'].items():
        for key,x in points.items():
            previous=left['support'].get(leg,{}).get(key)
            if previous is not None:assert previous==x+offset
def change(fn):return max(math.dist(fn(row),fn(checks[i-1])) for i,row in enumerate(checks))
report=dict(unique_poses=N,decoded_gif_ms=N*MS,alpha=[0,255],holding_poses=N,
            slide_on_ground_px=0,both_feet_grounded=sum(len(r['support'])==2 for r in checks),
            min_tip_clearance_px=min(r['tip_gap_px'] for r in checks),
            projected_blade_length_px=[min(distances),max(distances)],
            max_body_height_delta=change(lambda r:[r['body'][3]-r['body'][1]]),
            max_body_width_delta=change(lambda r:[r['body'][2]-r['body'][0]]),
            max_eye_delta=change(lambda r:r['eye']),max_tip_delta=change(lambda r:r['tip']))
print(report)
assert report['max_body_height_delta']<=3 and report['max_body_width_delta']<=4
assert report['max_eye_delta']<=4 and report['max_tip_delta']<=5
thumbs.save(HERE/'native.png')
detail.resize((1616,1632),0).save(HERE/'detail.png')
(HERE/'checks.json').write_text(json.dumps(dict(summary=report,frames=checks),indent=2)+'\n',encoding='utf8')
