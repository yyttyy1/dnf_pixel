"""P63. Default: derive and compare in private scratch. --publish updates the deliverable only."""
import hashlib, itertools, json, re, shutil, sys
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont

PACK = Path(__file__).resolve().parent
AGENTS = PACK.parents[3]
BASE = AGENTS/'tmp/p4-j26'
WORK = AGENTS/'tmp/p4-prep-p63'
STAGE = WORK/'build'
sys.path.insert(0,str(PACK/'source'))
from lanterns import SIZE, THEMES, paint

ROOT_HASH = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
DEST = Path('Resources/TownV02/Festival')
MOD = {'roof': (832,290), 'sign': (440,340), 'paving': (672,536), 'festival': (350,505)}
PLACEMENTS = (0,0,0,1,1,2,2,3,3,4,4,4,5,5,5)

def check(test, why):
    if not test: raise ValueError(why)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def output(name, text):
    path = STAGE/name
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_bytes(text.encode('utf-8'))

def save(name, image):
    path = STAGE/name
    path.parent.mkdir(exist_ok=True,parents=True)
    image.save(path, 'PNG', compress_level=9)

def frame(image,i,w,h):
    x,y=i%(image.width//w)*w,i//(image.width//w)*h
    return image.crop((x,y,x+w,y+h))

def get_inputs():
    data = (BASE/'candidate.sha256').read_bytes()
    check(digest(data)==ROOT_HASH, 'J26 freeze mismatch')
    refs = {k:v for v,k in (s.split('  ',1) for s in data.decode('utf-8-sig').splitlines())}
    used = [ROOT_HASH+'  candidate.sha256']
    def load(name):
        data = (BASE/'Project'/name).read_bytes()
        check(digest(data)==refs[name],name)
        dest = WORK/'input'/name
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(data)
        used.append(refs[name]+'  Project/'+name)
        return dest
    rt = 'Assets/Campaign/Runtime/'
    code = {}
    for folder,files in [('Adventure','TownCanvas TownWalkV02 CampaignTown TownDecorations QuayCanvas'),
                         ('Features/residents','ResidentStories ResidentStreet'), ('Features/j09','TownRumors LandmarkHud'),
                         ('Progression','ChapterClaims')]:
        for name in files.split():
            code[name]=load(rt+folder+'/'+name+'.cs').read_text('utf-8-sig')
    images = {}
    town = 'Assets/Resources/TownV02/'
    for path in sorted(refs):
        if not path.startswith(town) or not path.endswith('.bytes'): continue
        key = path[len(town):-6]
        if key.startswith('Hero/') or (key.startswith('Quay/') and key not in ['Quay/quay','Quay/waymarks-24']): continue
        f = load(path)
        if key in ['broken','repaired']:
            images[key] = Image.frombytes('L',SIZE,f.read_bytes())
        else:
            with Image.open(f) as im: images[key] = im.convert('RGBA')
    for code_id in '01A 02B 03B 04A 05B 06B'.split():
        with Image.open(load('Assets/Resources/P4/idle/'+code_id+'.png')) as im:
            images[code_id] = im.convert('RGBA')
    output('inputs.sha256','\n'.join(used)+'\n')
    print('J26 frozen inputs:',len(used)-1)
    return images,code

def scene(images,code):
    sites = re.findall(r'\("(\w+)", "[^"]+", (\d+), (\d+)\)',code['TownWalkV02'])
    people = re.findall(r'\("(\w+)", "[^"]+", "[^"]+", "[^"]+", (\d+), (\d+)\)',code['ResidentStories'])
    coords = re.findall(r'Layer\(state\.\w+, (\d+), (\d+)\)',code['TownDecorations'])
    locations = re.findall(r'Layer\((\d+), (\d+), ',code['LandmarkHud'])
    check((len(sites),len(people),len(coords),len(locations))==(12,6,6,5),'Town layout changed')
    xy = lambda p: tuple(map(int,p))
    decor = [(frame(images['chapter_decor'],i,96,96),xy(coords[k])) for i,k in enumerate(PLACEMENTS)]
    origins = dict(zip(['shift','ferry','well','copper','gate'],map(xy,locations)))
    rumors = {name[7:]:(im,origins[name[7:].split('_')[0]]) for name,im in images.items() if name.startswith('Rumors/')}
    check(len(rumors)==9, 'Landmarks')
    layers = {}
    def mask(group): return layers.setdefault(group, Image.new('L',SIZE))
    def mark(group,im,pos=(0,0)):
        layer=mask(group); x,y=pos
        a = im if im.mode=='L' else im.getchannel('A')
        layer.paste(ImageChops.lighter(layer.crop((x,y,x+im.width,y+im.height)),a),pos)
    def box(group,x,y,w,h): mask(group).paste(255,(x,y,x+w,y+h))
    for k,img in images.items():
        if k in ('broken','repaired') or k.startswith('town_') and k!='town_base': mark(k,img)
    for key,(im,p) in rumors.items(): mark('Rumors/'+key,im,p)
    for i,(im,p) in enumerate(decor): mark('chapter_decor/'+str(i),im,p)
    for key,sx,sy in sites:
        x,y=int(sx),int(sy)
        ImageDraw.Draw(mask('hotspots')).ellipse([x-40,y-40,x+40,y+40],255)
    actors=[]
    for i,((key,sx,sy),cid) in enumerate(zip(people,'01A 02B 03B 04A 05B 06B'.split())):
        x,y=int(sx),int(sy)
        box('residents',x-32,y-75,64,81)
        actors.append((frame(images[cid],i*3,64,64),(x-32,y-58)))
    box('south',742,542,192,96)
    box('spawn',697,700,46,58)
    for key,(x,y) in MOD.items(): box('P52/'+key,x,y,64,32)
    return layers,decor,rumors,actors

def verify(layers, sets):
    counts={}
    errors=[]
    for theme,img in sets.items():
        check(img.mode=='RGBA' and img.size==SIZE,theme)
        alpha=img.getchannel('A')
        hist=alpha.histogram()
        check(hist[255]>5000 and hist[0]>SIZE[0]*SIZE[1]*.94 and sum(hist[1:255])>500,theme+' transparency')
        counts[theme]={'visible':sum(hist[1:]),'solid':hist[255]}
        for key,mask in layers.items():
            overlap=ImageChops.darker(mask,alpha).getbbox()
            if overlap: errors.append((theme,key,overlap))
    check(not errors,errors)
    print('No overlap with',len(layers),'masks.', counts)
    return counts

def make():
    images,code=get_inputs()
    layers,decor,rumors,actors=scene(images,code)
    sets = {}
    index = dict(origin='top-left',units='px',size=list(SIZE),atlas='lanterns.png',scenes=[],modSlots=MOD)
    atlas = Image.new('RGBA',(SIZE[0],SIZE[1]*2))
    for n,(key,theme) in enumerate(zip(['CopperLeaf','PaperKite'],THEMES)):
        im,pins=paint(theme)
        sets[theme]=im
        atlas.paste(im,(0,SIZE[1]*n))
        index['scenes'].append(dict(id=key,key='TownV02/Festival/'+theme,rect=[0,n*SIZE[1],*SIZE],garlands=pins))
    counts=verify(layers,sets)
    for i,(theme,im) in enumerate(sets.items()):
        path = DEST/(theme+'.bytes')
        save(path,im)
        index['scenes'][i].update(counts[theme],sha256=digest((STAGE/path).read_bytes()))
    save('lanterns.png',atlas)
    union=ImageChops.lighter(*(i.getchannel('A') for i in sets.values())).point(lambda a: 255 if a else 0)
    save('protected.png',union)
    output('index.json',json.dumps(index,ensure_ascii=False,indent=2)+'\n')
    return images,decor,rumors,actors,sets,layers

def replay(images,decor,rumors,actors,sets,layers):
    """Exercise overlay-only combinations, independent of gameplay save or progression code."""
    def stage(route,chapter,branch,ending):
        scene = images['town_base'].copy()
        def put(name): scene.alpha_composite(images['town_'+name])
        if route==1: put('bridge_open')
        put('clock_ringing' if route==2 else 'clock_stopped')
        if chapter: put('lamp_gate_on')
        if ending>=10: put('lamps_all_on')
        if chapter>=2: put('inn_open')
        if ending>=10: put('lamplighter_rescued')
        pieces = [route,3+branch%2,5+(branch//2)%2,7+branch//4][:chapter]
        if ending: pieces.append(ending)
        for i in [*pieces,14 if chapter==4 else (13 if chapter==3 else 12)]: scene.alpha_composite(*decor[i])
        for i,key in enumerate(('shift','ferry','well'),2):
            if chapter>=i:
                suffix = '_lit' if ending==11 else ('_rope' if key=='ferry' else '')
                scene.alpha_composite(*rumors[key+suffix])
        if chapter>=2: scene.alpha_composite(*rumors['copper'])
        if chapter>=4: scene.alpha_composite(*rumors['gate'])
        return scene

    def display(bg,chapter,overlay):
        pic = bg.copy()
        if overlay is not None: pic.alpha_composite(overlay)
        if chapter==4:
            pic.alpha_composite(frame(images['Quay/quay'],9,80,80),(806,542))
            pic.alpha_composite(frame(images['Quay/waymarks-24'],6,24,24),(902,566))
        for actor in actors: pic.alpha_composite(*actor)
        return pic

    # Single-pixel regressions: even the faintest fringe in a protected area must fail.
    rejected = []
    bad = sets[THEMES[0]].copy()
    for key in ['town_lamps_all_on','chapter_decor/11','hotspots','residents','P52/festival','town_clock_ringing','repaired']:
        mask = layers[key]
        i = next(i for i,v in enumerate(mask.tobytes()) if v)
        point = i%SIZE[0],i//SIZE[0]
        original = bad.getpixel(point)
        bad.putpixel(point,(0,0,0,1))
        try: verify({key:mask},{'bad':bad})
        except ValueError as err:
            check(key in str(err),err)
            rejected.append(key)
        else: raise ValueError('missed '+key)
        bad.putpixel(point,original)

    blocked = Image.new('L',SIZE)
    for mask in layers.values(): blocked = ImageChops.lighter(blocked,mask)
    blocked = blocked.point(lambda a: 255 if a else 0)
    check(not ImageChops.darker(blocked,Image.open(STAGE/'protected.png')).getbbox(),'protected union')
    tex = Image.open(STAGE/'lanterns.png')
    loaded = {'off':None}
    for n,key in enumerate(THEMES):
        img = Image.open(STAGE/DEST/(key+'.bytes'))
        check(img.format=='PNG' and img.mode=='RGBA' and img.size==SIZE,key)
        check(img.tobytes()==frame(tex,n,*SIZE).tobytes(),key+' atlas')
        loaded[key]=img
    fixture = [(0,0,0,0)]
    for r in range(3):
        fixture.extend((r,c,b,0) for c in range(1,5) for b in range(1<<(c-1)))
        fixture.extend((r,4,b,e) for b,e in itertools.product(range(8),range(9,12)))
    rows=['route,chapter,branch,table,scene,rgba_sha256']
    unique=set()
    samples={}
    for route,ch,branch,ending in fixture:
        bg=stage(route,ch,branch,ending)
        stamp=(route,ch,branch,ending)
        baseline = display(bg,ch,None)
        for name,overlay in loaded.items():
            p=display(bg,ch,overlay)
            sha=digest(p.tobytes())
            check(sha not in unique, ('indistinct scene',stamp,name))
            unique.add(sha)
            if overlay is not None:
                delta = ImageChops.difference(p,baseline).convert('RGB')
                check(delta.getbbox() and not Image.composite(delta,Image.new('RGB',SIZE),blocked).getbbox(),stamp)
            if stamp in [(0,4,5,9),(1,4,5,10),(2,4,5,11)]: samples[route,name]=p
            rows.append(','.join(map(str,(*stamp,name,sha))))
        check(display(bg,ch,None).tobytes()==baseline.tobytes(),'restore '+str(stamp))
    output('checks/composites.csv','\n'.join(rows)+'\n')
    print(len(unique),'unique composites;',len(fixture),'restores;',len(rejected),'rejected')
    return samples

def contact_sheets(samples):
    # All crops at the source grid; Chinese headings and separators live outside the samples.
    fonts={s:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',s) for s in [13,16,22]}
    def text(x,y,line,size=16,color='#f9eacc'):
        ImageDraw.Draw(sheet).text((x,y),line,font=fonts[size],fill=color,anchor='lm')
    scenes=[('off','原景','#ccd1cf'),(THEMES[0],'铜叶','#ffbc57'),(THEMES[1],'纸鸢','#6de3cf')]
    sheet=Image.new('RGB',(1536,1088),'#191526')
    text(20,29,'暮铃镇   /   百工灯会',22)
    text(284,31,'桥头、钟楼、街灯、交班桌、南门与裂墙   ·   同行只切换花灯',16,'#c9bfd0')
    crops=[(103,343),(1218,176),(329,274),(430,500),(567,649),(1240,496)]
    for col,(key,title,accent) in enumerate(scenes):
        left = 20+col*504
        text(left,75,title,22,accent)
        text(left+72,77,'桥头    /    钟楼    /    西街            桌席    /    南门    /    裂墙',13,'#c9bfd0')
        for route,legend in enumerate(['普通   ·   留门     /     仅镇口灯','桥路   ·   灯下交班     /     已救点灯人','钟路   ·   满座     /     四盏灯已亮']):
            y=118+route*327
            text(left,y,legend,16)
            for i,(x,top) in enumerate(crops):
                sheet.paste(samples[route,key].crop((x,top,x+160,top+140)),(left+i%3*164,y+20+i//3*144))
    save('checks/routes.png',sheet)
    sheet=Image.new('RGB',(1328,1248),'#191526')
    text(16,28,'铃庭与南门   /   同一桥路、灯下交班',22)
    text(705,30,'原尺寸 640 × 360   ·   章饰、居民与南街阵均来自 J26 离线合成',16,'#c9bfd0')
    for row,(key,title,accent) in enumerate(scenes):
        y=74+row*394
        text(16,y,title,16,accent)
        text(672,y,'南门出生视野',16,accent)
        for i,(x,top) in enumerate([(374,155),(400,504)]):
            sheet.paste(samples[1,key].crop((x,top,x+640,top+360)),(16+656*i,y+16))
    save('checks/views.png',sheet)
    sheet=Image.new('RGB',(1212,512),'#191526')
    for j,(key,title,accent) in enumerate(scenes[1:]):
        y=22+248*j
        text(12,y,title+'   /   西街树梢   ×4',16,accent)
        text(640,y,'南街门内   ×4',16,accent)
        for i,rect in enumerate([(365,279,520,333),(829,667,969,721)]):
            region=samples[1,key].crop(rect)
            sheet.paste(region.resize((region.width*4,region.height*4),Image.Resampling.NEAREST),(12+628*i,y+16))
    save('checks/details.png',sheet)

def deliver(publish):
    names=[DEST/(t+'.bytes') for t in THEMES]
    names+=list(map(Path,['inputs.sha256','index.json','protected.png','lanterns.png',
                          'checks/composites.csv','checks/routes.png','checks/views.png','checks/details.png']))
    output('outputs.sha256',''.join(f'{digest((STAGE/n).read_bytes())}  {n.as_posix()}\n' for n in names))
    for name in [*names,Path('outputs.sha256')]:
        if publish:
            (PACK/name).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(STAGE/name, PACK/name)
        check((PACK/name).read_bytes()==(STAGE/name).read_bytes(),str(name)+' drift')
    print('Verified',len(names),'files and manifest')

if __name__=='__main__':
    check(sys.argv[1:] in ([],['--publish']),'Use --publish or no arguments')
    contact_sheets(replay(*make()))
    deliver('--publish' in sys.argv)
