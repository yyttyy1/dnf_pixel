"""Check the matching poses and export actual 1:1 frame crops, a full take and a slow comparison."""
from collections import Counter
from itertools import groupby
from pathlib import Path
import argparse, csv, json, re, subprocess, sys
import av
from imageio_ffmpeg import get_ffmpeg_exe
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageStat
sys.dont_write_bytecode=True
from capture import BUILD, OUT, EXPECTED, check, digest

W,H,N=EXPECTED
SIZE=W*H*3
PARTS=('original-fx','no-flash')
INK='#121D2B'
CREAM='#FCF1D5'
GOLD='#F8BB74'
SEA='#80DACF'
MUTED='#A3B3C5'


def validate(run):
    check(run.parent==OUT and run.resolve(strict=True)==run and re.fullmatch('take-[a-z0-9_-]+',run.name),run)
    info=json.loads((run/'inputs.json').read_bytes())
    case=BUILD/info['source']
    check(case.parent==BUILD and case.resolve(strict=True)==case,case)
    check(digest(case/'raw.sha256')==info['raw'] and digest(case/'inputs.sha256')==info['inputs'],'manifest changed')
    check(json.loads((run/'exit.json').read_bytes())==dict(exit=0,raw=info['raw'],source=case.name),'unverified exit')
    takes=[]
    for part in PARTS:
        check((run/part/'frames.rgb').stat().st_size==SIZE*N,'truncated capture')
        with (run/part/'frames.tsv').open(encoding='utf-8-sig') as file:
            rows=list(csv.DictReader(file,delimiter='\t'))
        check(len(rows)==N and all(int(r['i'])==i and int(r['frame'])==i+int(rows[0]['frame']) and r['frame']==r['poseFrame']
                                   and float(r['scale'])==.68 and r['clip'] for i,r in enumerate(rows)),'clock or scale')
        check(all(abs(float(b['ms'])-float(a['ms'])-1000/60)<.05 for a,b in zip(rows,rows[1:])),'tick duration')
        check(len({r['hp'] for r in rows})==1 and len({r['target'] for r in rows})==2,'unexpected hit')
        check([r['canChase'] for r in rows].count('True')>0 and all(r['bend']=='True' for r in rows if r['clip'] in ['X','A','S','cut']),'pose fallback')
        takes.append(rows)
    rows,clean=takes
    ignore={'frame','poseFrame','lights'}
    check(all(all(a[k]==b[k] for k in a if k not in ignore) for a,b in zip(rows,clean)),'unsynchronised takes')
    check(any(int(r['lights']) for r in rows) and max(int(r['lights']) for r in clean)==0,'light state')
    groups=[]
    for (clip,step),group in groupby(rows,lambda r:(r['clip'],r['step'])):
        if clip not in ['cut','X','A','S']: continue
        g=list(group)
        segments=[s for s,_ in groupby(r['segment'] for r in g)]
        check(segments==['dash' if clip=='A' else 'windup','strike','recovery'],(clip,step,segments))
        check(len(set(r['face'] for r in g))==1,(clip,step))
        groups.append(g)
    labels=[r[0]['clip']+r[0]['step']+':'+r[0]['face'] for r in groups]
    check(labels==['cut1:1','cut2:1','cut3:1','X0:-1','A0:1','S0:1','X0:1','cut1:-1','cut2:-1','cut3:-1'],labels)
    check(float(groups[3][-1]['target'])<float(groups[3][0]['target']),'no X hit')
    report=dict(raw=info['raw'],source=case.name,driver=info['driver'],renderer=digest(Path(__file__)),frames=N,scale=.68,
                clips=Counter(r['clip'] for r in rows),light_frames=sum(int(r['lights'])>0 for r in rows),
                poses=[dict(id=label,start=int(g[0]['i']),end=int(g[-1]['i']),slots=sorted(set(int(r['slot']) for r in g))) for label,g in zip(labels,groups)])
    return rows,groups,report


def frame(file,i):
    file.seek(i*SIZE)
    return Image.frombytes('RGB',(W,H),file.read(SIZE),'raw','RGB',0,-1)


def font(n,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',n)


def pick(g):
    start,strike,end=[list(it) for _,it in groupby(g,lambda r:r['segment'])]
    return [start[0],start[-1],strike[(len(strike)-1)//2],strike[-1],end[-1]]


def board(run,groups,report,part):
    plain=part==PARTS[1]
    title='关闭刀光' if plain else '原版刀光'
    names=['折霞 · 一渡','折霞 · 二渡','折霞 · 三渡','追斩','破势','普攻']
    sheet=Image.new('RGB',(1492,1330),INK)
    pen=ImageDraw.Draw(sheet)
    pen.text((26,19),'剑士   /   '+title,font=font(30,True),fill=CREAM)
    pen.text((1462,37),'实机原像素裁切    ·    各帧按脚点对齐    ·    时间从每段起手计算',font=font(17),anchor='rm',fill=MUTED)
    for j,label in enumerate(['起手','蓄势','发力','顺势','收招']):
        pen.text((282+263*j,85),label,font=font(19,True),anchor='mm',fill=SEA if j==2 else CREAM)
    with (run/part/'frames.rgb').open('rb') as f:
        picks=[]
        for no,idx in enumerate([0,1,2,4,5,6]):
            g=groups[idx]
            y=112+201*no
            pen.text((23,y+58),names[no],font=font(19,True),fill=GOLD)
            pen.text((23,y+90),('E','E','E','A','S','X')[no]+f'   /   {len(g)} 帧',font=font(15),fill=MUTED)
            for j,r in enumerate(pick(g)):
                i=int(r['i']); x=154+263*j
                a,b=round(float(r['x']))-109,round(float(r['y']))-144
                pic=frame(f,i).crop((a,b,a+258,b+162))
                sheet.paste(pic,(x,y))
                pen.text((x+129,y+178),f"{round((i-int(g[0]['i']))*1000/60)} ms",font=font(14),anchor='mm',fill=SEA if j==2 else MUTED)
                picks.append(dict(i=i,xywh=[a,b,258,162]))
    sheet.save(run/('剑士连帧-'+title+'.png'))
    report['crops']=picks


def movies(run,rows,report):
    font1,font2=font(21,True),font(17)
    phases={'windup':'起手','dash':'突进','strike':'发力','recovery':'收招'}
    names={'X':'X   普攻','A':'A   追斩','S':'S   破势','combatIdle':'待机','run':'跑动','walk':'起步'}
    def pair(r,a,b):
        img=Image.new('RGB',(W,H),INK)
        draw=ImageDraw.Draw(img)
        img.paste(a.crop((0,297,W,585)),(0,76))
        img.paste(b.crop((0,297,W,585)),(0,418))
        label=names.get(r['clip'],'E   折霞三渡  ·  第'+r['step']+'段')
        stage=phases.get(r['segment'],'')
        draw.text((24,39),'原版刀光',font=font1,fill=GOLD,anchor='lm')
        draw.text((24,390),'关闭刀光',font=font1,fill=SEA,anchor='lm')
        draw.text((640,39),label+('    /    '+stage if stage else ''),font=font1,fill=CREAM,anchor='mm')
        draw.text((1256,39),'1/3 速度    ·    原像素裁切',font=font2,fill=MUTED,anchor='rm')
        draw.text((1256,390),f"第 {int(r['i'])+1:03d} / {N} 帧",font=font2,fill=MUTED,anchor='rm')
        return img

    def encode(target,fps):
        cmd=[get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','error','-n','-f','rawvideo','-pixel_format','rgb24',
             '-video_size',f'{W}x{H}','-framerate',str(fps),'-i','pipe:0','-an',
             '-vf','scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
             '-c:v','libx264','-preset','veryfast','-crf','13','-g',str(2*fps),'-color_primaries','bt709',
             '-color_trc','bt709','-colorspace','bt709','-movflags','+faststart',target]
        shots={}
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as proc, \
             (run/PARTS[0]/'frames.rgb').open('rb') as f, (run/PARTS[1]/'frames.rgb').open('rb') as g:
            differs=0
            rounding=[]
            with proc.stdin:
                for i,r in enumerate(rows):
                    a=frame(f,i)
                    if fps==20:
                        b=frame(g,i)
                        diff=ImageChops.difference(a,b)
                        bounds=diff.getbbox()
                        if bounds and not int(r['lights']):
                            # Across both D3D11 renders allow at most one RGB unit in one
                            # channel, at one hero pixel. Record it separately from FX.
                            x,y,x2,y2=bounds
                            check(not rounding and x2==x+1 and y2==y+1 and sum(diff.getpixel((x,y)))==1
                                  and abs(float(r['x'])-x)<72 and 0<=float(r['y'])-y<108,
                                  ('background mismatch',i,bounds))
                            rounding.append(dict(frame=i,x=x,y=y,original=a.getpixel((x,y)),clean=b.getpixel((x,y))))
                        elif bounds:
                            differs+=1
                        a=pair(r,a,b)
                    proc.stdin.write(a.tobytes())
                    if i in (0,N-1) or i%25==16: shots[i]=a
            check(proc.wait()==0,'encoder failed')
        if fps==20:
            check(differs>0,'no visible light changes')
            report['visible_light_frames']=differs
            report['rounding']=rounding
        with av.open(str(target)) as mp4:
            video,=mp4.streams.video
            check((video.name,video.width,video.height,video.average_rate,video.start_time)==('h264',W,H,fps,0),target)
            check(video.duration*video.time_base*fps==N,'video length')
            n=0; error=0
            for decoded in mp4.decode(video):
                check(decoded.pts*decoded.time_base*fps==n,'frame cadence')
                if n in shots:
                    error=max(error,max(ImageStat.Stat(ImageChops.difference(decoded.to_image(),shots[n])).mean))
                n+=1
            check(n==N and error<7,('decoded frame mismatch',n,error))
            report[target.name]=dict(frames=n,seconds=n/fps,fps=fps,rgb_mae=round(error,3),checks=len(shots),sha256=digest(target))

    encode(run/'剑士原速-原版刀光.mp4',60)
    encode(run/'剑士慢放-刀光对照.mp4',20)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('take',type=Path)
    cli.add_argument('--movies',action='store_true')
    args=cli.parse_args()
    run=args.take.absolute()
    check(not (run/'evidence.sha256').exists(),'sealed evidence')
    rows,groups,report=validate(run)
    print(report,flush=True)
    for part in PARTS: board(run,groups,report,part)
    if args.movies:
        movies(run,rows,report)
        (run/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        paths=[*run.glob('*.*'),*(f for p in PARTS for f in (run/p).glob('*'))]
        with (run/'evidence.sha256').open('x',encoding='utf8') as f:
            for path in sorted(p for p in paths if p.is_file()):
                f.write(f'{digest(path)}  {path.relative_to(run).as_posix()}\n')
        print(run,digest(run/'evidence.sha256'),flush=True)
