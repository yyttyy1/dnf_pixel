"""Offline exact-size comparison, reading approved workspace paths only. No Unity writes."""
import sys
sys.dont_write_bytecode=True
from export import OUT,SIZE,RP,Image,ET,zipfile,io,hashlib,json
from PIL import ImageDraw,ImageFont,ImageChops,ImageStat
import math,csv

ART=OUT.parents[1];ROOT=ART.parents[1];S=ART/'swordsman/2026-12-25';P=OUT.parent;R=OUT/'review'
SEEN={}
def get(path):
    b=path.read_bytes();SEEN[path.relative_to(ROOT).as_posix()]=hashlib.sha256(b).hexdigest();return b
def png(path):return Image.open(io.BytesIO(get(path))).convert('RGBA')
F3=json.loads(get(P/'F3/manifest.json'))
SC=json.loads(get(S/'H7/scale.json'))
pal={x['sample_id']:x['hex_srgb'] for x in csv.DictReader(get(S/'H1/palette.csv').decode('utf-8-sig').splitlines())}
assert pal['L3.1']=='#242333' and pal['H1.5']=='#FFFFFF'
clips=F3['clips'];files=list(RP)
hero=png(ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png')
assert list(hero.size)==SC['idle_canvas']
def bg(i):return Image.open(OUT/'preview'/(files[i-1]+'.png')).convert('RGBA')
def save(im,name): im.convert('RGB').save(R/(name+'.png'))
def sh(im,x,y,scale=1):
    m=Image.new('RGBA',(64,14));p=m.load()
    for u in range(64):
        for v in range(14):
            f=((u-31.5)/32)**2+((v-6.5)/7)**2
            if f<=1:p[u,v]=(38,15,23,80 if f>.65 else 142)
    w,h=round(64*scale),round(14*scale)
    im.alpha_composite(m.resize((w,h),Image.Resampling.NEAREST),(x-w//2,y-h//2))
def body(im,kind,x,y,flip=False):
    if kind=='hero':pic=hero;u,v=64,SC['idle_boot_bottom_exclusive']['R']
    elif kind=='idle+13':pic=hero;u,v=64,115
    else:
        pic=png(P/kind)
        u,v=(64,116) if pic.width==128 else (128,212)
    if flip:pic=pic.transpose(Image.Transpose.FLIP_LEFT_RIGHT);u=pic.width-u
    im.alpha_composite(pic,(x-u,y-v))
def signal(im,kind,x,y,left=False):
    c=clips[kind];a,b=c['origin'];f=c['frames'][8]['frame'];u,v,w,h=[f[i] for i in ['x','y','w','h']]
    m=png(P/'F3'/c['image']).crop((u,v,u+w,v+h))
    if left:m=m.transpose(Image.Transpose.FLIP_LEFT_RIGHT);a=w-a
    layer=Image.new('RGBA',SIZE);layer.alpha_composite(m,(x-a,y-b))
    if kind.endswith('charge'):
        d=ImageDraw.Draw(layer)
        if left:d.rectangle((0,0,67,671),fill=(0,0,0,0))
        else:d.rectangle((1127,0,1193,671),fill=(0,0,0,0))
    im.alpha_composite(layer)

def current(im,kind,x,y):
    # CombatSliceView at p=.5: approx. sRGB tint; Point-sampled TrainingSprites ellipse.
    a=F3['attacks'][kind];fx=Image.new('RGBA',SIZE);d=ImageDraw.Draw(fx)
    if a['shape']=='sweep':d.rectangle((x-a['travel'],y-3,x-1,y+2),(255,105,43,230))
    else:
        w,h=(86,64) if kind=='thrower_stone' else (150,74)
        m=Image.new('RGBA',(248,88));p=m.load()
        for u in range(248):
            for v in range(88):
                r=((u-123.5)/124)**2+((v-43.5)/44)**2
                if r<=1:p[u,v]=(255,71,11,230) if r>.95 else (255,21,4,221) if r>.87 else (255,8,7,86)
        fx.alpha_composite(m.resize((w,h),Image.Resampling.NEAREST),(x-w//2,y-h//2))
    im.alpha_composite(fx)

def scenarios():
    guard='E1/frames/warning_04.png';stone='E2/frames/idle_00.png';gater='E3/frames/p1_gate_charge/warning_04.png'
    slam='E3/frames/p1_gate_slam/warning_04.png';wall='E3/frames/p2_wall_stun/stagger_00.png'
    for i,heroX,heroY,enemies,marks,name in [
        (1,280,500,[(guard,554,500)],[('watcher_charge',554,500,True)],'01_drill'),
        (2,410,525,[(stone,850,448),(stone,760,560)],[('thrower_stone',345,473,False),('thrower_stone',440,541,False)],'02_sling'),
        (3,430,502,[(gater,734,502)],[('gate_charge',734,502,True)],'03_sentry'),
        (3,556,543,[(slam,636,521)],[('gate_slam',636,521,False)],'04_slam'),
        (3,112,488,[('E3/frames/p2_idle/loop_00.png',370,537)],[('gate_wall_charge',370,537,True)],'05_charge')]:
        im=bg(i);sh(im,heroX,heroY)
        for _,a,b in enemies: sh(im,a,b,1 if i<3 else 1.4)
        for mark in marks: signal(im,*mark)
        if name=='05_charge':signal(im,'wall_target',68,537,True)
        for args in sorted([('hero',heroX,heroY),*enemies],key=lambda x:x[2]):body(im,*args)
        save(im,name)
        if i==3 and name=='03_sentry':
            # Actual M3 HUD occupancy from the existing local original (NOT a new player capture).
            old=png(ROOT/'.agents/tmp/m3-captures/combat-warning.png')
            assert old.size==(1280,720)
            screen=im.resize((1279,720),Image.Resampling.NEAREST)
            target=Image.new('RGBA',old.size,'#191727');target.paste(screen)
            for x,y,w,h in [(24,20,410,102),(448,20,430,78),(892,28,104,42),(1004,28,250,42),(64,656,1152,46)]:
                target.paste(old.crop((x,y,x+w,y+h)),(x,y))
            save(target,'06_m3_hud_1280x720')
    im=bg(3);d=ImageDraw.Draw(im)
    for x,y,flip in [(106,442,False),(1088,564,True)]:
        sh(im,x,y,1.4);body(im,wall,x,y,flip)
        for a in (x,1126 if flip else 68):
            d.line((a,y+8,a,y+31),fill='#263145',width=3);d.line((a,y+8,a,y+31),fill='#9ff9ef')
            d.text((a,y+38),str(a),anchor='mm',fill='white',stroke_width=2,stroke_fill='#263145')
    save(im,'07_wall_x106_1088')
    im=bg(1);d=ImageDraw.Draw(im)
    for y in (424,503,582):
        for x in range(68,1127,12):d.line((x,y,x+6,y),fill='#595068')
        d.text((598,y+11),'Y '+str(y),anchor='mm',fill='white',stroke_width=2,stroke_fill='#263145')
    for x,y in [(68,424),(280,503),(490,582),(702,424),(914,503),(1126,582)]:
        sh(im,x,y);body(im,'hero',x,y,x>597)
    save(im,'08_depth')
    im=bg(1)
    for ix,(kind,x,y,flip) in enumerate([('watcher_charge',410,469,True),('thrower_stone',531,469,False),('gate_slam',685,469,False),('gate_charge',1084,469,True)]):
        current(im,kind,x,y);signal(im,kind,x,y+96,flip)
    save(im,'09_current_vs_F3')

def validate():
    m=json.loads((OUT/'manifest.json').read_text(encoding='utf-8'));images={}
    for path in (OUT/'layers').glob('*.png'):
        im=Image.open(path);assert im.mode=='RGBA' and im.size==SIZE
        assert set(v for _,v in im.getchannel('A').getcolors())==({255} if path.stem=='00_sunset' else {0,255})
        images[path.stem]=im
    with zipfile.ZipFile(OUT/'source/mountain.ora') as z:
        assert z.read('mimetype')==b'image/openraster'
        layers=ET.fromstring(z.read('stack.xml')).findall('stack/layer');assert len(layers)==len(images)
        for row in layers:
            up=Image.open(io.BytesIO(z.read(row.get('src')))).resize(SIZE,Image.Resampling.NEAREST)
            assert up.tobytes()==images[row.get('name')].tobytes()
        up=Image.open(io.BytesIO(z.read('mergedimage.png'))).resize(SIZE,Image.Resampling.NEAREST)
        assert up.tobytes()==bg(1).tobytes()
    check={'depth_zone':[68,424,1126,582],'layers':len(images),'shadow_envelope_half_open':[36,417,1158,589]}
    for name,vals in m['variants'].items():
        flat=Image.new('RGBA',SIZE)
        for key in vals['layers']:flat.alpha_composite(images[key])
        assert flat.tobytes()==Image.open(OUT/'preview'/(name+'.png')).tobytes()
        assert flat.getchannel('A').getextrema()==(255,255)
        diff=ImageChops.difference(flat,images['04_sandstone']).crop(check['shadow_envelope_half_open']).getbbox(alpha_only=False)
        assert diff is None,(name,diff)
        luma=flat.crop((68,424,1127,583)).convert('L');st=ImageStat.Stat(luma)
        check[name]={'colors':len(flat.getcolors(1000)),'nonpaving_in_shadow_envelope':0,'luma_mean':round(st.mean[0],2),'luma_stddev':round(st.stddev[0],2),'luma_range':st.extrema[0]}
    wall=png(P/'E3/frames/p2_wall_stun/stagger_00.png').getbbox()
    check['E3_stagger00_both_sides_free_px']=106+wall[0]-128
    check['scale_1280']=min(1280/SIZE[0],720/SIZE[1]);check['scale_at_1194x672']=1
    print(json.dumps(check,indent=2));check['review_sha256_inputs']=SEEN
    (R/'measurements.json').write_text(json.dumps(check,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':scenarios();validate()
