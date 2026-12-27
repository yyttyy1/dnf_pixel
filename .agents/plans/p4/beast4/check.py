"""Validate packed frame edges, feet, visible warning and silhouette, not just filenames."""
from pathlib import Path
import hashlib, json
from PIL import Image, ImageChops

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
OUT=HERE/'Resources'/'P4'/'beast4'
source=ROOT/'.agents/tmp/m4-sound-win64/Project/Assets/Data/CombatConfig.json'
if not source.exists():
    source=ROOT/'Assets/Data/CombatConfig.json'
data=json.loads(source.read_text(encoding='utf-8-sig'))
enemies={e['id']:e for e in data['enemies'] if e['id'].startswith('court_')}
assert set(enemies)=={'court_keeper','court_mirror','court_scribe'}
assert enemies['court_keeper']['attacks']==['court_arc','court_drain','court_seal']
durations={a['id']:[a['warningMs'],a['activeMs'],a['recoveryMs']] for a in data['enemyAttacks'] if a['enemyId'] in enemies}
assert durations=={'court_arc':[1050,75,720],'court_drain':[1350,75,960],'court_seal':[1050,75,1920],
                   'court_glint':[830,75,960],'court_script':[1200,75,1150]}
expected=['court_mirror','court_scribe']+['court_keeper'+p+k for p in ('','_p2') for k in ('','_drain','_seal')]
assert sorted(p.stem for p in OUT.glob('*.png'))==sorted(expected)
rows={};signatures={};hashes=set()
for name in expected:
    f=OUT/(name+'.png')
    w,h=(256,224) if name.startswith('court_keeper') else (128,128)
    img=Image.open(f)
    assert img.mode=='RGBA' and img.size==(w*8,h*6)
    assert set(img.getchannel('A').getdata() if not hasattr(img,'get_flattened_data') else img.getchannel('A').get_flattened_data())=={0,255}
    assert len(img.getcolors(128))<32
    seq=[];margin=256
    for j in range(6):
        row=set()
        for i in range(8):
            tile=img.crop((i*w,j*h,i*w+w,j*h+h))
            digest=hashlib.sha256(tile.tobytes()).hexdigest()
            hashes.add(digest);row.add(digest)
            alpha=tile.getchannel('A')
            l,t,r,b=alpha.getbbox();margin=min(margin,l,t,w-r,h-b)
            assert b==h-12 and margin>=2,(name,i,j,l,t,r,b)
            assert alpha.crop((w//2-42,h-13,w//2+42,h-12)).getbbox(),(name,i,j)
            seq.append(alpha)
        assert len(row)==8,(name,j)
    assert ImageChops.difference(seq[0],seq[23]).histogram()[255]>400,name
    signatures[name]=seq[23]
    rows[name]={'cell':[w,h],'edge_padding_min':margin,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
overlaps={}
for ix,a in enumerate(expected[2:]):
    for b in expected[2:2+ix]:
        # 1 = identical silhouettes, 0 = disjoint; use only alpha, deliberately ignore palette.
        x,y=signatures[a],signatures[b]
        coverage=ImageChops.darker(x,y).histogram()[255]/ImageChops.lighter(x,y).histogram()[255]
        assert coverage<.95,(a,b,coverage)
        overlaps[a+'/'+b]=round(coverage,3)
report={'sheets':rows,'timing_ms':durations,'cells':len(rows)*48,'distinct_cells':len(hashes),'warning_silhouette_ious':overlaps}
(HERE/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print('OK:',len(rows),'sheets,',len(rows)*48,'frames,',len(hashes),'distinct, max silhouette overlap',max(overlaps.values()))
