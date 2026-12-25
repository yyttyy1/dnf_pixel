"""B1 recovery: derive review media and repairs from read-only local art. No game writes."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageChops,ImageColor
from functools import lru_cache
from collections import Counter,defaultdict
import sys,csv,math,json,zlib,struct,hashlib,shutil,io,re,itertools
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parents[1];BASE=OUT.parent
P={i:BASE/n/'clean-b' for i,n in enumerate(['walk-depth-v3','jump-v3','hit-v3','H7','H8','H9'],4)}
S=(256,192);PARTS=('Head','Expression','UpperBody','LowerBody','Weapon');AXIS=('Pommel','Grip_Off','Grip_Main','Guard','Tip'); N=Image.Resampling.NEAREST
DUR={4:440,5:560,6:360,7:520,8:380,9:600}; HIT={7:(249,70),8:(128.5,55),9:(343,90)}
KEYS={4:[0,60,110,170,220,280,330,390],5:[0,60,140,220,280,420,520,560],6:[0,20,50,80,110,190,290,360],7:[0,160,200,249,300,315,373,520],8:[0,48,90,128.5,161,200,280,380],9:[0,137,280,317,343,369,420,575]}
ACTIONS={4:'Walk',5:'Jump',6:'Hurt',7:'Draw',8:'Chase',9:'Break'};FG='#e9f0ff';BG='#243148';MID='#2c3c55';DIM='#b3c6de';WARM='#ffcd81';MINT='#76dfd2'
def write(f,a):f.write_text(json.dumps(a,indent=2,ensure_ascii=False)+'\n','utf-8')
def read(f):return json.loads(f.read_text('utf-8-sig'))
def rows(f):
 with f.open(encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def table(f,items):
 with f.open('w',encoding='utf-8-sig',newline='') as fp:
  w=csv.DictWriter(fp,list(items[0]));w.writeheader();w.writerows(items)
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def tag(t):return ('%03d'%t) if t==int(t) else str(t)
def load(f):
 with Image.open(f) as im:return im.copy()
def mask(im):return im.getchannel('A') if 'A' in im.getbands() else im.convert('L')
def nz(m):return m.width*m.height-m.histogram()[0]
def binary(m):return not sum(m.histogram()[1:255])
def diff(a,b):
 d=ImageChops.difference(a,b);m=d.getchannel(0)
 for b in d.split()[1:]:m=ImageChops.lighter(m,b)
 return nz(m)
def stage(i):return OUT/f'H{i}'
def root(i,raw=False):return stage(i) if i==9 and not raw else P[i]
def fileof(i,t,raw=False):
 p=root(i,raw);return p/f'frames/{tag(t)}.png' if i==9 else p/'pixel'/tag(t)/{5:'combined.png',6:'frame.png'}.get(i,'Full.png')
def plate(i,t,raw=False):return load(fileof(i,t,raw)).convert('RGBA')
@lru_cache(None)
def poses(i):
 p=P[i];items=[]
 if i in (4,7,8):raw=read(p/'poses/anchors.json')['frames']
 if i==5:raw=list(read(p/'anchors.json')['frames'].values())
 if i==6:
  a=read(p/'playback.json');raw=a['hurt']+[a['idle_endpoint']]
 if i==9:raw=rows(p/'frames.csv')
 if type(raw)==dict:raw=list(raw.values())
 for q in raw:
  t=float(q[{4:'t_ms',5:'ms',6:'source_ms',7:'time_ms',8:'time_ms',9:'source_frame'}[i]])
  pt=q.get('measured',q.get('points',q.get('anchors')))
  if i in (7,8):pt={**q['joints'],**pt,**q['art_anchors']}
  if i==9:pt={k[:-2]:[int(v),int(q[k[:-2]+'_y'])] for k,v in q.items() if k.endswith('_x')}
  assert q['root_offset'] in ([0,0],'0|0','0:0'),(i,t,q['root_offset'])
  h=float(q['hold_ms']);stop=HIT[i][1] if i in HIT and t==HIT[i][0] else 0
  if i in (7,8):assert q['hit_hold_ms']==h+stop
  if i==9:assert int(q['hitstop_if_hit_ms'])==stop
  items.append(dict(t=t,hold=h,stop=stop,points=pt,contacts=q.get('contacts'),event=q.get('event',q.get('stage','')),lift=float(q.get('rule_lift_px',0)),tag=q['pose_id'],plant=q.get('plant')))
 items.sort(key=lambda a:a['t']);assert all(x['t']+x['hold']==y['t'] for x,y in zip(items,items[1:]));assert sum(x['hold'] for x in items if x['t']<DUR[i])==DUR[i]
 return items

def holes(im):
 # Union overlapping transparent spans between scanlines (4-neighbour connectivity).
 m=mask(im);l,u,r,b=m.getbbox();parent=[];spans=[];prev=[];raw=m.tobytes();w=m.width
 def find(n):
  while parent[n]!=n:parent[n]=parent[parent[n]];n=parent[n]
  return n
 for y in range(u-1,b+1):
  now=[]
  for a in re.finditer(b'\x00+',raw[y*w+l-1:y*w+r+1]):
   x1,x2=a.start()+l-1,a.end()+l-1;n=len(parent);parent.append(n);spans.append((n,x1,x2,y));now.append((n,x1,x2))
   for k,c,d in prev:
    if c<x2 and d>x1:parent[find(n)]=find(k)
  prev=now
 groups=defaultdict(list);outer=find(0)
 for n,x1,x2,y in spans:
  k=find(n)
  if k!=outer:groups[k].extend((x,y) for x in range(x1,x2))
 return list(groups.values())
def box(g):return [len(g),min(x for x,y in g),min(y for x,y in g),max(x for x,y in g),max(y for x,y in g)]
def show(im,background=BG):
 c=Image.new('RGB',im.size,background);c.paste(im,(0,0),im);return c

def repair():
 src=P[9];dest=stage(9);(dest/'frames').mkdir(exist_ok=True);shutil.copyfile(src/'frames.csv',dest/'frames.csv')
 colors={a['key']:ImageColor.getrgb(a['hex_srgb'])+(255,) for a in rows(BASE/'H7/v02/palette.csv')};records=[];changes=[]
 for q in poses(9):
  t=q['t'];d=dest/'pixel'/tag(t);(d/'masks').mkdir(exist_ok=True,parents=True);im=plate(9,t,True);before=holes(im);orig=src/'pixel'/tag(t)
  layers={n:load(orig/f'{n}.png') for n in PARTS};masks={n:load(orig/'masks'/f'{n}.png') for n in PARTS};modified=Counter()
  for g in before:
   # Restricted to originally covered internal voids. Keep the silhouette and all existing pixels.
   size,x0,y0,x1,y1=box(g)
   for x,y in g:
    if y>=154:
     n='LowerBody'; key='Z' if y<=159 else ('k' if y<=163 else 'H')
     if x<x1 and 155<=y<=158:key='X'
     if x==x1 and y>=165:key='I'
    elif (x>=163 or y<110) and any(mask(layers['Weapon']).getpixel((x+dx,y+dy)) for dx in (-1,0,1) for dy in (-1,0,1)):
     n='Weapon';key='0'
    elif (y>=144 and x<149):
     n='LowerBody';key='Z' if x==x1 or y==y0 else 'X'
    else:
     n='UpperBody';key='k' if x>=150 or y<110 else 'J'
     if t==317 and 120<=y<=126 and x<161:key='J' if y in (y0,y1) or x>=x1-1 else 'K'
    assert im.getpixel((x,y))[3]==0 and not layers[n].getpixel((x,y))[3],(t,n,x,y)
    layers[n].putpixel((x,y),colors[key]);masks[n].putpixel((x,y),(255,)*4);im.putpixel((x,y),colors[key]);modified[n]+=1
    changes.append(dict(t_ms=t,x=x,y=y,part=n,palette=key))
  for n in PARTS:
   for folder,obj in (('',layers[n]),('masks',masks[n])):
    f=Path(folder)/f'{n}.png'
    if modified[n]:obj.save(d/f)
    else:shutil.copyfile(orig/f,d/f)
  im.save(fileof(9,t));after=holes(load(fileof(9,t)));assert after==[]
  records.append(dict(ms=t,before=sum(map(len,before)),after=0,groups=list(map(box,before)),changed_by_slot=dict(modified)))
 table(dest/'edits.csv',changes);write(dest/'repairs.json',records)
 print('H9 repaired',sum(bool(r['before']) for r in records),len(changes),[(r['ms'],r['before'],r['changed_by_slot']) for r in records if r['ms'] in (317,343,369)])
 canvas=Image.new('RGB',(3*456,3*340),BG);draw=ImageDraw.Draw(canvas)
 for j,t in enumerate((317,343,369)):
  before=plate(9,t,True);after=plate(9,t);mark=before.copy()
  for g in holes(before):
   for xy in g:mark.putpixel(xy,(255,52,119,255))
  for k,(label,pic) in enumerate((('BEFORE',before),('VOID MAP',mark),('AFTER',after))):
   x=j*456;y=k*340;draw.text((x+12,y+6),f'{t} ms  /  {label}    {sum(map(len,holes(before if k!=2 else after)))} px',fill=WARM if k==1 else MINT)
   canvas.paste(show(pic,'#62758e').crop((97,117,187,179)).resize((450,310),N),(x+3,y+24))
 canvas.save(dest/'before-after.png')

def sheet(i,ts,cols,zoom=1):
 w,h=220,209;out=Image.new('RGB',(w*cols,math.ceil(len(ts)/cols)*h),BG);d=ImageDraw.Draw(out)
 for k,t in enumerate(ts):
  im=plate(i,t);x,y=(k%cols)*w,(k//cols)*h;cut=im.crop((18,0,238,192));assert nz(mask(cut))==nz(mask(im)),(i,t,im.getbbox())
  hit=i in HIT and t==HIT[i][0];d.rectangle((x+1,y+1,x+w-2,y+h-2),fill=MID if not hit else '#3d4054');d.line((x+8,y+180,x+w-8,y+180),fill='#45546d')
  out.paste(cut,(x,y),cut);d.text((x+9,y+188),f'H{i}   {ACTIONS[i]}      {tag(t)} ms',fill=WARM if hit else FG)
  if hit:d.text((x+175,y+188),'HIT',fill=WARM)
 return out.resize((out.width*zoom,out.height*zoom),N)
def overlay(i,q,lift=True):
 im=plate(i,q['t']);c=Image.new('RGB',S,BG);d=ImageDraw.Draw(c);d.line((24,180,232,180),'#3a4e6a');h=round(q['lift']) if i==5 and lift else 0
 assert im.getbbox()[1]>=h,(i,q['t'],im.getbbox(),h);c.paste(im,(0,-h),im);return c

def clock(path,goal):
 with Image.open(path) as im:
  durations=[]
  for k in range(im.n_frames):im.seek(k);im.load();durations.append(im.info['duration'])
  assert abs(sum(durations)-goal)<.001,(path,durations,goal)
 return {'nominal_ms':goal,'decoded_ms':sum(durations),'stored_frames':len(durations),'delays_ms':durations}
def gif(path,frames,ms,scale=1):
 # Two centiseconds minimum avoids common browser clamps. Preserve cumulative time.
 length=math.floor(sum(ms)/10+.5)*10;times=[];last=0
 for x in itertools.accumulate(ms):
  now=min(length,int(x/10+.5)*10)
  if now-last>=20:times.append(now-last);last=now
 if last<length:times[-1]+=length-last
 ends=list(itertools.accumulate(ms));saved=[];a=0
 for h in times:
  n=max(range(len(ms)),key=lambda k:min(a+h,ends[k])-max(a,ends[k]-ms[k]));im=frames[n]
  if scale!=1:im=im.resize((im.width*scale,im.height*scale),N)
  saved.append(im);a+=h
 saved[0].save(path,format='GIF',save_all=True,append_images=saved[1:],duration=times,loop=0,optimize=False,disposal=1)
 return clock(path,length)
def exact(path,frames,ms):
 # Standard APNG, one fcTL per pose, preserve half milliseconds at 1/2000 s.
 def chunk(key,data):return struct.pack('>I',len(data))+key+data+struct.pack('>I',zlib.crc32(key+data))
 w,h=frames[0].size;seq=0
 with path.open('wb') as f:
  f.write(b'\x89PNG\r\n\x1a\n');f.write(chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0)));f.write(chunk(b'acTL',struct.pack('>II',len(ms),0)))
  for k,(im,t) in enumerate(zip(frames,ms,strict=True)):
   assert im.size==(w,h) and im.mode=='RGB' and t*2==int(t*2) and t>0
   f.write(chunk(b'fcTL',struct.pack('>IIIIIHHBB',seq,w,h,0,0,int(2*t),2000,0,0)));seq+=1
   raw=im.tobytes();step=w*3;data=zlib.compress(b''.join(b'\0'+raw[y:y+step] for y in range(0,len(raw),step)),2)
   if k:f.write(chunk(b'fdAT',struct.pack('>I',seq)+data));seq+=1
   else:f.write(chunk(b'IDAT',data))
  f.write(chunk(b'IEND',b''))
 a=clock(path,sum(ms));assert a['delays_ms']==ms;return a

def preview(i):
 dest=stage(i);seq=poses(i);q=[v for v in seq if v['t']<DUR[i]];times=[x['hold'] for x in q];pics=[overlay(i,x) for x in q];clocks={}
 for k,delay in [('real',times),('slow',[4*x for x in times])]+([('hit',[v['hold']+v['stop'] for v in q]),('hit-slow',[4*(v['hold']+v['stop']) for v in q])] if i in HIT else []):
  clocks[k+'.gif']=gif(dest/(k+'.gif'),pics,delay,2 if 'slow' in k else 1);clocks[k+'.apng']=exact(dest/(k+'.apng'),pics,delay)
 if i==5:
  local=[overlay(i,x,False) for x in q];clocks['local.gif']=gif(dest/'local.gif',local,times)
 sheet(i,[v['t'] for v in seq],8 if i==4 else 6).save(dest/'native.png');sheet(i,KEYS[i],4,2).save(dest/'keys-2x.png')
 table(dest/'timeline.csv',[{'t_ms':v['t'],'hold_ms':v['hold'],'hitstop_if_hit_ms':v['stop'],'event':v['event'],'contacts':v['contacts'],'rule_lift_px':v['lift'],'root_offset':'0|0','frame':fileof(i,v['t']).relative_to(BASE).as_posix(),**{k:v['points'].get(k) for k in (*AXIS,'ball.R','ball.L')}} for v in seq]);write(dest/'clocks.json',clocks)
 print('H',i,'sample poses',len(seq),'clocks',[(k,v['decoded_ms']) for k,v in clocks.items()])
def overview():
 picks={4:[0,110,220,330],5:[0,140,280,560],6:[0,50,150,360],7:[0,249,315,520],8:[0,90,128.5,380],9:[0,280,343,420]};im=Image.new('RGB',(1760,627),BG)
 for j,(i,ts) in enumerate(picks.items()):im.paste(sheet(i,ts,4),(j%2*880,j//2*209))
 im.save(OUT/'overview.png')
 allpics=[];allms=[]
 for i in (4,5,6,7,8,9):
  for q in poses(i):
   if q['t']>=DUR[i]:break
   c=overlay(i,q);ImageDraw.Draw(c).text((6,6),f'H{i}   {ACTIONS[i]}   /   {DUR[i]} ms',fill=MINT);allpics.append(c);allms.append(q['hold'])
 write(OUT/'clocks.json',{'real.gif':gif(OUT/'real.gif',allpics,allms,2),'real.apng':exact(OUT/'real.apng',allpics,allms)})
def inventory():
 data={}
 for i,p in P.items():
  files=[f for f in sorted(p.rglob('*')) if f.is_file()];data[str(i)]={'base':p.relative_to(BASE).as_posix(),'count':len(files),'sources':[x.name for x in files if x.suffix=='.py'],'hashes':{f.relative_to(p).as_posix():digest(f) for f in files}}
 return data

def audit(i):
 checks=[];raw_head=load(BASE/'H7/v02/B1/pixel/Head.png');raw_expr=load(BASE/'H7/v02/B1/pixel/Expression.png');seq=poses(i)
 for q in seq:
  t=q['t'];folder=root(i)/'pixel'/tag(t);parts={n:load(folder/f'{n}.png') for n in PARTS};masks={n:mask(load(folder/'masks'/f'{n}.png')) for n in PARTS};full=plate(i,t);out=Image.new('RGBA',S);owners=Image.new('L',S);problems=[]
  for n in PARTS:
   a=parts[n];m=masks[n];assert a.size==m.size==S and a.mode=='RGBA' and binary(mask(a)) and binary(m),(i,t,n)
   if nz(ImageChops.multiply(m,owners)):problems.append('mask overlaps: '+n)
   if nz(ImageChops.subtract(m,mask(a))):problems.append('mask outside: '+n)
   owners=ImageChops.lighter(owners,m);out.paste(a,mask=m)
  assert full.size==S and binary(mask(full));delta=diff(full,out)
  for n,reference in (('Head',raw_head),('Expression',raw_expr)):
   v=parts[n]
   if v.getbbox() is None or v.crop(v.getbbox()).tobytes()!=reference.crop(reference.getbbox()).tobytes():problems.append('B1 different: '+n)
  for a in AXIS:
   if q['points'].get(a) is None or (a=='Grip_Off' and i in (5,6)):continue
   xy=tuple(q['points'][a])
   if not parts['Weapon'].getpixel(xy)[3]:problems.append('axis: '+a)
   if a.startswith('Grip') and not masks['UpperBody'].getpixel(xy):problems.append('hand: '+a)
  if i==4:
   x,y=q['points'][q['plant']]
   if not parts['LowerBody'].getpixel((x,y-1))[3]:problems.append('foot edge')
  groups=holes(full);checks.append(dict(ms=t,recompose_px=delta,visible_mismatch_px=diff(owners,mask(full)),holes_px=sum(map(len,groups)),voids=list(map(box,groups)),notes=problems,bbox=full.getbbox(),sha256=digest(fileof(i,t))))
 result={'poses':len(seq),'parts_per_pose':5,'masks_per_pose':5,'binary_alpha':True,'merge_delta_px':sum(x['recompose_px'] for x in checks),'void_px':sum(x['holes_px'] for x in checks),'notes':dict(Counter(v for x in checks for v in x['notes'])),'frames':checks};write(stage(i)/'checks.json',result);print(i,{k:v for k,v in result.items() if k!='frames'})

def main():
 import traceback
 for i in P:stage(i).mkdir(exist_ok=True)
 if not (OUT/'inventory.json').exists():write(OUT/'inventory.json',inventory())
 failures=[]
 for fn,args in [(preview,(4,)),(preview,(7,)),(repair,())]+[(preview,(i,)) for i in (9,5,6,8)]+[(overview,())]+[(audit,(i,)) for i in (4,7,9,5,6,8)]:
  try:fn(*args)
  except Exception:traceback.print_exc();failures.append((fn.__name__,args))
 print('failed:',failures)
 if failures:raise SystemExit(1)
if __name__=='__main__':main()
