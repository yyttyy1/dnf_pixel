"""Confirm every output cell against the independent pixelfx PNG and the J16 scenario captures."""
from hashlib import sha256
import json, csv
from PIL import Image
from proof import assets, sheet, spec, frames, effects, select, events, BASE, PACKAGE, TEMP, W,H,C

def digest(path): return sha256(path.read_bytes()).hexdigest()

assert sheet.mode=='RGBA' and sheet.size==(W*C,9*H) and max(sheet.size)<=2048
assert spec['filterMode']=='Point' and not spec['mipmaps'] and spec['ppu']==32
assert spec['compression']=='Uncompressed' and spec['wrapMode']=='Clamp'
expected={'cart':('mine_cart','source'),'tip':('mine_ore','source'),'ore':('mine_ore','target'),
          'hammer':('mine_hammer','target'),'steam':('mine_vent','source'),
          'pin':('mine.pin','point'),'recoil':('mine.recoil','source')}
assert {c['id']:(c['detail'],c['anchor'])for c in spec['clips']}==expected
used=set(); signatures=set(); metrics={}
for c in spec['clips']:
    assert c['event']==('WallStunned' if c['id'] in ('pin','recoil') else 'EnemyAttack')
    ref=TEMP/'engine/records/dnf'/('mine-'+c['id'])/('mine-'+c['id'])
    data=json.loads(ref.with_suffix('.json').read_text(encoding='utf8')); src=Image.open(ref.with_suffix('.png')).convert('RGBA')
    px=data['meta']['pixelfx']
    assert px['fps']==c['fps'] and px['pivot']==[c['pivotX'],c['pivotY']] and px['frames']==c['count']+1
    assert c['durationMs']==round(1000*c['count']/c['fps'])
    area=[]
    for n in range(c['count']):
        assert c['frameStartsMs'][n]==round(n*1000/c['fps'],3)
        k=c['start']+n; assert k not in used; used.add(k)
        l,t=k%C*W,k//C*H
        tile=sheet.crop((l,t,l+W,t+H)); alpha=tile.getchannel('A'); box=alpha.getbbox()
        assert box and min(box[:2])>=2 and box[2]<=W-2 and box[3]<=H-2,(k,box)
        assert sum(alpha.histogram()[1:255])>0
        area.append(sum(alpha.histogram()[1:])); signatures.add(sha256(tile.tobytes()).hexdigest())
        rec=data['frames'][n]['frame']; x,y=rec['x'],rec['y']
        assert tile.tobytes()==src.crop((x,y,x+W,y+H)).tobytes()
    metrics[c['id']]=dict(minVisible=min(area),maxVisible=max(area))
assert used==set(range(68)) and len(signatures)==68
assert sheet.crop((4*W,8*H,8*W,9*H)).getbbox() is None
assert not list(effects(select('Jumped',1516))) # target circle hasn't been resolved yet
assert [v[0] for v in effects(select('Jumped',1520))]==['hammer']
assert not list(effects(select('Jumped',1536))) # already on the next telegraph
assert [v[0] for v in effects(select('carts',184))]==['cart','tip','ore']
assert {v[0]for f in frames for v in effects(f)}==set(expected)
log=[]
for route in ('A','B'):
    for name in ('phase','interrupt','Jumped','Parried','Escaped','Blocked','BackTurned','Scalded'):
        key='C2-'+route+'-pit-guard-'+name
        stream=[e for e in events if e['case']==key]; snaps=[f for f in frames if f['id']==key]
        stages={f['name']:f for f in snaps if f['name']!='fx'}
        def point(name): return [v[0] for v in effects(stages[name])]
        if name=='phase':
            assert point('chain')==['pin'] and stages['chain']['MinePinY']==(450 if route=='A' else 556)
        elif name=='interrupt':
            assert not point('interrupt')
            assert not any(e['detail'] in ('mine_vent','mine.recoil') for e in stream)
        else:
            assert point('impact')==['steam'] and stages['impact']['response']==name
            win=name in ('Jumped','Parried')
            assert sum(e['signal']=='WallStunned' and e['detail']=='mine.recoil' for e in stream)==int(win)
            if win: assert point('open')==['recoil']
        for ph in ('impact','chain','open','safe','interrupt'):
            if ph in stages: log.append([key,stages[ph]['tick'],ph,stages[ph]['response'],'|'.join(point(ph)) or '-'])
with (PACKAGE/'cases.csv').open('w',encoding='utf8',newline='') as stream:
    writer=csv.writer(stream,lineterminator='\n'); writer.writerow(['case','tick','phase','latchedResponse','visibleClips']); writer.writerows(log)
sources=['Assets/Campaign/Runtime/'+p for p in ['Combat/MineEncounter.cs','Combat/BattleSimulation.cs','Combat/EnemyBrain.cs',
         'Features/boss2/ForemanHud.cs','Features/monsters/EnemyPose.cs','Adventure/MineCues.cs','Adventure/CombatSliceView.cs']]
sources+=['Config/Campaign/'+p+'.csv' for p in ('Enemies','EnemyAttacks','ChapterSpawns')]
sources+=['Assets/Data/Campaign.json','Assets/Resources/P4/mine/field.png','Assets/Resources/P4/mine/boss.png']
sources+=[p.relative_to(BASE).as_posix() for p in sorted((BASE/'Assets/Resources/P4/beast2').glob('*.png'))]
sources+=['Assets/Resources/P4/hero/'+p for p in ('poses.json','base.png')]
report=dict(atlas=list(sheet.size),visibleFrames=len(used),unique=len(signatures),verificationRows=len(log),
            snapshots=len(frames),clipPixels=metrics,inputs={p:digest(BASE/p) for p in sources},
            outputs={p.relative_to(PACKAGE).as_posix():digest(p) for p in [assets/'mine.png',assets/'mine.json',
                     PACKAGE/'proof.png',PACKAGE/'motion.gif',PACKAGE/'cases.csv']})
(PACKAGE/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
print('PASS',len(signatures),'original cells, 2 px margins, source comparison,',len(log),'C2 snapshot gates')
