"""Verify the delivered PNGs and timings as decoded from disk, against project data."""
import csv,hashlib,json
from PIL import Image, ImageChops, ImageSequence
from paint import BASE,ROOT,H7


def table(file):
    with file.open('r',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


data=json.loads((BASE/'manifest.json').read_text('utf-8'))
att=next(r for r in table(ROOT/'Config/EnemyAttack.csv') if r['Id']==data['attack_id'])
enemy=next(r for r in table(ROOT/'Config/Enemy.csv') if r['Id']==data['enemy_id'])
assert att['EnemyId']==enemy['Id'] and enemy['Attacks']==att['Id']
scale=json.loads((H7/'scale.json').read_text('utf-8'))
assert scale['ppu']==data['ppu'] and scale['idle_canvas']==data['canvas']
assert scale['idle_boot_bottom_exclusive']['R']==data['anchor'][1]
actual={}; held=[]; borders=[]
for path,sha in data['hashes'].items():
    assert hashlib.sha256((BASE/path).read_bytes()).hexdigest()==sha
    im=Image.open(BASE/path); assert im.mode=='RGBA'
    assert im.size==((28,28) if path.startswith('props/stone') else (128,128))
    l,t,r,b=im.getbbox(); borders.append(min(l,t,im.width-r,im.height-b))
    assert borders[-1]>=1 and im.getchannel('A').getextrema()[0]==0
    if path.startswith('frames/'):
        assert b<=116 and (b==116 or path.startswith('frames/death')),(path,b)
        assert set(im.getchannel('A').tobytes())=={0,255}
stone=Image.open(BASE/'props/stone_00.png');assert stone.getbbox()[3]==24
timing=table(BASE/'timing.csv');durations={};last=None
for row in timing:
    clip=row['clip'];t=int(row['start_ms']);d=int(row['hold_ms'])
    assert t==durations.get(clip,0) and int(row['end_ms'])==t+d and d>0
    durations[clip]=t+d
    if clip!='attack':continue
    key=row['state']; actual[key]=actual.get(key,0)+d
    if row['rock']=='in_hand':
        x,y=int(row['rock_x']),int(row['rock_y']);last=(x,y)
        a=Image.new('L',(128,128));a.paste(stone.getchannel('A'),(x-14,y-14))
        thumb=Image.open(BASE/row['thumb']).getchannel('A');body=Image.open(BASE/row['source_frame']).getchannel('A')
        assert ImageChops.multiply(a,body).getbbox() and ImageChops.multiply(thumb,body).getbbox()
        held.append(ImageChops.multiply(a,thumb).histogram()[255]);assert held[-1]>0
    if row['rock']=='release':
        assert t==450 and last==tuple(data['rock']['release_center'])==(int(row['rock_x']),int(row['rock_y']))
        assert [int(row['hand_x']),int(row['hand_y'])]==data['rock']['release_hand']
    if row['rock']=='land':assert t==750 and d==1
assert list(actual.values())==[int(att[k]) for k in ('WarningMs','ActiveMs','RecoveryMs')]==data['phases_ms']
assert durations==data['duration_ms']
decoded={}
for fn,multiplier in [('throw.png',1),('throw-slow.png',4)]:
    ts=0; contact=False
    for frame in ImageSequence.Iterator(Image.open(BASE/'review'/fn)):
        d=frame.info['duration']; assert d>0
        if ts==750*multiplier:
            assert d==multiplier
            # Review feet (364,166), locked point (74,181). Compare the full opaque rock at ground contact.
            patch=frame.convert('RGB').crop((60,157,88,185))
            delta=ImageChops.difference(patch,stone.convert('RGB'))
            assert not ImageChops.multiply(delta,stone.getchannel('A').convert('RGB')).getbbox()
            contact=True
        ts+=d
    assert ts==1101*multiplier and contact
    decoded[fn]=int(ts)
report=dict(result='pass',png_count=len(borders),min_transparent_border=min(borders),body_poses=len(timing),durations_ms=durations,
            phases_ms=actual,held_frame_count=len(held),min_thumb_rock_overlap_px=min(held),release_center_left=last,
            apng_decoded_duration_ms=decoded,review_contact_px=[74,181],checks='RGBA, borders, file hashes, ground, source config, H7, contiguous timing, grip overlap, APNG exact landing pixels and 1ms. Offline only.')
(BASE/'review/check.json').write_text(json.dumps(report,indent=2)+'\n','utf-8')
print(report)
