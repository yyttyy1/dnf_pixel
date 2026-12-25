"""Read back the review files; inspect grip, contact, cycle and palette fidelity."""
from math import dist
import json, csv
from PIL import Image, ImageChops
import run

root=run.OUT
data=json.loads((root/'anchors.json').read_text('utf8'))
rows=data['frames']
with (root/'timeline.csv').open(encoding='utf8') as f: clock=list(csv.DictReader(f))
floor={'R':180,'L':179}
g=Image.open(root/'real.gif')
assert g.n_frames==len(rows)==len(clock)==14 and g.info['loop']==0
elapsed=0
support={}
flight=[]
blade_lengths=[]
all_frames=[]
for i,(row,slot) in enumerate(zip(rows,clock)):
    g.seek(i)
    assert elapsed==row['t_ms']==int(slot['t_ms'])
    assert g.info['duration']==row['hold_ms']==int(slot['hold_ms'])
    elapsed+=g.info['duration']
    p=Image.open(root/row['frame'])
    assert p.size==(256,192) and p.mode=='RGBA'
    assert {v for _,v in p.getchannel('A').getcolors()}=={0,255}
    expected,_,boots,sword,fist=run.draw(i)
    assert p.tobytes()==expected.tobytes()
    assert g.convert('RGB').tobytes()==run.display(p).resize(g.size,run.N).tobytes()
    all_frames.append(p.tobytes())
    a=row['anchors']
    grip=a['Grip_Main']
    assert a['hand.R']==grip and a['Grip_Off'] is None
    assert fist.getpixel(grip)==p.getpixel(grip) and fist.getpixel(grip)[3]==255
    assert all(sword.getpixel(a[k])[3]==255 for k in ('Guard','Grip_Main','Pommel','Tip'))
    assert dist(a['hand.L'],grip)>18 and not sword.getpixel(a['hand.L'])[3]
    blade_lengths.append(dist(a['Guard'],a['Tip']))
    planted=[]
    for s,boot in boots.items():
        assert not ImageChops.multiply(boot.getchannel('A'),sword.getchannel('A')).getbbox()
        bottom=boot.getbbox()[3]
        assert bottom==row['sole_bottom_exclusive'][s]<=floor[s]
        if bottom==floor[s]:planted.append(s)
    assert planted==([] if row['plant']=='air' else [row['plant']])
    if not planted:flight.append(row['t_ms'])
    assert p.getbbox()[3]==max(row['sole_bottom_exclusive'].values())
    for name in row['contacts']:
        s=name[-1]
        x,y=a[name]
        assert y==floor[s] and boots[s].getpixel((x,y-1))[3]==p.getpixel((x,y-1))[3]==255
        support.setdefault(name,[]).append(x+10*i)
assert len(set(all_frames))==14 and run.draw(14)[0].tobytes()==all_frames[0]
assert elapsed==data['period_ms']==420
assert all(len(v)>=3 and max(v)==min(v) for v in support.values()) and len(support)==4
assert flight==[150,180,360,390]
assert all(abs(v-58)<1 for v in blade_lengths)
report=dict(unique_poses=len(set(all_frames)),period_ms=elapsed,airborne_ms=flight,
    right_grip_and_blade_visible_frames=14,sword_boot_overlap_px=0,
    blade_length_px_min_max=[round(f(blade_lengths),2) for f in (min,max)],
    contact_world_x_samples=support,display_gif_pixel_diff=0,wrap_t_equals_zero=True)
(root/'checks.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
print(report)
