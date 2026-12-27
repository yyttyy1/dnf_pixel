"""Read back each Unity rect; check the P05 data contract against J16 (no engine launch)."""
import csv, json, math
from PIL import Image
from bake import OUT, PROJECT, BASE, CONFIG, frames, sha

def rows(name,key):
    with (PROJECT/'Config/Campaign'/name).open(encoding='utf-8-sig',newline='') as f:
        return {i[key]:i for i in csv.DictReader(f)}

def main():
    attacks=rows('EnemyAttacks.csv','id')
    rules=rows('RiftRules.csv','instanceId')
    assert [int(rules[x]['drainMp']) for x in ('c3-01-post','c3-03-far','c3-04-boss')]==[36,48,70]
    files=PROJECT/'Assets/Campaign/Runtime'
    rift=(files/'Combat/RiftBattle.cs').read_text(encoding='utf8')
    assert 'CombatEventType.MpDrained, enemy.InstanceId, "player", drained, X, Y, attack.id' in rift
    assert 'CombatEventType.Interrupted, "player", boss.InstanceId, 0, boss.X, boss.Y, "rift_rebound"' in rift
    assert 'item.StateDurationMs = 680' in rift and 'RiftStamp ? 760 : 990' in rift
    assert 'Panel(22,634,1236,36)' in (files/'Adventure/CampaignHud.cs').read_text(encoding='utf8')
    assert 'Front = 582' in (files/'Combat/BattleSimulation.cs').read_text(encoding='utf8')
    paths=OUT/'rift.png',OUT/'rift.json'
    im=Image.open(paths[0]); data=json.loads(paths[1].read_bytes())
    w,h,cols=data['frameWidth'],data['frameHeight'],data['columns']
    assert im.mode=='RGBA' and im.width==w*cols and im.height%h==0
    clips={c['id']:c for c in data['clips']}
    assert len(clips)==len(data['clips'])==4
    assert clips['brine_ram']['durationMs']==int(attacks['rift_hammer']['activeMs'])
    assert clips['lock_reverse']['detail']=='rift_rebound'
    assert clips['rill_draw']['positiveDamageOnly'] and set(clips['rill_draw']['detail'].split('|'))=={
        r['mainAttackId'] for r in rules.values() if float(r['drainMp'])>0}
    seen=set(); fingerprints=set()
    for name,event,detail,anchor,n,fps in CONFIG:
        c=clips[name.replace('-','_')]
        assert (c['event'],c['detail'],c['anchor'],c['count'],c['fps'])==(event,detail,anchor,n,fps)
        assert c['durationMs']==round(n*1000/fps) and not c['loop']
        src,tiles=frames(name)
        assert src['pivot']==[c['pivotX'],c['pivotY']] and c['pivotX']*2==w
        y0=1000; y1=-1000
        for i,a in enumerate(tiles):
            assert abs(c['frameStartMs'][i]-i*1000/fps)<1e-5
            f=c['start']+i; assert f not in seen; seen.add(f)
            x=(f%cols)*w; bottom=im.height-(f//cols+1)*h
            b=im.crop((x,im.height-bottom-h,x+w,im.height-bottom))
            assert a.tobytes()==b.tobytes(),(name,i)
            assert b.getextrema()[3]==(0,255)
            l,t,r,u=b.getbbox(); assert l>0 and t>0 and r<w and u<h
            y0=min(y0,t-c['pivotY']); y1=max(y1,u-c['pivotY'])
            fingerprints.add(b.tobytes())
        hud=math.ceil((582+y1)*720/672)
        assert y0>-194 and y1<=0 and hud<634
        print(f'{name} {n} frames, Y [{y0},{y1}), HUD clearance >= {634-hud}px')
    assert seen==set(range(cols*im.height//h)) and len(seen)==len(fingerprints)==42
    assert Image.open(BASE/'shore.png').size==(1280,720) and Image.open(BASE/'proof.png').size==(1384,1240)
    for path in paths: print(path.name,sha(path))
    print('PASS: all 42 unique cells match the original RGBA pixels; no blank cells or unclaimed cells.')

if __name__=='__main__': main()
