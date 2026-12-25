"""Verify native cels and generate disposable overlays only inside S2/checks."""
from pathlib import Path
import csv,hashlib,json,re,struct,zlib,statistics
from PIL import Image,ImageDraw,ImageChops,ImageFont,ImageOps
out=Path(__file__).resolve().parent
root=out.parents[3];qa=out/'checks';f3=out.parent/'F3';e3=out.parent/'E3'
def read(p):return p.read_text(encoding='utf-8-sig')
def png(p):return Image.open(p).convert('RGBA')
def dump(p,d):p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def table(name):return list(csv.DictReader(read(root/'Config'/(name+'.csv')).splitlines()))
def eq(a,b):assert a.size==b.size and a.tobytes()==b.tobytes()
W,H=1194,672
available,used,base=[png(out/'preview'/f'{n}.png') for n in ('available','used','base')]
raw=(out/'battle_tower.aseprite').read_bytes()
assert struct.unpack_from('<I6H',raw)==(len(raw),0xa5e0,1,W,H,32,1)
assert struct.unpack_from('<IHH',raw,128)==(len(raw)-128,0xf1fa,32)
i=144;meta=[];sprites={};static=Image.new('RGBA',(W,H))
while i<len(raw):
    n,t=struct.unpack_from('<IH',raw,i);c=raw[i+6:i+n];i+=n
    if t==0x2004:
        name=c[18:].decode('utf8');visible=bool(c[0]&1);assert visible==(name!='15-bell-used');meta.append(name)
    else:
        assert t==0x2005 and struct.unpack_from('<HH',c,16)==(W,H)
        name=meta[struct.unpack_from('<H',c)[0]];sprite=Image.frombytes('RGBA',(W,H),zlib.decompress(c[20:]));sprites[name]=sprite
        eq(sprite,png(out/'layers'/f'{name}.png'));assert set(sprite.getchannel(3).tobytes())=={0,255}
        if '-bell-' not in name:static.alpha_composite(sprite)
assert len(sprites)==16 and i==len(raw)
eq(static,base);eq(Image.alpha_composite(static,sprites['14-bell-available']),available);eq(Image.alpha_composite(static,sprites['15-bell-used']),used)
bellbox=ImageChops.difference(available,used).convert('RGB').getbbox()
assert bellbox[1]>92 and bellbox[3]<316
for img in [available,used,base]:assert img.getchannel(3).getextrema()==(255,255)
for k in ['11-abutments','12-fissures','13-foreground']:
    assert not sprites[k].crop((68,424,1126,583)).getbbox()
for l,r in [(0,68),(1126,1194)]:assert sprites['12-fissures'].crop((l,424,r,583)).getbbox()
old=root/'Assets/Art/World/DuskTown/battle_tower.png';ref=root/'.agents/tmp/m3-captures/combat-warning.png'
assert png(old).size==(W,H)
if ref.exists():assert png(ref).size==(1280,720)
combat=root/'Assets/Scripts/Combat';sim=read(combat/'BattleSimulation.cs');ai=read(combat/'EnemyBrain.cs')
assert 'Left = 68, Right = Width - 68, Back = 424, Front = 582' in sim and 'Width = 1194, Height = 672' in sim
assert 'BattleSimulation.Right - enemy.Radius' in ai and 'BattleSimulation.Left + enemy.Radius' in ai
assert 'attack.rangeDepth * .5f + 12' in sim and 'attack.rangeDepth * .5f + 10' in sim
assert 'attack.rangeX * .5f + 12' in sim
assert [r['Backdrop'] for r in table('WorldArea') if r['Id']=='old_tower']==['battle_tower']
assert [r['Mode'] for r in table('WorldRoute') if r['Id']=='bell_gate']==['boss_bell']
assert [r['Id'] for r in table('DungeonRoom') if r['Layer']=='3']==['trial_3']
assert [r['Radius'] for r in table('Enemy') if r['Id']=='gatekeeper']==['38']
attacks={r['Id']:r for r in table('EnemyAttack') if r['EnemyId']=='gatekeeper'}
expect={}
for k,r in attacks.items():
    a=int(r['Speed'])*int(r['ActiveMs'])//1000
    b=int(r['RangeDepth'])//2+12
    bounds=[-38,-b,a+38,b] if a else [-87,-47,87,47]
    expect[k]=dict(travel=a,warning=int(r['WarningMs']),bounds=bounds)

fonts={}
def font(sz):
    if sz not in fonts:fonts[sz]=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',sz)
    return fonts[sz]
navy='#202039';gold='#ffdc89';mint='#79f6e6';chalk='#fff1d9'
def tag(im,x,y,s,col=chalk,sz=16):
    d=ImageDraw.Draw(im);f=font(sz);width=round(d.textlength(s,font=f))
    d.rounded_rectangle((x-7,y-3,x+width+7,y+sz+7),4,navy);d.text((x,y),s,col,font=f)

guide=available.copy();g=ImageDraw.Draw(guide)
g.rectangle((68,424,1126,582),outline=mint,width=2)
g.rectangle((106,442,1088,564),outline=gold,width=1)
for x,wall,left in [(106,68,0),(1088,1126,1)]:
    g.line((wall,442,wall,564),mint,4);g.line((wall,500,x,500),gold,3)
    g.ellipse((x-5,495,x+5,505),gold,navy,1);g.line((x,500,x,393),gold,2)
    tag(guide,x-72-left*76,370,f'墙 {wall}  ·  中心 {x}',gold)
    g.ellipse((wall-4,496,wall+4,504),mint,navy,1)
for x,s in [(280,'剑士'),(830,'守门人')]:
    g.line((x-7,500,x+7,500),chalk,2);g.line((x,493,x,507),chalk,2);tag(guide,x-72,519,f'{s}  ({x},500)')
tag(guide,25,23,'S2    钟楼旧门    /    1194 × 672    /    左上为原点    /    32 PPU',chalk,20)
tag(guide,357,399,'剑士脚底   X 68–1126    Y 424–582',mint);tag(guide,406,461,'守门人移动中心   X 106–1088    Y 442–564',gold)
tag(guide,228,617,'撞墙冲锋   以身体半径 38 px 接触任意一侧即撞晕，裂缝为线索；不必对准某个 Y。')
guide.save(qa/'01-bounds.png')

fx=json.loads(read(f3/'manifest.json'));boss=json.loads(read(e3/'timeline.json'))
for key,spec in expect.items():
    assert all(v==fx['attacks'][key][k] for k,v in spec.items())
heroPath=root/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'
h7=root/'.agents/art/swordsman/2026-12-25/H7';scale=json.loads(read(h7/'scale.json'));hero=png(heroPath)
assert list(hero.getbbox())==scale['idle_bbox_exclusive'] and scale['ppu']==32
files={f3/'manifest.json',e3/'timeline.json',e3/'shadow.png',heroPath,h7/'scale.json',h7/'palette.csv',old,
    out/'battle_tower.aseprite',out/'draw.py',out/'check.py',root/'.agents/art/maps/dusk-town-rework-v1/concepts-v2/concept-a.png'}
def overlay(img,key,k,x,y,flip=False,clip=False):
    a=fx['clips'][key];rect=a['frames'][k]['frame'];u,v,w,h=[rect[t] for t in ('x','y','w','h')]
    fn=f3/a['image'];files.add(fn);p=png(fn).crop((u,v,u+w,v+h));dx,dy=a['origin']
    if flip:p=ImageOps.mirror(p);dx=w-dx
    tmp=Image.new('RGBA',img.size);tmp.alpha_composite(p,(x-dx,y-dy))
    if clip:img.alpha_composite(tmp.crop((68,0,1126,H)),(68,0))
    else:img.alpha_composite(tmp)
def figures(img,bx,by,hx,hy,animation,clock):
    ev=next(r for r in reversed(boss['clips'][animation]) if r['clip_ms']<=clock)
    path=e3/ev['file'];files.add(path);p=png(path);sx,sy=ev['origin'];bshadow=png(e3/'shadow.png')
    assert p.size==(256,224) and (sx,sy)==(128,212)
    facingRight=hx>bx
    if facingRight:p=ImageOps.mirror(p)
    img.alpha_composite(bshadow,(bx-sx,by-sy))
    st=Image.new('RGBA',img.size);ImageDraw.Draw(st).ellipse((hx-32,hy-7,hx+31,hy+6),(38,15,23,103));img.alpha_composite(st)
    for _,pic,pos in sorted([(by,p,(bx-sx,by-sy)),(hy,ImageOps.mirror(hero) if facingRight else hero,(hx-64,hy-scale['idle_boot_bottom_exclusive']['R']))],key=lambda e:e[0]):img.alpha_composite(pic,pos)

frames=[];rows=[];cases=[('gate_charge',688,482,450,502),('gate_slam',621,500,508,538),('gate_wall_charge',324,500,116,448),('gate_wall_charge',870,510,1078,562)]
for index,(key,bx,by,hx,hy) in enumerate(cases,1):
    availableNow=index in (1,3);im=(available if availableNow else used).copy()
    flip=hx<bx;phase='p2_' if index>=3 else 'p1_';t=fx['clips'][key]['frames'][8]['start']
    overlay(im,key,8,bx,by,flip,True)
    x0,y0,x1,y1=expect[key]['bounds'];left=max(68,bx+(-x1 if flip else x0));right=min(1126,bx+(-x0 if flip else x1));rect=(left,by+y0,right,by+y1)
    if index>=3:overlay(im,'wall_target',8,68 if flip else 1126,by,flip)
    figures(im,bx,by,hx,hy,phase+key,t)
    title=attacks[key]['Name'];txt=f'{title}   /   F3 + E3   {t} ms'
    tag(im,23,24,txt,gold,19);tag(im,24,623,'实际受击脚点  '+('椭圆 ' if index==2 else '扫过带 ')+f'X {left}–{right}    Y {by+y0}–{by+y1}    ·    '+('撞墙中心 '+str(106 if flip else 1088) if index>=3 else '半轴 87 × 47' if index==2 else '中心行程 280 px'))
    im.save(qa/f'02-{index}-{key}.png');frames.append(im)
    # Compare present CombatSliceView mark, E3/F3 candidate, and rules on matching crops.
    cropx=max(0,min(W-572,bx-(395 if flip and index!=2 else 286 if index==2 else 177)));y=by-105
    oldmark=available.copy();mark=Image.new('RGBA',oldmark.size);brush=ImageDraw.Draw(mark)
    if index==2:
        brush.ellipse((bx-75,by-37,bx+74,by+36),(255,7,7,32),(255,23,4,191),2)
    else:
        end=bx+expect[key]['travel']*(-1 if flip else 1)
        brush.rectangle((min(end,bx),by-3,max(end,bx)-1,by+2),(255,87,42,218))
    oldmark.alpha_composite(mark);keyline=im.copy();d=ImageDraw.Draw(keyline)
    (d.ellipse if index==2 else d.rectangle)(rect,outline=mint,width=1)
    rows.append([v.crop((cropx,y,cropx+572,y+178)) for v in (oldmark,keyline)])

compare=Image.new('RGBA',(1180,842),navy)
tag(compare,15,10,'CombatSliceView  ·  按当前显示公式近似绘制',chalk,18);tag(compare,594,10,'候选 E3 / F3  ·  细青线为真实脚点判定',mint,18)
for i,row in enumerate(rows):
    for j,v in enumerate(row):compare.alpha_composite(v,(10+588*j,48+187*i))
tag(compare,15,801,'自上而下：守门冲撞   /   短距砸击   /   撞墙冲锋向左   /   撞墙冲锋向右。冲锋预警在墙边按活动区域裁切。')
compare.save(qa/'03-warning-comparison.png')
wall=available.copy()
for x,hx in [(106,245),(1088,945)]:
    # Faces the wall at contact (the player's relative side no longer defines their locked facing).
    ev=boss['clips']['p2_wall_stun'][0];p=e3/ev['file'];files.add(p);body=png(p)
    if x>597:body=ImageOps.mirror(body)
    pos=(x-128,500-212);wall.alpha_composite(png(e3/'shadow.png'),pos);wall.alpha_composite(body,pos)
    d=ImageDraw.Draw(wall);d.line((x,500,x,552),gold,2);tag(wall,x-59,549,f'X = {x}',gold)
tag(wall,20,20,'撞墙姿势对照  ·  两个独立时刻  /  以中心 106、1088 判定，盾沿不是碰撞盒',chalk,18)
wall.save(qa/'04-contact.png')

def hud(scene,w,h,ready=True):
    # FitCamera and the IMGUI transform are independent. Nearest only.
    s=min(w/W,h/H);sh=min(w/1280,h/720);ox=(w-1280*sh)/2;oy=(h-720*sh)/2
    dw,dh=round(s*W),round(s*H);v=Image.new('RGBA',(w,h),navy)
    v.alpha_composite(scene.resize((dw,dh),Image.Resampling.NEAREST),((w-dw)//2,(h-dh)//2))
    d=ImageDraw.Draw(v)
    for x,y,ww,hh in [(24,20,410,102),(448,20,430,78),(892,28,104,42),(1004,28,250,42),(64,656,1152,46)]:
        d.rectangle((round(ox+x*sh),round(oy+y*sh),round(ox+(x+ww)*sh)-1,round(oy+(y+hh)*sh)-1),'#282638' if x<890 else '#423c50')
    def txt(x,y,t,size=18,col=chalk):d.text((round(ox+x*sh),round(oy+y*sh)),t,col,font=font(round(size*sh)))
    txt(40,26,'Lv.3  双阶段守门人',23);txt(40,64,'HP 110/110    MP 105/105');txt(40,89,'攻击 ×1.20     冷却 ×1.00')
    txt(462,29,'钟楼旧门 · 守门人' if ready else '钟声穿过旧门：守门人的招式被打断并露出破绽',17)
    if ready:txt(462,66,'旧门铜铃：按 [Z] 敲响一次',16,gold)
    txt(907,37,'按键设置');txt(1059,37,'保存并返回暮铃镇')
    txt(80,665,'方向 [←↑↓→]  [X]普攻  [C]跳跃  [A]追斩  [S]破势  [D]回风守  [R]重练  [Esc]暂停',16)
    txt(961,666,'S2   /   离线 HUD 对位样片',15,mint)
    return v
before=available.copy();overlay(before,'gate_charge',8,688,482,True,True);figures(before,688,482,450,502,'p1_gate_charge',fx['clips']['gate_charge']['frames'][8]['start'])
after=used.copy();overlay(after,'bell_source',6,597,202);overlay(after,'bell_break',6,688,482);figures(after,688,482,450,502,'p1_bell',200)
for v in [True,False]:hud(before if v else after,1280,720,v).save(qa/('05-prompt.png' if v else '06-interrupt.png'))
hud(before,960,540).save(qa/'07-point-960.png')
pair=Image.new('RGBA',(760,352),navy)
for i,v in enumerate((available,used)):
    q=v.crop((510,140,684,314))
    for j in range(2):pair.alpha_composite(q if not j else ImageOps.grayscale(q).convert('RGBA'),(8+190*i,2+j*176))
    pair.alpha_composite(q.resize((348,348),Image.Resampling.NEAREST).crop((0,0,174,348)) if not i else q.resize((348,348),Image.Resampling.NEAREST).crop((174,0,348,348)),(391+i*174,2))
pair.save(qa/'08-state-comparison.png')

for f in ['WorldArea','WorldRoute','DungeonRoom','Enemy','EnemyAttack','WorldInteractable']:files.add(root/f'Config/{f}.csv')
for f in ['Adventure/CombatSliceView','Adventure/M3TownGame','Adventure/M3TownHud','Progression/AdventureSession','World/WorldService','Combat/BattleSimulation','Combat/EnemyBrain','Training/TrainingSprites','Training/TrainingRoom','Input/InputActionCatalog']:
    files.add(root/f'Assets/Scripts/{f}.cs')
for name in ['layers','preview','checks']:files.update((out/name).glob('*.png'))
floor=ImageOps.grayscale(available.crop((68,424,1126,583)))
pavement=ImageOps.grayscale(available.crop((140,424,1054,583)))
spec={'pack':'S2 v01 · 2026-12-25','status':'candidate · no Unity integration or user sign-off',
      'source':'battle_tower.aseprite','route':'bell_gate','area':'old_tower','backdrop':'battle_tower','room':'trial_3',
      'size':[W,H],'ppu':32,'pivot':[0.5,0.5],'filter':'Point','coordinates':'px top left +Y down / image bbox right and bottom exclusive',
      'base':[n for n in sprites if '-bell-' not in n], 'exclusive_by_BellAvailable':{'true':'14-bell-available','false':'15-bell-used'},
      'bell_anchor':[597,202],'bell_diff_bbox':bellbox,'player_bounds':[68,424,1126,582],'boss_bounds':[106,442,1088,564],
      'attacks_from_rules':expect,'colors':{name:len(img.getcolors(256)) for name,img in [('available',available),('used',used)]},
      'floor_luma_minmax':floor.getextrema(),'floor_luma_stddev':round(statistics.pstdev(floor.tobytes()),2),
      'central_luma_minmax':pavement.getextrema(),'central_luma_stddev':round(statistics.pstdev(pavement.tobytes()),2),
      'verified':['16 native cels = 16 binary RGBA layers','state and static composites match byte for byte','opaque flat PNGs','no foreground, cracks or cheeks in [68,1126) x [424,583)','F3 metadata matches combat formulas'],
      'sha256':{p.relative_to(root).as_posix():digest(p) for p in sorted(files)}}
dump(out/'manifest.json',spec)
print({key:v for key,v in spec.items() if key not in ['sha256','base']})
