"""Build and verify E1 edge-v02 without importing the upstream exporter."""
from pathlib import Path
from hashlib import sha256
import csv, json
from PIL import Image, ImageOps, ImageChops, ImageFont, ImageDraw
import plate

OUT = Path(__file__).resolve().parent
E1, PACK, ROOT = OUT.parent, OUT.parents[1], OUT.parents[4]
TRIAL = PACK / 'scene-trial'
REVIEW = OUT / 'review'
inputs = {}

def digest(data): return sha256(data).hexdigest()
def source(path):
    inputs[path.relative_to(ROOT).as_posix()] = digest(path.read_bytes())
    return path
def read_json(path): return json.loads(source(path).read_text(encoding='utf-8-sig'))
def write_json(name, data): (OUT/name).write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n',encoding='utf8')
def read_rows(path, sep='\t'):
    with source(path).open(encoding='utf-8-sig') as fp:
        return list(csv.DictReader(fp, delimiter=sep))
def write_rows(name, rows):
    with (OUT/name).open('w',encoding='utf8',newline='') as fp:
        w=csv.DictWriter(fp, rows[0],delimiter='\t',lineterminator='\n')
        w.writeheader(); w.writerows(rows)
def rgba(path): return Image.open(source(path)).convert('RGBA')
def mass(a): return sum(a.histogram()[1:])
def edge(im, facing):
    bb = im.getbbox()
    return 64-bb[0] if facing == -1 else bb[2]-64

def run():
    for folder in [OUT/'frames', REVIEW]: folder.mkdir(exist_ok=True)
    for path in [E1/'source/guard.py', E1/'source/poses.py', E1/'README.md', TRIAL/'README.md', TRIAL/'check/edge.png']:
        source(path)
    for path in ['EnemyBrain.cs','BattleSimulation.cs']: source(ROOT/'Assets/Scripts/Combat'/path)
    enemy, = [r for r in read_rows(ROOT/'Config/Enemy.csv',',') if r['Id']=='watcher_guard']
    atk, = [r for r in read_rows(ROOT/'Config/EnemyAttack.csv',',') if r['Id']=='watcher_charge']
    assert [int(enemy['Radius']), *[int(atk[k]) for k in ['RangeDepth','Speed','WallStun','WarningMs','ActiveMs','RecoveryMs']]] == [24,52,520,0,900,500,1100]
    old = read_json(E1/'frames.json')
    assert old['root']==[64,116] and old['canvas']==[128,128] and old['ppu']==32
    for name in ['shadow.png','palette.csv']:
        (OUT/name).write_bytes(source(E1/name).read_bytes())
    stats, changed, pairs, hashes = [], [], {}, set()
    for key, poses in plate.clips.items():
        start = 0
        for i,((ms,pose),r) in enumerate(zip(poses,old['clips'][key],strict=True)):
            name=f'{key}_{i:02}'
            a = rgba(E1/r['file'])
            assert a.tobytes() == plate.g.draw(pose).tobytes() and digest(a.tobytes()) == r['rgba_sha256']
            assert [r['start_ms'],r['hold_ms'],r['root'],r['root_offset']] == [start,ms,[64,116],[0,0]]
            assert (r['far_sole'],r['near_sole']) == (list(pose[2][0]),list(pose[3][0]))
            start += ms
            b,face,bud = plate.render(key,i,pose)
            assert b.size == a.size == (128,128) and set(b.getchannel('A').get_flattened_data()) == {0,255}
            l,t,h,v = b.getbbox()
            assert 0 < l < h < 128 and 0 < t < v <= 116
            assert a.crop((0,113,128,128)).tobytes() == b.crop((0,113,128,128)).tobytes()
            if face:
                assert b.getpixel(face)[3] == b.getpixel(bud)[3] == 255
                r.update(brow_tip=bud,plate_top=face)
                changed.append(name)
            else: assert a.tobytes() == b.tobytes()
            pairs[name] = a,b
            if key in old['charge']:
                for d in [-1,1]:
                    before,after = (a,b) if d==-1 else (ImageOps.mirror(a),ImageOps.mirror(b))
                    prior,now = edge(before,d),edge(after,d)
                    contact = key=='active'
                    if contact:
                        assert now==24 and face[0]==40 and bud[0]>40
                        assert after.getchannel('A').crop((40 if d==-1 else 87,0,41 if d==-1 else 88,128)).histogram()[255] >= 10
                    wall = 68 if d<0 else 1126
                    center = wall-d*24
                    stats.append(dict(frame=name, facing=d, startMs=r['start_ms'], holdMs=ms,
                        phaseCanHit=int(contact), oldReach=prior, newReach=now, oldOver=prior-24 if contact else '',
                        newOver=now-24 if contact else '', plane=wall, wallCenter=center,
                        oldWallEdge=center+d*prior, newWallEdge=center+d*now,
                        screenClipped=max(0,now-92)))
            r.update(bbox=b.getbbox(),rgba_sha256=digest(b.tobytes()))
            hashes.add(r['rgba_sha256'])
            b.save(OUT/r['file'])
            assert Image.open(OUT/r['file']).tobytes() == b.tobytes()
        assert start==old['duration_ms'][key]
    assert len(pairs)==56 and len(changed)==19
    old.update(version=2,revision='edge-v02', unique_rgba=len(hashes), changed=changed,
               brow_tip_note='Folded finial when plate_top present. Plate front at x40 only on active; gameplay owns hits.')
    write_json('frames.json',old)
    write_rows('edges.tsv',stats)
    print(f'{len(pairs)} slots, {len(hashes)} unique, {len(changed)} revised, {len(stats)} edge checks')
    return pairs,old

def board(path,title,cells,cols,scale=2):
    w,h = cells[0][1].size
    sx,sy = w*scale + 12,h*scale + 42
    canvas = Image.new('RGB',(sx*cols+12,sy*((len(cells)+cols-1)//cols)+50),'#20202c')
    pen = ImageDraw.Draw(canvas)
    pen.text((12,10),title,'#ffdb96',font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',19))
    for j,(caption,tile) in enumerate(cells):
        x,y = 12+(j%cols)*sx,48+(j//cols)*sy
        assert tile.size==(w,h)
        pen.text((x,y),caption,'#e8e9fb',font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15))
        canvas.paste(tile.resize((w*scale,h*scale),0),(x,y+27))
    canvas.save(REVIEW/path)

def inspect(pairs):
    snaps = {r['id']:r for r in read_rows(TRIAL/'snapshots.tsv')}
    ids = ['04-horn-miss','05-horn-before','06-missed','07-hit']
    layers = {(r['id'],r['owner']):r for r in read_rows(TRIAL/'layers.tsv') if r['role']=='body'}
    files = {r['uid']: Path(r['file']).stem for r in read_rows(TRIAL/'imports.tsv')}
    measured = {r['id']:r for r in read_rows(TRIAL/'visibility.tsv') if r['owner']=='watcher-1' and r['role']=='body'}
    evidence = read_json(TRIAL/'evidence.json')
    hero = rgba(ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png')
    background = rgba(PACK/'S1/preview/battle_mountain.png').convert('RGB')
    shadow = rgba(E1/'shadow.png')
    cells,stats = [],[]
    for sample in ids:
        snap = snaps[sample]
        file = 'native/'+sample+'.png'
        base = rgba(TRIAL/file).convert('RGB')
        assert digest((TRIAL/file).read_bytes()) == evidence['hashesSHA256'][file]
        enemy,player = layers[sample,'watcher-1'], layers[sample,'hero']
        assert int(enemy['order'])<int(player['order']) and enemy['flip']==player['flip']=='False'
        name = files[enemy['uid']]
        old,new = pairs[name]
        x,y = int(enemy['x']),int(enemy['y'])
        p = x-64,y-116
        hm = Image.new('L',base.size)
        hm.paste(hero.getchannel('A'),(int(player['x'])-64,int(player['y'])-128))
        mask = hm.crop((*p,p[0]+128,p[1]+128))
        counts = [(mass(im.getchannel('A')),mass(ImageChops.multiply(mask,im.getchannel('A')))) for im in (old,new)]
        assert counts[0] == tuple(int(measured[sample][k]) for k in ['ink','covered'])
        if sample == ids[0]: assert x==310 and x-edge(old,-1)==261 and int(player['x'])==280 and x-24==286
        # Replace the body only. Old pose may hide the floor and enemy shadow.
        clean = background.copy()
        clean.paste(shadow,p,shadow)
        revised = base.copy()
        om = Image.new('L',base.size); om.paste(old.getchannel('A'),p)
        revised.paste(clean,(0,0),om)
        revised.paste(new,p,new)
        revised.paste(base,(0,0),hm)
        assert not ImageChops.multiply(ImageChops.difference(base,revised).convert('L'),hm).getbbox()
        def cut(im): return im.crop((195,374,377,524))
        hp = int(snap['hp'])
        stats.append(dict(id=sample,frame=name,center=snap['x'],playerX=snap['playerX'],hp=hp,
            oldEdge=x-edge(old,-1),newEdge=x-edge(new,-1),planeAtRoundedCenter=x-24,
            oldInk=counts[0][0],oldCovered=counts[0][1],newInk=counts[1][0],newCovered=counts[1][1]))
        if sample == ids[1]: continue
        cap = {'04-horn-miss':'A　491.67 ms', '06-missed':'A　未中', '07-hit':'B　命中'}[sample]
        cells.extend([(cap+f'　原相机 · HP {hp}',cut(base)),('同拍换图 · 玩家在前',cut(revised))])
        for frame,im in [(old,base),(new,revised)]:
            raised = im.copy(); raised.paste(frame,p,frame)
            pen = ImageDraw.Draw(raised)
            for xpos,col in [(280,'white'),(x-24,'#37f8ea')]: pen.line((xpos,381,xpos,516),fill=col)
            u = x-edge(frame,-1)
            if u != x-24: pen.line((u,381,u,516),fill='#ffa843')
            desc = ('旧' if frame is old else '新')+f'前置　外缘 {u}　基准 {x-24}'
            cells.append((desc,cut(raised)))
    board('edge.png','末段　白：击退前脚点　青：中心−24　橙：不同于青线的外缘　/　后两列仅供检查，恢复帧不再判伤',cells,4)
    write_rows('occlusion.tsv',stats)
    for path,h in inputs.items():
        if path in evidence['sourceSHA256']: assert h==evidence['sourceSHA256'][path],path
    return background,shadow

def show(pairs,manifest,background,shadow):
    walls=[]
    for key in ['warning_05','active_09','recover_00']:
        for d,x in [(-1,92),(1,1102)]:
            for version,body in enumerate(pairs[key]):
                scene=background.copy()
                where=x-64,384
                scene.paste(shadow,where,shadow)
                if d==1: body=ImageOps.mirror(body)
                scene.paste(body,where,body)
                pen=ImageDraw.Draw(scene)
                pen.line((x,503,x,508),'white')
                wall=x+d*24
                pen.line((wall,396,wall,419),'#5dfff0')
                pen.line((wall,501,wall,513),'#5dfff0')
                start=0 if d<0 else 1010
                walls.append((f'{key}　'+('旧','新')[version]+f'　外缘 {x+d*edge(body,d)}',scene.crop((start,387,start+184,520))))
    board('walls.png','S1 贴墙摆位　左两列向左，右两列向右　/　青刻度：68、1126　白：脚锚　仅中排为攻击',walls,4)
    strip=[]
    for oldnew in [0,1]:
        for k in ['warning_01','warning_02','warning_05','active_00','active_09','recover_00','recover_05']:
            tile=Image.new('RGB',(128,128),'#37384b')
            body=pairs[k][oldnew]
            tile.paste(body,(0,0),body)
            strip.append((('旧','新')[oldnew]+' '+k,tile))
    board('native.png','1:1　抬角入扣 → 亮面冲刺 → 松扣',strip,7,1)
    board('detail.png','4×　嵌入式铜撞面 · 装饰向上折入', [strip[i] for i in [2,4,5,9,11,12]],3,4)
    frames=[]; holds=[]; onion=[]; last=None
    for key,bias in [('warning',0),('active',900),('recover',1400)]:
        for r in manifest['clips'][key]:
            name=Path(r['file']).stem
            prev,now=pairs[name]
            stamp = Image.new('RGB',(128,128),'#343648')
            a=now.getchannel('A')
            if last is not None:
                stamp.paste('#ef746b',mask=last)
            stamp.paste('#65dfc0',mask=a)
            if last is not None:
                stamp.paste('#b2b4bd',mask=ImageChops.multiply(a,last))
            last=a
            onion.append((name,stamp))
            ms=r['start_ms']+bias
            reel=Image.new('RGB',(432,270),'#20202c')
            px=346-round(max(0,min(500,ms-900))*.52)
            for i,body in enumerate([prev,now]):
                layer=Image.new('RGB',(432,128),'#38394b')
                d=ImageDraw.Draw(layer)
                d.text((8,7),('E1 v01','E1 v02')[i],fill='#ffde99',font_size=14)
                d.text((344,7),f'{ms:4d} ms',fill='white',font_size=14)
                d.line((8,116,424,116),fill='#606174')
                layer.paste(shadow,(px-64,0),shadow)
                layer.paste(body,(px-64,0),body)
                reel.paste(layer,(0,142*i))
            frames.append(reel.resize((864,540),0));holds.append(r['hold_ms'])
    board('onion.png','邻帧轮廓　红：前帧　青：当前　灰：交集',onion,6,1)
    for file,rate in [('charge.gif',1),('slow.gif',4)]:
        times=[v*rate for v in holds]
        frames[0].save(REVIEW/file,save_all=True,append_images=frames[1:],duration=times,loop=0,optimize=False)
        with Image.open(REVIEW/file) as gif:
            assert gif.n_frames==24 and sum(times)==2500*rate
            for i,ms in enumerate(times):
                gif.seek(i); gif.load()
                assert gif.info['duration']==ms
            print(file,gif.n_frames,sum(times))

if __name__=='__main__':
    pairs,manifest=run()
    background,shadow=inspect(pairs)
    show(pairs,manifest,background,shadow)
    write_json('inputs.json',inputs)
