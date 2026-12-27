"""Offline art boards. Never read a game profile or run a Player."""
from PIL import Image, ImageDraw, ImageFont, ImageChops
from poses import C, NN, OUT, MS, composite, FACES
from clips import bridge
from pathlib import Path

REV = OUT/'review'
BG, PANEL, LINE, INK, MINT, GOLD = '#162136','#2b3a54','#536985','#f8f2d9','#9eead9','#ffca82'
FONTS = Path('C:/Windows/Fonts/msyhbd.ttc')
TOWN = (112,84)


def label(m, xy, text, size=16, color=INK, anchor='lm'):
    font = ImageFont.truetype(str(FONTS),size) if FONTS.is_file() else ImageFont.load_default(size)
    ImageDraw.Draw(m).text(xy,text,font=font,fill=color,anchor=anchor)


def gif(frames,file):
    # One palette for every scene, no dither crawl and no time drift.
    sample = Image.new('RGB',(frames[0].width*4,frames[0].height))
    for n in range(4):
        sample.paste(frames[n*len(frames)//4],(n*frames[0].width,0))
    palette = sample.quantize(256)
    output = [v.convert('RGB').quantize(palette=palette,dither=Image.Dither.NONE) for v in frames]
    output[0].save(file,save_all=True,append_images=output[1:],duration=MS,loop=0,disposal=1,optimize=False)
    with Image.open(file) as f:
        t = 0
        for i in range(f.n_frames):
            f.seek(i)
            assert f.convert('RGB').tobytes()==output[t//MS].convert('RGB').tobytes(),file
            t += f.info['duration']
        assert t==len(frames)*MS and f.info['loop']==0


def apng(seq,file):
    frames = [composite(data) for data,dx in seq]
    frames[0].save(file,save_all=True,append_images=frames[1:],duration=MS,loop=0,disposal=0,blend=0)
    with Image.open(file) as f:
        assert f.n_frames==len(seq)
        for i,m in enumerate(frames):
            f.seek(i)
            assert f.convert('RGBA').tobytes()==m.tobytes() and f.info['duration']==MS,file


def cell(frame, delta=0, tall=False):
    im = composite(frame)
    y = 48 if tall else 82
    b = Image.new('RGBA',(140,192-y),PANEL)
    d = ImageDraw.Draw(b)
    d.line((0,180-y,139,180-y),LINE)
    for x in range(-delta%24,140,24):
        d.line((x,181-y,x,183-y),LINE)
    d.ellipse((53,178-y,87,182-y),'#18263b')
    b.alpha_composite(im,(-58,-y))
    return b


def loops(book, action):
    label_name = '轻步' if action=='walk' else '疾跑'
    seqs = [book[action+'-'+v] for v in FACES.values()]
    tags = ['落脚','压低','经过','提身','换脚','压低','经过','提身'] if action=='walk' else ['着地','压低','蹬地','腾空','换脚','压低','蹬地','腾空']
    board = Image.new('RGBA',(8*144+4,2*134+44),BG)
    label(board,(16,21),'红发召唤师   /   '+label_name+'     ·     100 ms × 8     ·     右向 / 左向',18,MINT)
    motions = []
    for i in range(8):
        pair = Image.new('RGBA',(284,110),BG)
        for r, seq in enumerate(seqs):
            data,dx = seq[i]
            panel = cell(data, sum(x[1] for x in seq[1:i+1]))
            board.paste(panel,(4+i*144,44+r*134))
            label(board,(74+i*144,164+r*134),f'{i+1:02}  {tags[i]}',13,GOLD if i%4==3 else INK,'mm')
            pair.paste(panel,(144*r,0))
        motions.append(C.scaled(pair,3))
    gif(motions*2,REV/(action+'.gif'))
    board.save(REV/(action+'-1x.png'))
    grouped = Image.new('RGBA',(4*144,4*134),BG)
    for n in range(4):
        x,y = 4+n%2*576,44+n//2*134
        grouped.paste(board.crop((x,y,x+576,y+134)),(0,n*134))
    C.scaled(grouped,4).save(REV/(action+'-4x.png'))
    for d,seq in zip(FACES.values(), seqs):
        apng(seq,REV/(action+'-'+d+'.png'))
    for i in range(8):
        left, right = [composite(s[i][0]) for s in seqs]
        diff = ImageChops.difference(left,right.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
        assert diff.getbbox(alpha_only=False)


def route(book):
    # Start on the approved idle, accelerate, recover the walk, turn to the
    # other side and repeat. Endpoint frames are consumed only once.
    idle = book['idle'][0]
    line = [(idle,'站街')]*3
    def add(seq, caption):
        for frame in seq:
            if composite(line[-1][0][0]).tobytes()==composite(frame[0]).tobytes():
                continue
            line.append((frame,caption))
    for side,d in FACES.items():
        t = bridge(side)
        walk = book['walk-'+d]
        run = book['run-'+d]
        if side==1:
            add(book['start-right'],'起步')
            assert composite(line[-1][0][0]).tobytes()==composite(walk[1][0]).tobytes()
            add(walk[2:t+1],'走路')
        else:
            add(book['turn-right-to-left'],'转向')
        add(walk[t+1:]+walk[:t+1],'走路')
        add(book['accelerate-'+d],'加速')
        k = (t+4)%8
        assert composite(line[-1][0][0]).tobytes()==composite(run[k][0]).tobytes()
        add(run[k+1:]+run[:k+1],'跑步')
        add(book['brake-'+d],'减速')
        assert composite(line[-1][0][0]).tobytes()==composite(walk[t][0]).tobytes()
        if side==-1:
            add(book['stop-left'],'收步')
    assert composite(line[-1][0][0]).tobytes()==composite(idle[0]).tobytes()
    return line


def town(book):
    data = route(book)
    sword = Image.open(C.SW/'motion-link-v01/frames/i00.png').convert('RGBA').resize(TOWN,NN)
    world = Image.open(C.TW/'districts-v02/world.png').convert('RGBA').crop((620,368,869,492))
    floor = Image.open(C.TW/'nav-v02/walk-broken.png').convert('L')
    frames, strips = [], []
    delta = 0
    samples = []
    for n,((frame,dx),text) in enumerate(data):
        delta += dx
        x = 731+round(delta*7/16)
        small = composite(frame).resize(TOWN,NN)
        if n==0:
            heights = [79-m.getbbox()[1] for m in (small,sword)]
            assert heights==[36,48]
        p = world.copy()
        for u,m in [(675,sword),(x,small)]:
            assert floor.getpixel((u,463))==255
            xx,yy = u-620,95
            for off,w,h in [(-2,20,4),(-1,26,2)]:
                p.alpha_composite(Image.new('RGBA',(w,h),'#37232552'),(xx-w//2,yy+off))
            p.alpha_composite(m,(xx-56,yy-79))
        frames.append(C.scaled(p,3))
        if n==0 or text!=data[n-1][1]:
            samples.append((text,p))
        tile = C.scaled(cell(frame,delta,True),4)
        label(tile,(20,24),text,20,MINT)
        strips.append(tile)
    gif(frames,REV/'town.gif')
    gif(strips,REV/'transitions.gif')
    board = Image.new('RGBA',(3*253+4,((len(samples)+2)//3)*154+4),BG)
    for i,(name,pic) in enumerate(samples):
        x,y = 4+i%3*253,4+i//3*154
        label(board,(x+5,y+11),name,14,MINT)
        board.paste(pic,(x,y+24))
    board.save(REV/'town-1x.png')
    return dict(heights=heights,routeCount=len(data),walkable=True,depth=463)


def wardrobe(book):
    from build import split
    labels = ['无杖补底','原杖','遮挡＋手','空手','原稿复合']
    board = Image.new('RGBA',(5*78,4*96+24),BG)
    for j,title in enumerate(labels):
        label(board,(39+j*78,12),title,12,MINT,'mm')
    for i,(a,k) in enumerate([('idle',35),('walk-right',0),('run-right',7),('run-left',1)]):
        images = split(book[a][k][0][0])
        for j,n in enumerate(['BehindWeapon','Weapon','InFrontOfWeapon','Unarmed','Full']):
            panel = Image.new('RGBA',(76,94),PANEL)
            panel.alpha_composite(images[n],(-90,-90))
            board.paste(panel,(1+78*j,24+96*i))
    C.scaled(board,3).save(REV/'wardrobe.png')


def review(book):
    REV.mkdir(exist_ok=True)
    for a in ('walk','run'):
        loops(book,a)
    wardrobe(book)
    return town(book)
