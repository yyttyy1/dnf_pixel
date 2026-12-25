"""Generate the single file consumed by the offline viewer. No game files are produced."""
from io import BytesIO
import json, base64, hashlib
from PIL import Image
from poses import HERE, TMP, collect, contact_sheet
from tracks import parse_tracks


def atlas(bank):
    im=Image.new('RGBA',(8*224, 160*((len(bank)+7)//8)))
    cells={}
    for i,(name,(pic,hand,tip)) in enumerate(bank.items()):
        a,b,c,d=pic.getbbox()
        assert c-a<=224 and d-b<=160 and 0<a<c<256 and 0<b<d<192,(name,a,b,c,d)
        x,y=(i%8)*224,(i//8)*160
        im.paste(pic.crop((a,b,c,d)),(x,y))
        cells[name]=[x,y,c-a,d-b,a-128,b-180,hand[0]-128,hand[1]-180,tip[0]-128,tip[1]-180]
    data=BytesIO()
    im.save(data,format='PNG',optimize=True)
    return cells,base64.b64encode(data.getvalue()).decode('ascii')


def build():
    data=(HERE.parent/'sword-soul-skill-preview/candidates.json').read_bytes()
    active={s['id']:s for s in json.loads(data)['candidates'] if s.get('phases')}
    bank,grand=collect()
    contact_sheet(bank)
    tracks=parse_tracks(grand)
    assert len(active)==30 and active.keys()==tracks.keys()
    cells,png=atlas(bank)
    output=[]
    for key,rows in tracks.items():
        skill=active[key]
        end=skill['totalMs']
        times=[r[0] for r in rows]
        assert times==sorted(set(times)) and 0==times[0]<times[-1]<=end,key
        keys=[]
        for (t,name,dx,h),stop in zip(rows,times[1:]+[end]):
            x,y=186+dx,259-h
            _,_,w,b,ax,ay,gx,gy,tx,ty=cells[name]
            assert 0<=x+ax<x+ax+w<=640 and 40<=y+ay<y+ay+b<=284,(key,t,name)
            keys.append([t,stop-t,name,x,y,x+gx,y+gy,x+tx,y+ty])
        phases=skill['phases']
        events=[]
        for e in skill['events']:
            p=phases[e['segmentIndex']-1]
            events.append(dict(ms=round(p['startMs']+e['at']*p['durationMs'],5),**e))
        windows=[[p['startMs']+p['durationMs']-p['cancelWindowMs'],p['startMs']+p['durationMs']]
                 for p in phases if p['cancelWindowMs']]
        output.append(dict(group_id=key,skill_name=skill['name'],awakening=False,states=phases,
            total_ms=end,contacts=keys,events=events,cancel_windows=windows,limits=skill['limits']))
    manifest=dict(source_sha256=hashlib.sha256(data).hexdigest(),facing='right; left is scene reflection',
        timebase='milliseconds, held cels',contact_fields='ms holdMs pose footX footY handX handY tipX tipY',groups=output)
    (HERE/'motion.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
    runtime=HERE/'controller.js'
    if runtime.exists():
        code=runtime.read_text('utf8').replace('/*PAYLOAD*/',json.dumps(dict(tracks=tracks,cells=cells,png=png),separators=(',',':')))
        (HERE/'runtime.js').write_text(code,encoding='utf8')
    print(len(tracks),'groups;',len(bank),'poses;',sum(map(len,tracks.values())),'cels')


if __name__=='__main__':
    build()
