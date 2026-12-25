"""Read the exported bytes back; verify frame timing, straight alpha, source bindings."""
import json,hashlib
from PIL import Image,ImageSequence
from layout import BASE, CHECK, U1, I1, CLIPS, ITEMS, data, cel
ROOT=BASE.parents[3]

def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
report={'clips':{},'previews':{},'inputs':{},'sheets':{}}
for key,m in CLIPS.items():
    img=Image.open(BASE/'sheets'/(key+'.png'))
    index=json.loads((BASE/'sheets'/(key+'.json')).read_text('utf-8'))
    assert index['meta']['pixelfx']['pivot']==m['origin']
    assert img.mode=='RGBA' and len(index['frames'])==len(list((BASE/'png'/key).glob('*.png')))==m['frames']
    boxes=[]
    for i,part in enumerate(index['frames']):
        frame=cel(key,i);x,y,w,h=(part['frame'][k] for k in ('x','y','w','h'))
        assert list(frame.size)==[w,h]==m['size'] and part['duration']==50
        assert frame.mode==img.mode and frame.tobytes()==img.crop((x,y,x+w,y+h)).tobytes()
        bounds=frame.getchannel('A').getbbox()
        assert bool(bounds)==(i+1<m['frames'])
        if bounds:
            a,b,c,d=bounds;assert 0<a<c<w and 0<b<d<h
            boxes.append(bounds)
    report['clips'][key]={'verified':len(boxes)+1,'nonEmpty':len(boxes),'alphaBounds':boxes}
    report['sheets'][key]=sha(BASE/'sheets'/(key+'.png'))

for name,delay in [('normal',50),('slow',200)]:
    gif=Image.open(CHECK/(name+'.gif'))
    delays=[frame.info['duration'] for frame in ImageSequence.Iterator(gif)]
    assert sum(delays)==26*delay and all(d%delay==0 for d in delays)
    report['previews'][name]={'size':gif.size,'delayMs':delays}

for name in ['DropTable','Recipe','Enhancement','Item','CharacterProgression','DungeonRoom']:
    report['inputs'][name]=sha(ROOT/'Config'/(name+'.csv'))
for path in [U1/'ui.json',U1/'png'/'bell-clasp.png',U1/'png'/'panel.png',U1/'png'/'well.png',
             *(I1/'png'/(item+'.png') for item in ('windstep_boots','tempered_blade','worn_sword','iron_ore',
                'ash_wood','bell_cord','frame_common','frame_rare','frame_epic'))]:
    report['inputs'][path.relative_to(BASE.parent).as_posix()]=sha(path)
assert all(r['FirstClearOnly']=='1' for r in data('DropTable'))
assert all(r['Repeatable']=='0' for r in data('Recipe'))
assert [r['SuccessChance'] for r in data('Enhancement')]==['1.00','0.75','0.50']
assert all(r['FailureLoss']=='materials_only' for r in data('Enhancement'))

# Verify only this illustration against the existing deterministic game loot roll.
mask=(1<<64)-1
v=20261224+int(data('DungeonRoom')[0]['SeedSalt'])+7919
v=(v+0x9E3779B97F4A7C15)&mask
v=((v^(v>>30))*0xBF58476D1CE4E5B9)&mask
v=((v^(v>>27))*0x94D049BB133111EB)&mask
roll=((v^(v>>31))%1000000)/10000
items=[r for r in data('DropTable') if r['Room']=='1']
assert [(r['Entry'],r['Quantity']) for r in items if r['Guarantee']=='1']==[('xp','60'),('iron_ore','3'),('bell_cord','1')]
assert [r['Weight'] for r in items if r['Guarantee']=='0']==['60','25','15']
assert 60<=roll<85 and items[4]['Entry']=='windstep_boots'
report['illustration']={'floor':1,'exampleRoll':roll,'randomItem':items[4]['Entry']}
report['verifiedFrames']=sum(r['verified'] for r in report['clips'].values())
(CHECK/'audit.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),'utf-8')
print('verified:',report['verifiedFrames'],'frames;',len(CLIPS),'clips; roll:',roll)
