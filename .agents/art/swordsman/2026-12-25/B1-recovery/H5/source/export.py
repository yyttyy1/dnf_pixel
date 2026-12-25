"""Export and check H5 artwork plus offline motion review. Run with python -B."""
from draw import OUT,H5,H7,C,ROWS,CELS,PARTS,HEAD,EYE,cel,canvas,shifted
import csv, json, hashlib, math, platform
from PIL import Image, ImageDraw, ImageFont, ImageOps, __version__ as pillow

review = OUT/'review'; review.mkdir(exist_ok=True)
RGBA = 'RGBA'; NEAREST = Image.Resampling.NEAREST
BG = '#202e44'; INK = '#111c2c'; FG = '#e6eef9'; MINT = '#80e6cb'; SUB = '#a9bfd3'; AMBER = '#ffcb80'
SHA = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def record(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def box(img): return img.getchannel('A').getbbox()
def rgb(size,color=BG): return Image.new('RGB',size,color)
def text(dst,point,s,size=16,ink=FG,bold=False):
    font = ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)
    ImageDraw.Draw(dst).text(point,s,fill=ink,font=font)
def place(dst,img,xy): dst.paste(img,xy,img.getchannel('A'))
def enlarge(img,s): return img.resize((img.width*s,img.height*s),NEAREST)

def unpack():
    meta,source={},{}
    pal=set(C.values())|{(0,0,0,0)}
    for row in ROWS:
        t=int(row['ms']); d=OUT/'pixel'/f'{t:03d}'; m=d/'masks'; m.mkdir(exist_ok=True,parents=True)
        img,parts,owner,a=cel(t); img.save(d/'combined.png'); recomposed=canvas()
        for i,(slot,part) in enumerate(parts.items(),1):
            part.save(d/f'{slot}.png')
            mask=owner.point([255 if j==i else 0 for j in range(256)]); mask.save(m/f'{slot}.png')
            with Image.open(d/f'{slot}.png') as p, Image.open(m/f'{slot}.png') as v:
                assert p.mode==RGBA and p.size==(256,192) and set(p.getdata())<=pal
                assert v.getextrema()==(0,255) and set(v.getdata())=={0,255}
                assert all(alpha==255 or mask==0 for alpha,mask in zip(p.getchannel('A').getdata(),v.getdata())), (t,slot)
                recomposed.paste(p,mask=v)
        l,tp,r,b=box(img)
        assert min(l,tp,256-r,192-b)>0 and recomposed.tobytes()==img.tobytes(),t
        assert owner.getpixel(a['Grip_Main'])==3 and owner.getpixel(a['Tip'])==5
        assert parts['Weapon'].getpixel(a['Grip_Main'])[3]==255
        assert parts['Weapon'].getpixel(a['Guard'])[3]==255
        assert any(owner.getpixel((x,y))==5 for x in range(a['Guard'][0]-4,a['Guard'][0]+5)
                   for y in range(a['Guard'][1]-4,a['Guard'][1]+5)),t
        assert parts['Head'].tobytes()==shifted(HEAD,*a['head_delta']).tobytes()
        assert parts['Expression'].tobytes()==shifted(EYE,*a['head_delta']).tobytes()
        if row['contacts']=='both': assert (a['ball.R'],a['ball.L'])==((120,180),(144,179)) and b==180,t
        assert 0<=float(row['rule_lift_px'])<=48 and b<=180,t
        if row['contacts']=='none': assert b-round(float(row['rule_lift_px']))<180
        source[t]=img; meta[t]={**row,'anchors':a,'bbox_exclusive':(l,tp,r,b)}
    assert len(source)==36 and source[0].tobytes()==source[700].tobytes()
    assert [sum(int(r['hold_ms']) for r in ROWS if r['clip']==clip) for clip in ('jump','recovery','end')]==[560,140,0]
    with (OUT/'frames.csv').open('w',encoding='utf8',newline='') as f:
        keys=['pose_id','source_frame','ms','hold_ms','clip','contacts','event','root_offset','rule_lift_px','png','sole_r','sole_l','grip','tip']
        w=csv.DictWriter(f,keys,extrasaction='ignore');w.writeheader()
        for t,m in meta.items():
            pts=m['anchors']; pair=lambda k:'|'.join(map(str,pts[k]));
            w.writerow({**m,'png':f'pixel/{t:03d}/combined.png','sole_r':pair('ball.R'),'sole_l':pair('ball.L'),
                        'grip':pair('Grip_Main'),'tip':pair('Tip')})
    record(OUT/'anchors.json',{'size':[256,192],'ppu':32,'texture_pivot':[128,192],
            'floor_anchor':[128,180],'head_eye_source':'H7/v02/B1','units':'native pixels; sole edge is exclusive',
            'labels':PARTS,'frames':meta})
    return source,meta

def scene(pic,x,y,lift=0,facing=1,size=(156,192),shadow=True):
    im=rgb(size); d=ImageDraw.Draw(im)
    if shadow:
        d.rectangle((0,175,size[0],size[1]),fill='#2a3952')
        d.line((0,175,size[0],175),fill='#415675')
        d.ellipse((x-18,y-3,x+18,y+4),fill=INK)
    if facing<0: pic=ImageOps.mirror(pic)
    ox,oy=x-128,y-180-lift; l,t,r,b=box(pic)
    assert min(ox+l,oy+t,size[0]-ox-r,size[1]-oy-b)>=0, (x,y,lift,facing,size)
    place(im,pic,(ox,oy)); return im

def gif(frames,holds,path,s=1,slow=1):
    # Whole-pixel scaling and a stable palette; time is serialized to GIF centiseconds.
    w,h=frames[0].size; sample=rgb((w,h*len(frames)))
    for i,item in enumerate(frames): sample.paste(item,(0,h*i))
    pal=sample.quantize(256,dither=Image.Dither.NONE)
    enc=[enlarge(f.quantize(palette=pal,dither=Image.Dither.NONE),s) for f in frames]
    enc[0].save(path,save_all=True,append_images=enc[1:],duration=[t*slow for t in holds],loop=0,optimize=False)
    with Image.open(path) as f:
        total=0
        for i in range(f.n_frames): f.seek(i);total+=f.info['duration']
        assert total==sum(holds)*slow,(path,total)
    return total

def tracks():
    groups={}
    for row in csv.DictReader((H5/'ticks.csv').read_text().splitlines()):
        groups.setdefault(row.pop('scenario'),[]).append({k:float(v) for k,v in row.items()})
    for name,rows in groups.items():
        assert len(rows)==69
        for i,r in enumerate(rows):
            assert r['tick']==i and r['jumping']==int(0<i<68)
            h=max(0,48*math.sin(math.pi*min(560,r['elapsed_ms'])/560))
            assert abs(r['lift']-h)<.001
            assert r['actor_y']==round(r['y']-r['lift']) and r['shadow_y']==round(r['y'])
            assert r['shadow_x']==round(r['x'])
        assert rows[-1]['lift']==0 and rows[-1]['actor_y']==rows[-1]['shadow_y']
    assert set(groups)=={'stand','forward','left','diagonal','depth','turn'},list(groups)
    assert groups['turn'][34]['facing']==1 and groups['turn'][35]['facing']==-1
    assert groups['depth'][-1]['y']==582 and abs(groups['forward'][-1]['x']-444.333)<.002
    return groups

def movies(src,meta,g):
    timings={}
    for label,use_h in [('local',False),('rule',True)]:
        made=[scene(src[t],82,180,round(float(meta[t]['rule_lift_px'])) if use_h else 0,shadow=use_h)
              for t in CELS]
        for suffix,scale,slow in [('',1,1),('-3x',3,1),('-slow',3,3)]:
            name=label+suffix+'.gif'
            timings[name]=gif(made,[20]*35+[420],review/name,scale,slow)
    for name,rr in g.items():
        tks=rr[::2]; made=[]
        for r in tks:
            # Hold the preceding, never the following animation frame. Land on actual tick 68.
            t=min(560,20*round(r['elapsed_ms']/20)) if r['jumping'] else 560 if r['tick'] else 0
            x=244+int(r['shadow_x'])-280; y=178+int(r['shadow_y'])-500
            made.append(scene(src[t],x,y,int(r['shadow_y']-r['actor_y']),r['facing'],(490,274)))
        regular=[10*(round((i+1)*100/60)-round(i*100/60)) for i in range(len(made)-1)]
        key=f'move-{name}.gif'
        timings[key]=gif(made,regular+[420],review/key)
    return timings

def sheets(src,meta):
    phases={0:'起跳',20:'预压',60:'蹬离',100:'伸展',180:'提膝',280:'顶点',400:'下降',480:'展腿',520:'探地',560:'触地',600:'缓冲',700:'回正'}
    w,h=176,208
    board=rgb((w*6+30, h*2+100),INK)
    text(board,(18,14),'H5   /   白发剑士 · 单跳',26,FG,True)
    text(board,(730,22),'B1 · 560 ms + 140 ms',15,MINT)
    for i,(t,phase) in enumerate(phases.items()):
        x,y=15+w*(i%6),62+h*(i//6)
        panel=scene(src[t],90,180,round(float(meta[t]['rule_lift_px'])),size=(170,192))
        board.paste(panel,(x,y))
        text(board,(x+7,y+6),phase,16,MINT if t in (280,560) else FG,True)
        text(board,(x+116,y+7),f'{t} ms',13,SUB)
    text(board,(18,485),'1× · 地影留地面，人物只叠一次规则高度。顶点峰值 48 px。',16,SUB)
    board.save(review/'poses.png')
    w,h=126,155
    native=rgb((w*6+24,h*6+75),INK)
    text(native,(12,9),'H5   /   36 个原地姿势 · 1×',23,FG,True)
    for i,(t,pic) in enumerate(src.items()):
        x,y=12+w*(i%6),47+h*(i//6)
        d=ImageDraw.Draw(native); d.rectangle((x,y,x+w-3,y+h-3),fill=BG)
        place(native,pic.crop((54,39,180,185)),(x,y))
        text(native,(x+5,y+4),f'{t:03d}',12,SUB)
    native.save(review/'native.png')

    for t in [280,560]:
        d=OUT/'pixel'/f'{t:03d}'
        order=['combined',*PARTS]; panel=rgb((230*3+20,317*2+69),INK)
        text(panel,(12,12),f'H5   /   {phases[t]}  {t} ms · 五件拆看',23,FG,True)
        for i,key in enumerate(order):
            x,y=10+230*(i%3),55+317*(i//3)
            ImageDraw.Draw(panel).rectangle((x,y,x+224,y+309),fill=BG)
            with Image.open(d/f'{key}.png') as pic:
                place(panel,enlarge(pic.crop((58,42,177,185)),2),(x-7,y+24))
            text(panel,(x+10,y+7),key,14,MINT if not i else FG)
        panel.save(review/f'parts-{t}.png')

    onion=rgb((800,408),INK)
    text(onion,(12,12),'H5   /   落地前后 · 叠图 2×',25,FG,True)
    for i,t in enumerate([40,520,560,600]):
        panel=Image.new(RGBA,(194,315),BG); d=ImageDraw.Draw(panel)
        ground=303; d.line((0,ground,194,ground),fill='#53718a')
        for k,ink in [(t-20,AMBER),(t+20,MINT),(t,None)]:
            shape=src[k]; lift=round(float(meta[k]['rule_lift_px']))
            if ink:
                shape=Image.new(RGBA,shape.size,ink)
                shape.putalpha(src[k].getchannel('A').point(lambda a:a*100//255))
            panel.alpha_composite(enlarge(shape,2),(102-256,ground-2*(180+lift)))
        text(panel,(8,5),f'{t} ms',15,FG,True)
        onion.paste(panel,(10+i*197,59))
    text(onion,(13,383),'橙：上一帧    绿：下一帧    蓝灰：实际地线    540 → 560 ms 恢复双鞋接地。',15,SUB)
    onion.save(review/'onion.png')

def publish():
    src,meta=unpack(); g=tracks(); durations=movies(src,meta,g); sheets(src,meta)
    files=[H5/'samples.csv',H5/'skeleton.json',H5/'ticks.csv', H7/'palette.csv',H7/'B/source/draw.py',
           H7/'B1/pixel/Head.png',H7/'B1/pixel/Expression.png',H7/'B1/poses/anchors.json']
    record(OUT/'checks.json',dict(python=platform.python_version(),Pillow=pillow,frames=len(src),parts=len(PARTS),
        alpha='0 or 255',merge_delta_pixels=0,contacts=[t for t,r in meta.items() if r['contacts']=='both'],
        phase_ms=[560,140,0],analysis_peak_px=48,trace_max_px=max(r['lift'] for r in g['stand']),
        fixed_tick_first_land=68,trace_scenarios=len(g),trace_rows=sum(map(len,g.values())),
        trace_end={k:[v[-1]['x'],v[-1]['y'],v[-1]['facing']] for k,v in g.items()},
        gif_duration_including_hold_ms=durations,source_files={str(p.relative_to(OUT.parents[1])).replace('\\','/'):SHA(p) for p in files},
        combined={f'{t:03d}':SHA(OUT/'pixel'/f'{t:03d}'/'combined.png') for t in src}))
    print('PASS · 36 local frames · 180 separable parts · 180 visibility masks · 414 trace rows · 12 GIFs')

if __name__=='__main__': publish()
