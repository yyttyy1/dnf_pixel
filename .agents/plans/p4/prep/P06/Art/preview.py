"""Battle-scale pose review and isolated J13 marker samples. No engine required."""
import csv, json, sys
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageOps
from build import out, pack, agents, project

art=project/'Assets/Resources/P4'
atlas=Image.open(out/'court.png').convert('RGBA')
data=json.loads((out/'court.json').read_text(encoding='utf8'))
clips={c['id'][6:]:c for c in data['clips']}
poses=json.loads((art/'hero/poses.json').read_text(encoding='utf-8-sig'))['frames']
bold=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',17)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
muted='#c0bedc'; gold='#ffda88'; light='#f5f5fe'; mint='#99eedc'

@lru_cache(None)
def png(path):return Image.open(art/(path+'.png')).convert('RGBA')

def place(canvas,pic,x,y,px,py,flip=False):
    if flip: pic,px=ImageOps.mirror(pic),pic.width-px
    canvas.alpha_composite(pic,(round(x)-px,round(y)-py))

def fx(dst,name,frame,x,y,facing):
    c=clips[name]; assert 0<=frame<c['count']
    i=c['start']+frame;w,h,cols=data['frameWidth'],data['frameHeight'],data['columns']
    a,b=i%cols*w,i//cols*h
    tile=atlas.crop((a,b,a+w,b+h))
    place(dst,tile,x,y,c['pivotX'],c['pivotY'],c['anchor']=='source' and facing<0)

def mob(dst,name,row,col,x,y,d):
    a=png('beast4/court_'+name)
    w,h=a.width//8,a.height//6
    tile=a.crop((col*w,row*h,(col+1)*w,(row+1)*h))
    place(dst,tile,x,y,w//2,h-12,d>0)

def hero(dst,clip,ms,x,y,d):
    f=max((p for p in poses if p['clip']==clip and p['ms']<=float(ms)+.001),key=lambda p:p['ms'])
    a,b=f['x'],2048-f['y']-f['h']
    place(dst,png('hero/base').crop((a,b,a+f['w'],b+f['h'])),x,y,f['px'],f['h']-f['py'],d<0)

def header(dst,title,subtitle):
    pen=ImageDraw.Draw(dst)
    pen.text((15,8),title,font=bold,fill=gold)
    pen.text((15,35),subtitle,font=font,fill=muted)

def poses_review():
    spec=[('glint','月镜影  /  映月','mirror',830),('script','复写吏  /  双列复写','scribe',1200),
          ('arc','守晷人  /  分昼弧','keeper',1050),('drain','守晷人  /  漏刻汲能','keeper_p2_drain',1350),
          ('seal','守晷人  /  封时镜','keeper_p2_seal',1050)]
    bg=Image.new('RGB',(1530,1372),'#171528')
    header(bg,'月痕深庭    /    动作试摆                                  P06     ·     1 : 1',
           '项目战斗底图、实际角色帧与特效。左右朝向分别展示；圆形攻击锁脚底。此页只看动作，场地标志与结算见另一页。')
    for i,(name,caption,body,ms) in enumerate(spec):
        d=1 if i%2==0 else -1
        for j,t in enumerate([int(.37*ms),ms-25,ms,ms+50,ms+200]):
            reverse=j>=3;face=-d if reverse else d
            im=png('court/'+('field' if i<2 else 'boss')).crop((366,288,666,512))
            px=150-face*27 if name in ('arc','script','glint','drain') else 150
            clip=name+'_windup' if t<ms else name
            a=t if t<ms else t-ms
            anchor=clips[clip]['anchor']
            if anchor=='point':px=150-face*(74 if i==0 else 65)
            fx(im,clip,a*clips[clip]['fps']//1000,px if anchor=='source' else 150+face*60,206,face)
            if t<ms:r,c=2,int(8*t/ms)
            elif t<ms+75:r,c=3,int(8*a/75)
            else:r,c=4,int(8*(a-75)/[960,1150,720,960,1125][i])
            mob(im,body,r,c,px,206,face)
            x,y=5+j*305,67+i*260
            bg.paste(im,(x,y+28))
            line=caption if j==0 else ['','蓄势末帧','出招  + 0 ms','反向  + 50 ms','反向  + 200 ms'][j]
            ImageDraw.Draw(bg).text((x+10,y),line,font=bold if not j else font,fill=gold if not j else light)
    bg.save(pack/'poses.png')

def sample(run,case):
    with (run/('C4-'+case+'.tsv')).open(encoding='utf-8-sig') as f:
        info,*rows=csv.reader(f,delimiter='\t')
    route,label,tick,hint,hx,hy,facing,action,ms=info
    field=label in ['pass','shatter','cut']
    scene=png('court/'+('field' if field else 'boss')).copy()
    layers=[(round(float(hy))*3+2,hero,(action,ms,float(hx),float(hy),int(facing)))]
    has_heart=any(r[1]=='Core open' for r in rows)
    assert has_heart==(label=='Reversed')
    casts=[]
    for row in rows:
        if row[0]=='enemy':
            _,path,col,r,x,y,face=row
            body=path.split('court_')[1];x,y,face=float(x),float(y),int(face)
            layers.append((round(y)*3+1,mob,(body,int(r),int(col),x,y,face)))
            if body=='scribe' and label=='pass': casts.append(('script',0,x,y,face))
            if body=='scribe' and label=='cut': casts.append(('cut',0,x,y,face))
            if body=='mirror' and r=='2' and label=='cut': casts.append(('glint_windup',6,x,y,face))
            if body.endswith('seal') and label=='gate':casts.append(('seal',0,x,y,face))
            if body.startswith('keeper') and has_heart:casts.append(('core',0,x,y,face))
        else:
            _,mark,file,w,h,x,y,px,py,flip,z,a,b=row
            if mark=='court-verdict':
                a,b=int(a),576-int(b)-144
                pic=png('beast4/court-verdict').crop((a,b,a+192,b+144))
                if label!='shatter':casts.append(('echo',a//192,float(x),float(y),1))
            else:
                pic=Image.frombytes('RGBA',(int(w),int(h)),(run/file).read_bytes()).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            layers.append((int(z),place,(pic,float(x),float(y),round(pic.width*float(px)),round(pic.height*(1-float(py))),flip=='True')))
    for cast in casts:fx(scene,*cast)
    for _,draw,args in sorted(layers,key=lambda r:r[0]):draw(scene,*args)
    start=337 if field else 218
    scene=scene.crop((start,239,start+584,610))
    panel=Image.new('RGB',(584,440),'#29243b');panel.paste(scene,(0,69))
    pen=ImageDraw.Draw(panel)
    note={'pass':'复写落笔','cut':'破势截笔','gate':'二相封时','ready':'踩盘待判','Reversed':'逆转开核','Escaped':'撤离仍锁',
          'StepOff':'离盘仍锁','Guarded':'正挡仍锁','Struck':'旧圈受击'}[label]
    pen.text((13,7),f'{route}    {note}     /    {tick}',font=bold,fill=gold)
    pen.text((248,9),' + '.join(c[0] for c in casts) or '等待判定',font=font,fill=mint if has_heart else muted)
    pen.text((13,37),hint,font=font,fill=light)
    return panel

def review(run):
    cases=['A-pass','B-cut','B-gate','B-ready','A-Struck','B-Guarded','A-Escaped','B-StepOff','A-Reversed']
    bg=Image.new('RGB',(1784,1412),'#171528')
    header(bg,'月痕深庭    /    战斗层对照                                  P06    ×    J13     ·     1 : 1',
           'J13 实际采样的角色、地面标记、判定与提示节选，叠加 P06 离线试摆。旧圈的金色刻齿对所有结果一致；只有开核时守晷人两侧有青色裂光。')
    for i,case in enumerate(cases):bg.paste(sample(run,case),(8+i%3*592,68+i//3*448))
    bg.save(pack/'settlement.png')

if __name__=='__main__':
    poses_review()
    run=(agents/'tmp/p4-j13'/(sys.argv[1] if len(sys.argv)>1 else 'run-ee3bb565')).resolve(strict=True)
    assert run.is_relative_to(agents/'tmp/p4-j13')
    review(run)
