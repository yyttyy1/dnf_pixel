"""实拍合册；两路源像素由下至上，裁切前不插值或调色。"""
import argparse, csv, hashlib, json, shutil, subprocess, tempfile
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from pathlib import Path
from fractions import Fraction
import av
from imageio_ffmpeg import get_ffmpeg_exe
from PIL import Image, ImageDraw, ImageFont, ImageStat, ImageChops

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[4]
TMP = ROOT / '.agents/tmp'
OLD = ROOT / 'Builds/暮铃镇-战斗三案实录-20261228-150135/画面评估'
FILM = TMP / 'p4-battlefilm/take-2zhxyk8_'
MOTION = TMP / 'p4-battlestudio/take-ka1ocnur'
MAPPING = {'warning': ('首战预警', 'C1-01-warn'), 'damage': ('伤害数字', 'combo-C'),
           'hud': ('首战-A', 'slots-7-A'), 'gate': ('出门', 'gate'),
           'book': ('冒险册', 'book'), 'clear': ('首胜结算', 'clear')}
GOLD, ICE, INK, WHITE, MUTED = '#f8c67c', '#8dedda', '#141723', '#f6f0e5', '#b9b9ca'
SIZE, BYTES = (1280,720), 1280*720*3
SHOT = '破势命中对照.png'
CLIP = '守晷人开场对照.mp4'
PAGE = '实机对照.html'

def check(ok, why):
    if not ok: raise ValueError(why)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def label(canvas, xy, text, size=22, color=WHITE, bold=True, anchor='lm'):
    font = ImageFont.truetype('C:/Windows/Fonts/msyh' + ('bd' if bold else '') + '.ttc', size)
    ImageDraw.Draw(canvas).text(xy, text, font=font, fill=color, anchor=anchor)

def frame(file, i):
    file.seek(i * BYTES)
    return Image.frombytes('RGB',SIZE,file.read(BYTES),'raw','RGB',0,-1)

def logs(src):
    with (src/'frames.tsv').open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f,delimiter='\t'))
    check(len(rows)*BYTES == (src/'frames.rgb').stat().st_size, f'{src}: 帧数错误')
    check(all(int(r.get('i',r.get('index')))==i for i,r in enumerate(rows)), '帧号不连续')
    return rows

def same(a,b,keys,tol=.01):
    for k in keys:
        if a[k] != b[k]:
            try: equal = abs(float(a[k])-float(b[k])) < tol
            except ValueError: equal = False
            check(equal, f"{a.get('i',a.get('index'))} 的 {k} 不匹配: {a[k]} vs {b[k]}")

def opening(src):
    rows = logs(src)
    t = next(i for i,r in enumerate(rows) if i and r['action']=='Break' and r['segment']=='strike'
             and r['combo']=='3' and rows[i-1]['combo']=='2' and float(r['enemy'])<float(rows[i-1]['enemy']))
    check(t>=122 and t+87<len(rows), '开场长度不足')
    return t, rows[t-122:t+88]

def duo(w,h):
    board = Image.new('RGB',(w*2,h+56),INK)
    for x, text, color in [(0,'改前',GOLD),(w,'改后',ICE)]:
        label(board,(x+22,27),text,24,color)
        label(board,(x+98,27),'守晷人   /   第四章',18,MUTED,False)
    return board

def movie(out, new, proof):
    old_i,old = opening(FILM)
    new_i,fresh = opening(new)
    check(old_i==142,'原始素材不符')
    for a,b in zip(old,fresh):
        same(a,b,('ms','theme','paused','action','segment','x','y','facing','hp','enemy','combo'))
    proof['sync']={'source':[old_i,new_i], 'first':[old_i-122,new_i-122], 'hit_ms':float(old[122]['ms']),
                   'paired':len(old),'hit':[old[122],fresh[122]], 'video_crop':[120,116,1080,660]}
    # 960×544 各侧同位置裁取；取 210 帧，命中在片内第 122 帧。
    plate=duo(960,544)
    cmd=[get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','error','-n','-f','rawvideo','-pix_fmt','rgb24',
         '-s','1920x600','-framerate','60','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-threads','4',
         '-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(out/CLIP)]
    checkpoints={}
    with (FILM/'frames.rgb').open('rb') as f, (new/'frames.rgb').open('rb') as g, subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in range(210):
            canvas=plate.copy()
            both=(frame(f,old_i-122+i),frame(g,new_i-122+i))
            for j,pic in enumerate(both):
                canvas.paste(pic.crop(proof['sync']['video_crop']),(j*960,56))
            if i==122:
                check(both[0].tobytes()==Image.open(OLD/'破势命中.png').convert('RGB').tobytes(), '原帧不匹配')
                shot=duo(580,372)
                for j,pic in enumerate(both):
                    pic.save(out/('before' if not j else 'after')/'hit.png')
                    shot.paste(pic.crop((320,236,900,608)),(j*580,56))
                    label(shot,(j*580+556,27),f'破势命中  #{(old_i,new_i)[j]}',18,WHITE,False,'rm')
                shot.save(out/SHOT)
                canvas.save(out/'poster.png')
            if i in (0,60,121,122,123,178,209): checkpoints[i]=canvas
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        check(proc.wait()==0,'视频编码失败')
    errors={}
    with av.open(str(out/CLIP)) as container:
        check(len(container.streams)==1 and container.streams.video[0].average_rate==60, '音轨或帧率错误')
        n=0
        for i,v in enumerate(container.decode(video=0)):
            check(v.pts*v.time_base==Fraction(i,60),'时间戳错误')
            if i in checkpoints:
                delta=ImageChops.difference(v.to_image(),checkpoints[i])
                errors[i]=round(sum(ImageStat.Stat(delta).mean)/3,3)
            n+=1
        check(n==210 and max(errors.values())<6, (n,errors))
    proof['video']={'fps':60,'count':n,'rgb_mae':errors,'audio':False}

def motion(out,new,proof):
    proof['motion']={}
    for mode,name in [('original-fx','保留刀光'),('no-flash','关闭刀光')]:
        sources=[MOTION/mode,new/mode]
        rows=[logs(src) for src in sources]
        check(all(len(r)==390 for r in rows),mode)
        board=Image.new('RGB',(1000,870),INK)
        label(board,(24,29),'折霞   /   二渡接三渡',23,WHITE)
        label(board,(974,29),name+'    ·    连续 3 帧',18,MUTED,False,'rm')
        focus=[]
        for side,center in enumerate([44,348]):
            top=65+398*side
            label(board,(24,top+19),('向右','向左')[side],20)
            for c,n in enumerate(range(center-1,center+2)):
                same(rows[0][n],rows[1][n],('x','y','ms','scale','step','tick','action','segment','face','hp','mp'))
                label(board,(247+c*296,top+19),f'#{n}',19,ICE if c==1 else MUTED,True,'mm')
            check(rows[0][center]['clip']=='combatIdle' and rows[1][center]['clip']=='cut',f'仍有待机或采集错位 #{center}')
            for j,src in enumerate(sources):
                r=rows[j][center]
                x,y=round(float(r['x'])),round(float(r['y']))
                rect=[x-144,y-150,x+144,y+22]
                focus.append({'after':bool(j),'frame':center,'roi':rect,'clip':r['clip'],'slot':r['slot'],'tick':r['tick']})
                label(board,(24,top+126+j*178),('改前','改后')[j],21,(GOLD,ICE)[j])
                with (src/'frames.rgb').open('rb') as f:
                    for c,n in enumerate(range(center-1,center+2)):
                        board.paste(frame(f,n).crop(rect),(103+296*c,top+40+j*178))
        board.save(out/(mode+'.png'))
        proof['motion'][mode]=focus

def damage(out,new,proof):
    """Only crops from rendered RGB frames. Keep every digit in the original scene."""
    rows=logs(new)
    center=proof['sync']['source'][1]
    info=proof['damage']={'heavy':[], 'basic':[], 'timing':[]}
    board=Image.new('RGB',(1160,808),INK)
    for j,(src,idx,rect) in enumerate([(FILM,145,(504,210,776,386)),(new,center+3,(484,318,756,494))]):
        with (src/'frames.rgb').open('rb') as f: pic=frame(f,idx)
        x=580*j
        label(board,(x+18,27),('改前','改后')[j],22,(GOLD,ICE)[j])
        label(board,(x+562,27),f'破势  /  #{idx}   ·   原大',17,MUTED,False,'rm')
        board.paste(pic.crop((338,226,882,594)),(x+18,52))
        label(board,(x+18,438),'数字局部    ×2',16,MUTED,False)
        board.paste(pic.crop(rect).resize((544,352),Image.Resampling.NEAREST),(x+18,456))
        info['heavy'].append({'frame':idx,'rect':rect})
    board.save(out/'破势数字对照.png')
    with (new/'frames.rgb').open('rb') as f:
        board=Image.new('RGB',(1152,612),INK)
        for j,(hit,name) in enumerate([(782,'A   熔金双仪'),(1002,'B   苔灯旅团'),(1338,'C   霓虹断层')]):
            n=hit+8
            check(int(rows[n]['theme'])==j and rows[hit]['action']=='BasicAttack' and
                  round(float(rows[hit-1]['enemy'])-float(rows[hit]['enemy']))==62,'普攻对照事件不符')
            pic=frame(f,n)
            label(board,(384*j+8,27),name,21,WHITE)
            label(board,(384*j+376,27),f'#{n}',17,MUTED,False,'rm')
            x,y=594,343
            rect=(x-46,y-28,x+46,y+28)
            board.paste(pic.crop((410,248,778,566)),(384*j+8,52))
            board.paste(pic.crop(rect).resize((368,224),Image.Resampling.NEAREST),(384*j+8,380))
            info['basic'].append({'frame':n,'theme':j,'hit':hit,'rect':rect})
        board.save(out/'三套伤害数字.png')
        strip=Image.new('RGB',(1160,340),INK)
        for j,delta in enumerate([0,3,15,34]):
            n=center+delta
            pic=frame(f,n)
            label(strip,(290*j+145,26),f'#{n}    +{round(delta*1000/60)} ms',18,WHITE,False,'mm')
            strip.paste(pic.crop((471,292,757,580)),(290*j+2,50))
            info['timing'].append(n)
        strip.save(out/'数字起落.png')

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls=set()
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ('src','href','poster') and not v.startswith('#'): self.urls.add(v)

def build_page(out,proof):
    draft=TMP/'polish-digits/字稿预览.png'
    shutil.copyfile(draft,out/draft.name)
    proof['design_only']={'path':str(draft.relative_to(ROOT)),'sha256':digest(draft)}
    page=(BASE/'index.html').read_text(encoding='utf8')
    for slug,(title,_) in MAPPING.items():
        pics=''.join(f'<a href="{side}/{slug}.png" target="_blank"><span>{label}</span>'
                     f'<img src="{side}/{slug}.png" width="1280" height="720" alt="{title} · {label}"></a>'
                     for side,label in [('before','改前'),('after','改后')])
        page=page.replace('{{'+slug+'}}',pics)
    check('{{' not in page, '模板有未替换字段')
    (out/PAGE).write_text(page,encoding='utf8')
    parser=Links()
    parser.feed(page)
    assets={p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file() and p.name!=PAGE}
    check(assets==parser.urls,('链接不符',assets^parser.urls))
    for path in out.rglob('*.png'):
        with Image.open(path) as pic:
            if path.parent!=out: check(pic.size==SIZE,path)
            pic.load()
    proof['refs']=len(assets)
    proof['sha256']={key:digest(out/key) for key in sorted(assets|{PAGE})}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['film','studio','qa']: parser.add_argument(name,type=Path)
    parser.add_argument('--publish',action='store_true')
    args=parser.parse_args()
    src=[p.resolve(strict=True) for p in [args.film,args.studio,args.qa]]
    film,studio,qa=src
    for d,kind in zip(src,['film','studio','qa']):
        check(d.parent==TMP/('polish-'+kind),d)
    inputs=[load(d/'inputs.json') for d in src]
    check(len(set(i['raw'] for i in inputs))==1,'三个采集源不一致')
    check(inputs[0]['raw']!=load(FILM/'inputs.json')['raw'],'新版沿用旧包')
    proof={'inputs':[str(d.relative_to(ROOT)) for d in src], 'raw':inputs[0]['raw'],
           'script':digest(Path(__file__)),'page':digest(BASE/'index.html')}
    work=TMP/'polish-review'
    work.mkdir(parents=True,exist_ok=True)
    temp=Path(tempfile.mkdtemp(dir=work,prefix='review-'))
    out=temp/'site'
    (out/'before').mkdir(parents=True)
    (out/'after').mkdir()
    for slug,(old,new) in MAPPING.items():
        shutil.copyfile(OLD/(old+'.png'),out/'before'/(slug+'.png'))
        shutil.copyfile(qa/('fresh-'+new+'.png'),out/'after'/(slug+'.png'))
    motion(out,studio,proof)
    movie(out,film,proof)
    damage(out,film,proof)
    build_page(out,proof)
    if args.publish:
        now=datetime.now(timezone(timedelta(hours=8))).strftime('%Y%m%d-%H%M%S')
        dest=ROOT/'Builds'/('暮铃镇-画面精修对照-'+now)
        shutil.copytree(out,dest)
        for name,sha in proof['sha256'].items(): check(digest(dest/name)==sha,name)
    else: dest=out
    proof['output']=str(dest.relative_to(ROOT))
    (temp/'report.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf8')
    print(dest/PAGE,temp/'report.json',sep='\n')

if __name__=='__main__': main()
