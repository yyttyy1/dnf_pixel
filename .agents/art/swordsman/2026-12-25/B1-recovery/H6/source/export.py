"""Build H6 review assets and independently verify saved layers and playback."""
import csv, json, hashlib, bisect
from PIL import Image, ImageDraw, ImageFont, ImageOps
from paint import B1, V, H6, OUT, POSES, canvas, build, frames, parts, colors

def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def emit(p,data):
    p.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def loaded(p):return Image.open(p).convert('RGBA')

pixels=OUT/'pixel'; pixels.mkdir(exist_ok=True)
review=OUT/'review'; review.mkdir(exist_ok=True)
known=set(colors.values()) | {(0,0,0,0)}
stats, tm, images, sides = [], [], {}, []
for row in frames:
    t=int(row['source_ms']) if row['source_ms'] else None
    frame,images5,owner,anchors=build(t)
    name=f'{t:03d}' if t is not None else 'defeat'
    storage=pixels/name; storage.mkdir(exist_ok=True)
    masks=storage/'masks'; masks.mkdir(exist_ok=True)
    frame.save(storage/'frame.png')
    saved=loaded(storage/'frame.png')
    assemble=canvas(); cover=Image.new('L',saved.size)
    layer_counts={}
    for idx,(part,im) in enumerate(zip(parts,images5,strict=True),1):
        mask=owner.point([255 if x==idx else 0 for x in range(256)])
        im.save(storage/f'{part}.png')
        vis=canvas(); vis.paste((255,255,255,255),mask=mask); vis.save(masks/f'{part}.png')
        full=loaded(storage/f'{part}.png'); m=loaded(masks/f'{part}.png').getchannel('A')
        assert full.size==m.size==saved.size==(256,192)
        assert not Image.composite(cover,Image.new('L',saved.size),m).getbbox()
        cover.paste(255,mask=m)
        assert Image.composite(full.getchannel('A'),Image.new('L',saved.size),m).histogram()[255]==m.histogram()[255]
        assemble.paste(full,mask=m)
        assert set(full.getdata())<=known
        layer_counts[part]={'bbox':full.getbbox(),'visible_px':m.histogram()[255],
            'full_px':full.getchannel('A').histogram()[255]}
    assert saved.tobytes()==assemble.tobytes() and saved.getchannel('A').tobytes()==cover.tobytes()
    # Sole addresses are lower exclusive per H7; compare the actual drawn row.
    lower=images5[3]
    for key in ('ball.R','ball.L'):
        x,y=anchors[key]
        assert lower.getpixel((x,y-1))[3] and not lower.getpixel((x,y))[3],(t,key)
    assert owner.getpixel(anchors['Grip_Main'])==3 and owner.getpixel(anchors['Tip'])==5
    assert all(images5[0].getpixel((x,y))[3] for x in range(256) for y in range(192)
                if images5[1].getpixel((x,y))[3])
    images[t]=saved
    tm.append(dict(pose_id=f'H6-clean-b-{name}',source_ms=t,hold_ms=row['hold_ms'],stage=row['stage'],
                   image=f'pixel/{name}/frame.png',group=f'pixel/{name}',points=anchors,
                   contacts=row['contacts'].split('|'),root_offset=[0,0]))
    stats.append(dict(name=name,bbox=saved.getbbox(),parts=layer_counts))
    sides.append(lower.crop((100,171,155,181)).tobytes())
assert len(set(sides))==1
assert images[0].tobytes()==images[360].tobytes()
cycle=tm[:-2]
timings=[int(f['hold_ms']) for f in cycle]
assert len(cycle)==10 and sum(timings)==360
for info in tm:
    if info['hold_ms']!='until_retry':info['hold_ms']=int(info['hold_ms'])
emit(OUT/'playback.json',dict(canvas=[256,192],ppu=32,pivot=[128,192],
    visual_ground=[128,179.5],notes='Image addresses are zero-based. Contacts are lower exclusive; H6/rig local visual ground is distinct from frame pivot. Hurt advances on simulation time only.',
    hurt=tm[:-2],idle_endpoint=tm[-2],defeat=tm[-1]))

def apng(dest,imgs,dt,loop=0):
    imgs[0].save(dest,save_all=True,append_images=imgs[1:],duration=dt,loop=loop,disposal=1,blend=0)
    with Image.open(dest) as result:
        assert result.n_frames==len(imgs)
        for i,(expected,ms) in enumerate(zip(imgs,dt,strict=True)):
            result.seek(i)
            assert result.info['duration']==ms and result.convert('RGBA').tobytes()==expected.tobytes(),(dest,i)

movie=[images[x['source_ms']] for x in cycle]
apng(review/'hurt.apng',movie,timings)
apng(review/'hurt-4x-slow.apng',[m.crop((72,41,180,187)).resize((432,584),Image.Resampling.NEAREST) for m in movie],[4*x for x in timings])

blue='#314359'; bg='#152232'; white='#e9edf6'; pale='#9dc2d1'; gold='#f3c788'
font= lambda size: ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size)
def panels(dest,entries, title, sub, cols, scale, view=(72,40,184,190)):
    w,h=(view[2]-view[0])*scale,(view[3]-view[1])*scale
    boxw,boxh=w+20,h+55
    im=Image.new('RGB',(20+cols*boxw,90+boxh*((len(entries)+cols-1)//cols)),bg)
    draw=ImageDraw.Draw(im)
    draw.text((16,11),title,font=font(25),fill=white)
    draw.text((17,49),sub,font=font(14),fill=pale)
    for i,(image,title,detail) in enumerate(entries):
        x,y=10+boxw*(i%cols),79+boxh*(i//cols)
        draw.rounded_rectangle((x,y,x+boxw-8,y+boxh-8),8,fill=blue)
        draw.text((x+9,y+4),title,font=font(16),fill=white)
        cut=image.crop(view).resize((w,h),Image.Resampling.NEAREST)
        im.paste(cut,(x+6,y+25),cut)
        draw.text((x+9,y+28+h),detail,font=font(13),fill=gold)
    im.save(dest)

panels(review/'poses.png',[(images[x['source_ms']],('静态' if x['source_ms'] is None else f'{x["source_ms"]:03d} ms')+'  '+x['stage'],
       f'{x["hold_ms"]} ms' if x['hold_ms'] and x['hold_ms']!='until_retry' else ('等重试' if x['hold_ms']=='until_retry' else '接点，不插帧')) for x in tm],
       'H6 受击与回正 · B1','原格绘制 ×3  |  单手持剑  |  双靴固定  |  无特效',4,3,(52,35,194,191))
panels(review/'native.png',[(images[t],label,'原尺寸') for t,label in [(0,'触发'),(80,'后仰'),(190,'压低'),(None,'战败')]],
       '原尺寸轮廓','按实际格点查看剪影、面部和鞋底',4,1)
panels(review/'pieces.png',[(loaded(pixels/f'{t:03d}'/f'{part}.png'),part,f'{t} ms')
       for t in (80,190) for part in parts],'可替换部件','完整单件；逐帧蒙版另存',5,2)

moving={}
for path in [V/'B/source/draw.py',V/'source/art.py']:
    if not path.exists():continue
    # B is the authorized, deeply edited final source and is captured before writes.

def nearest(directory,filename,times):
    files={int(p.parent.name):p for p in directory.glob('*/'+filename) if p.parent.name.isdigit()}
    if not files: raise FileNotFoundError(f'No timestamped {filename} under {directory}')
    return {t:loaded(files[min(files,key=lambda n:abs(n-t))]) for t in times}

strike=nearest(H6.parent/'H7/clean-b/pixel','Full.png', [104,249,340,472])
jump=nearest(H6.parent/'jump-v3/clean-b/pixel','combined.png', [140,280,360,500])
walk=nearest(H6.parent/'walk-depth-v3/clean-b/pixel','Full.png', [0,110,220,330])
review_frames=[]; captions=[]; times=[]
for key in range(0,361,30):
    if key<=120: image=walk[0] if key<44 else movie[1]
    elif key<=329:
        i=bisect.bisect_right([int(x['source_ms']) for x in cycle],key)-1
        image=movie[i]
    else:image=images[360]
    review_frames.append(image); times.append(110)
walk_touch=walk[110]
for label,image in [('站立→受击',walk[0]),('前屈，保持原脚位',movie[1]),('短时接动作',strike[249]),
                    ('对应约280 ms',jump[280]),('受击结束交回原跳跃',jump[360]),
                    ('战败',images[None]),('规则重试回初始',images[360])]:
    captions.append((image,label,'同尺寸透明帧 / 不叠特效'))
panels(review/'handoff.png',captions,'中断 / 重试 / 回待机','以 120 Hz 战斗实测驱动；跳跃高度仍归规则所有',4,2,(65,39,193,191))
apng(review/'handoff-cycle.apng',review_frames,times)
apng(review/'defeat-retry.apng',[images[None],images[None],images[None],images[360]],[120,120,120,120])

ticks=read(H6/'ticks.csv')
cases={k:[x for x in ticks if x['case']==k] for k in {x['case'] for x in ticks}}
assert len(ticks)==230
clock=lambda row:360-float(row['hurt_ms'])
def handoff(row):
    if row['phase']=='Defeated': return 'defeat'
    if float(row['hurt_ms'])>0:
        if row['action']!='None':return 'live_action'
        if float(row['jump_height'])>0:return 'live_jump'
        return tm[bisect.bisect_right(list(POSES)[:11],clock(row))-1]['source_ms']
    if row['action']!='None':return 'live_action'
    if float(row['jump_height'])>0:return 'live_jump'
    return 'idle'
decision={k:[handoff(row) for row in rows] for k,rows in cases.items()}
assert decision['defeat']==['defeat','defeat','idle']
for k in ('stand','wall','turn'):
    assert decision[k][0]==0 and decision[k][-2:]==[330,'idle']
assert set(decision['attack'])=={'live_action'} and set(decision['jump'])=={'live_jump'}
assert decision['guard']==decision['perfect']==['live_action']
assert [float(r['x']) for r in cases['stand'][:2]]==[246,246]
assert {r['x'] for r in cases['wall']}=={'68'} and cases['turn'][15]['facing']=='-1'
emit(OUT/'checks.json',dict(frames=stats,recomposite_delta_px=0,used_alpha=[0,255],
    opening_equals_end=True,playback=(timings),sole_rows_fixed=True,playback_at_120hz=decision,
    input_sha256={p.relative_to(H6.parent).as_posix():digest(p) for p in [H6/'samples.json',H6/'frames.csv',H6/'ticks.csv',
                   V/'B/source/draw.py',V/'source/art.py',V/'palette.csv',
                   B1/'pixel/Head.png',B1/'pixel/Expression.png',B1/'poses/anchors.json']},
    png_sha256={p.relative_to(OUT).as_posix():digest(p) for p in sorted(pixels.rglob('*.png'))}))
print(f'H6: {len(tm)} poses, {sum(timings)} ms, {len(ticks)} rule snapshots, {len(list(pixels.rglob("*.png")))} PNGs')


