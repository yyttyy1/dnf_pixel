"""Recompose the S1-dependent F3 previews. Original art, timings and v01 evidence stay read-only."""
import sys
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageChops, ImageOps

D=Path(__file__).resolve().parent
F=D.parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(F))
import review as r

def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def key(file):return file.relative_to(r.ROOT).as_posix()
def sources(file):
    r.inputs[key(file)]=sha(file)
    return file
def diff(a,b):
    change=ImageChops.difference(a.convert('RGBA'),b.convert('RGBA'))
    mask=Image.new('L',a.size)
    for ch in change.split():mask=ImageChops.lighter(mask,ch)
    return a.width*a.height-mask.histogram()[0],mask.getbbox()

r.OUT=D/'review'
r.OUT.mkdir(exist_ok=True)
s1=r.P/'S1'
stages=json.loads(sources(s1/'manifest.json').read_text('utf8'))['variants']
old=json.loads(sources(F/'audit.json').read_text('utf8'))
for fname in ('review.py','manifest.json'):sources(F/fname)
for clip in r.C.values():sources(F/clip['image'])
for k in old['inputSha256']:
    assert k in r.inputs or sha(r.ROOT/k)==old['inputSha256'][k],k
    if k not in r.inputs:r.inputs[k]=old['inputSha256'][k]

probes=(('battle_mountain',r.mountain,r.watch,600,False,380),
        ('battle_mountain_pair',r.pair,r.stone,600,False,306),
        ('battle_mountain_sentry',r.sentry,r.wall,510,True,658))
check={}
sheet=Image.new('RGB',(1080,1000),'#211d2b')
for index,(variant,stage,name,t,mirror,x) in enumerate(probes):
    spec=stages[variant]
    path=s1/'preview'/(variant+'.png')
    assert stage.size==(1194,672) and sha(path)==spec['sha256']==r.inputs[key(path)]
    rec=Image.new('RGBA',stage.size)
    for layer in spec['layers']:
        rec.alpha_composite(r.img(s1/'layers'/(layer+'.png')))
    assert rec.tobytes()==stage.tobytes(),variant
    frame=r.test_frame(name,t,flip=mirror,stage=stage)
    image=(name if index<2 else 'sentry')+'.png'
    frame.save(r.OUT/image)
    n,box=diff(frame,Image.open(sources(F/'review'/image)))
    # Re-render FX and actors over transparency to ensure changed pixels are only the visible background.
    overlay=r.test_frame(name,t,flip=mirror,stage=Image.new('RGBA',stage.size))
    changedOpaque=diff(Image.composite(frame,r.img(F/'review'/image),overlay.getchannel('A').point(lambda a:255 if a==255 else 0)),r.img(F/'review'/image))[0]
    assert changedOpaque==0
    check[variant]={'layersVerified':len(spec['layers']),'frame':image,'t':t,'changedPixels':n,'changedBounds':box,'opaqueForegroundDifferences':changedOpaque}
    tile=frame.crop((x,245,x+536,569))
    sheet.paste(tile,(0,338*index))
    sheet.paste(ImageOps.grayscale(tile),(544,338*index))
sheet.save(r.OUT/'s1.png')
print(check)

# Only affected panels are replaced; the four S2 panels remain exactly as in v01.
contacts=Image.open(sources(F/'review/contacts.png')).convert('RGBA')
for j,(variant,stage,name,t,mirror,x) in enumerate(probes[:2]):
    frame=Image.open(r.OUT/check[variant]['frame'])
    contacts.paste(frame.crop((x,246,x+536,568)),(12+544*j,80))
contacts.save(r.OUT/'contacts.png')
identical=[]
for fn,file in ((r.gauge,'range.png'),(r.accessibility,'shapes.png')):
    fn()
    if diff(Image.open(r.OUT/file),Image.open(sources(F/'review'/file)))[0]==0:
        identical.append(file)
        (r.OUT/file).unlink()

frames=[]
holds=[]
movie=Image.open(sources(F/'review/native.apng'))
for j in range(movie.n_frames):
    movie.seek(j)
    page=movie.convert('RGB')
    base=page.copy()
    for col,(_,stage,name,_,mirror,x) in enumerate(probes[:2]):
        tile=r.test_frame(name,sum(holds),flip=mirror,stage=stage).crop((x,245,x+536,569))
        page.paste(tile,(542*col,0))
    bounds=ImageChops.difference(page,base).getbbox()
    assert bounds and bounds[1]>=400-245 and bounds[3]<=412-245,(j,bounds)
    frames.append(page)
    holds.append(int(movie.info['duration']))
assert sum(holds)==1600
durations={}
for title,scale in [('native',1),('slow',3)]:
    path=r.OUT/(title+'.apng')
    frames[0].save(path,format='PNG',save_all=True,append_images=frames[1:],loop=0,duration=[h*scale for h in holds],compress_level=4)
    im=Image.open(path)
    assert im.n_frames==len(frames)
    for i,src in enumerate(frames):
        im.seek(i)
        assert im.info['duration']==holds[i]*scale and im.convert('RGB').tobytes()==src.tobytes()
    durations[title]=sum(holds)*scale

# Previous geometry tests remain applicable only if the asset pixels and grid are unchanged.
for k,v in r.inputs.items():
    assert sha(r.ROOT/k)==v,k
audit={'version':'v02','geometry':old['geometry'],'geometrySource':'../audit.json; same F3 assets and parameters',
       'inputSha256':dict(sorted(r.inputs.items())),'sceneRecheck':check,'unchangedPanels':identical,
       'movieMs':durations,'verifiedFramesPerMovie':len(frames),
       'outputSha256':{key(p):sha(p) for p in sorted(r.OUT.iterdir())}}
(D/'audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False)+'\n','utf8')
print('unchanged',identical,'movie',durations,'sources',len(r.inputs))
