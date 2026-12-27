"""Re-read the packaged assets; no Unity, saves, config writes or project code needed."""
from PIL import Image, ImageChops, ImageOps, ImageSequence
from preview import meta, atlas, key, out, town, scene, proof, offsets, symbols, root
import hashlib
import math

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
log=[]
assert atlas.mode=='RGBA' and atlas.size==(640,640) and meta['pivot']==[40,60]
assert meta['maps']['dusk_town']['center']==[846,602]
assert meta['maps']['bell_quay']['center']==[320,280]
assert meta['maps']['dusk_town']['solo']==[782,602]
assert meta['maps']['bell_quay']['solo']==[320,224]
assert meta['maps']['bell_quay']['pair']==[[296,224],[344,224]]
for loc,m in meta['maps'].items():
    for p in [m['solo']]+m.get('pair',[]):
        assert math.dist(p,m['center'])>(40 if loc=='dusk_town' else 32)
    # No art at all in a disabled pass. No stone, sign or idle halo should spawn there.
    assert scene(loc,'off',0).tobytes()==scene(loc,'off',0,signed=False).tobytes()
for variant in ('broken','repaired'):
    mask=Image.frombytes('L',(1536,864),(town/(variant+'.bytes')).read_bytes())
    assert mask.crop((814,588,879,617)).getextrema()==(255,255)
    assert mask.getpixel((782,602))==255
log.append('Both TownV02 masks: 1,885 / 1,885 pad pixels walkable each. Town return foot walkable. All 4 landings outside interaction radii.')

times=[]
for state,c in meta['clips'].items():
    assert len(times)==c['first'] and c['durationMs']==c['count']*c['frameMs']
    times.extend([c['frameMs']]*c['count'])
    cells=[key(state,i) for i in range(c['count'])]
    assert all(a.tobytes()!=b.tobytes() for a,b in zip(cells,cells[1:]))
    if not c['loop']:assert key(state,c['count']).getbbox() is None
    l,r,t,b=80,0,80,0
    for cell in cells:
        a=cell.getchannel('A')
        x,y,z,w=a.getbbox(); l=min(l,x);r=max(r,z);t=min(t,y);b=max(b,w)
        assert x>0 and y>0 and z<80 and w<80
        if state=='arrive':
            # The closest two seats can be occupied at once; nonzero alpha must be disjoint.
            assert x>=16 and z<=64
        elif state in ('idle','respond'):
            assert not a.crop((28,57,53,64)).getbbox(), 'foot centre is occluded'
        for dx,dy in offsets.values():assert z-40 < dx-12
    log.append(f'{state}: {len(cells)} frames, {c["durationMs"]} ms; alpha extent x[{l-40},{r-41}] y[{t-60},{b-61}] incl.')
    # Mean change and large pixel jumps in a fixed local crop. Exclude the actual map cut.
    worst=jump=0
    for loc in meta['maps']:
        shots=[ImageOps.grayscale(scene(loc,state,i,'sword' if state=='arrive' else None,pair=False,signed=False)) for i in range(len(cells))]
        if c['loop']:shots.append(shots[0])
        for a,b in zip(shots,shots[1:]):
            delta=ImageChops.difference(a,b).histogram()
            worst=max(worst,sum(i*n for i,n in enumerate(delta))/(80*80))
            jump=max(jump,sum(delta[80:]))
    assert worst<9 and jump<320
    log.append(f'  Adjacent changes (80x80 area equivalent): peak mean |delta luma|={worst:.2f}/255; max pixels changing >=80={jump} / 6400; loops include seam.')

assert len(times)==64
apng=Image.open(proof/'motion.png')
assert apng.n_frames==64 and [f.info['duration'] for f in ImageSequence.Iterator(apng)]==times
log.append(f'APNG: {len(times)} decoded frames / {sum(times)} ms. Feet: 25x7 px clear in both loops. Arrival alpha stays within a 48 px cell across all frames.')
log.append(f'P02: {len(symbols)} review glyphs present. No intersection at specified centre offsets.')
for line in (proof/'sources.sha256').read_text('utf8').splitlines():
    sha,p=line.split('  ')
    assert digest(root/p)==sha, f'Preview source changed: {p}; refresh preview.py and check again.'
for name in ['quay.png','quay.json','review/contact.png','review/motion.png']:
    log.append(f'{digest(out/name)}  {name}')
report='\n'.join(log)+'\n'
(proof/'check.txt').write_text(report,'utf8')
print(report)
