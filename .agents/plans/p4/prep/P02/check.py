"""Read-only offline verification: python -B .agents/plans/p4/prep/P02/check.py"""
from pathlib import Path
from itertools import combinations
from PIL import Image,ImageOps
from hashlib import sha256
import json,re

P=Path(__file__).resolve().parent
ROOT=P.parents[4]
A=P/'art'
D=json.loads((A/'waymarks.json').read_text('utf8'))
S=D['sites']
doc=(ROOT/'docs/暮铃镇演变与特殊副本入口.md').read_text('utf8')
ledger=(P.parents[1]/'next/G05/Assets/Campaign/Runtime/Progression/EchoLedger.cs').read_text('utf8')
rooms=re.findall(r'C\d-\d\d',next(line for line in ledger.splitlines() if 'string[] Rooms' in line))
assert rooms==[s['destination'] for s in S[:4]]==['C1-04','C2-04','C3-04','C4-04']
assert [s['id'] for s in S]==['echo_road','echo_mine','echo_rift','echo_court','summit','home_ring','south_ring']
assert [s['destination'] for s in S[4:]]==['ENDGAME_TRIAL','dusk_town','bell_quay']
assert [s['echoIndex'] for s in S[:4]]==list(range(4))
for s in S:
    line=next(x for x in doc.splitlines() if s['id'] in x)
    def pair(x,y): return f'({x},{y})'
    assert pair(*s['interaction']) in line
    landing=next(x for x in doc.splitlines() if 'home_ring' in x) if s['id']=='south_ring' else (
        next(x for x in doc.splitlines() if 'south_ring' in x) if s['id']=='home_ring' else line)
    for pt in s['landings']:
        assert pair(*pt) in landing
        for other in S:
            if other['map']==s['landingMap']:
                assert sum((a-b)**2 for a,b in zip(pt,other['interaction']))>=other['radiusExclusive']**2
print('OK: G05 order, doc 7 centres, 11 landing points outside every local trigger')

assert len(D['frames'])==28 and len(list(A.rglob('*.png')))==30
for n in [16,24]:
    meta=D['atlas'][str(n)]
    page=Image.open(A/meta['file'])
    assert page.size==(7*n,2*n) and page.mode=='RGBA'
    assert len(page.getcolors())<64
    for x,y in ((x,y) for x in range(page.width) for y in range(page.height)):
        c=page.getpixel((x,y))
        if c[3]!=255: assert c==(0,0,0,0)
        if x%n in (0,n-1) or y%n in (0,n-1): assert not c[3]
    print(f'OK: {meta["file"]} {page.size} {len(page.getcolors())} colours including transparent, sha256={sha256((A/meta["file"]).read_bytes()).hexdigest()}')
    for row,state in enumerate(['idle','near']):
        sets=[]
        for col,s in enumerate(S):
            f,=[f for f in D['frames'] if f['id']==s['id'] and f['size']==n and f['state']==state]
            x,y,w,h=f['rect']
            assert [col*n,row*n,n,n]==f['rect'] and [col*n,(1-row)*n,n,n]==f['unityRect']
            cell=page.crop((x,y,x+w,y+h))
            assert cell.tobytes()==Image.open(A/f['file']).tobytes()
            m=cell.getchannel('A').resize((n//2,n//2),Image.Resampling.NEAREST)
            sets.append({i for i,v in enumerate(m.tobytes()) if v})
            if row:
                far=page.crop((x,0,x+w,h))
                assert sum(ImageOps.grayscale(cell).tobytes())>sum(ImageOps.grayscale(far).tobytes())
                assert all(not p or q for p,q in zip(far.getchannel('A').tobytes(),cell.getchannel('A').tobytes()))
        gap=min(len(a^b) for a,b in combinations(sets,2))
        assert gap>0
        print(f'OK: {n}px {state} 7 distinct half-size alpha masks, min XOR = {gap} pixels')

resources=ROOT/'Assets/Resources/TownV02'
idle=Image.open(resources/'Hero/base.bytes').crop((1536,768,1792,960)).resize((112,84),Image.Resampling.NEAREST)
left,_,right,_=idle.getbbox()
rx=max(56-left,right-56)
for s in S:
    x,y=s['interaction']
    u,v=s['markerCenter']
    assert [u-x,v-y]==s['markerOffset']
    assert abs(u-x)>=rx+12+s['radiusExclusive']
    if s['map']=='bell_quay': assert 12<=u<=628 and 89<=v-12 and v+12<=310
    if s['id'].endswith('_ring'): assert abs(u-x)-12>29
print(f'OK: sword idle half-width {rx}px outside near markers; both HUD bar positions and ring edges clear')

for variant in ('broken','repaired'):
    mask=(resources/(variant+'.bytes')).read_bytes()
    assert all(mask[y*1536+x]==255 for (x,y) in [(720,y) for y in range(602,729)]+[(x,602) for x in range(720,847)])
ui=D['townUI']
assert ui['overview']['target']==[160+round(846*.625),90+round(602*.625)]
g=ui['guide']
assert g['target']==[14+846*448//1536,60+602*252//864]
for dx in range(-64,65):
    for dy in range(-48,49):
        assert any(abs(dx-ox)>16 or abs(dy-oy)>16 for ox,oy in g['iconCenterOffsets'])
print('OK: both masks from spawn via (720,602), overview/guide projections, 12513 player-guide offsets')
