"""Compare real HWND captures at recorded wall-clock times. No frame interpolation."""
from bisect import bisect_left
import csv, json, statistics, subprocess, sys, tempfile
from pathlib import Path
import av, imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageChops
from native import OUT, check, digest

def font(size,bold=False):
    return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',size)

def label(base,xy,t,size=22,ink='#F6F1DF',bold=False):
    ImageDraw.Draw(base).text(xy,t,font=font(size,bold),fill=ink,anchor='mm')

class Film:
    def __init__(self,name):
        self.run=(OUT/name).resolve(strict=True)
        check(self.run.parent==OUT,self.run)
        self.rec=json.loads((self.run/'record.json').read_bytes())
        self.times=[(a+b)*.5 for a,b in self.rec['times']]
        self.frames=[self.run/f'frames/{i:04}.png' for i in range(len(self.times))]
        check(all(p.is_file() for p in self.frames),name)
        self.needle=self.shot(0).crop((417,419,447,420)).tobytes()
        check(self.shot(0).crop((710,35,782,68)).tobytes()!=self.shot(11).crop((710,35,782,68)).tobytes(),'Run button unchanged')

    def nearest(self,t):
        i=min(bisect_left(self.times,t),len(self.times)-1)
        return i-1 if i and abs(self.times[i-1]-t)<abs(self.times[i]-t) else i

    def shot(self,t):
        return Image.open(self.frames[self.nearest(t)])

    def measure(self):
        # Above-ground hair highlight only. Restrict to the south gate, not UI/NPC pixels.
        rows=[]
        for i,(t,p) in enumerate(zip(self.times,self.frames)):
            f=Image.open(p); check(f.size==(1280,720),p)
            x=f.crop((0,419,1280,420)).tobytes().find(self.needle)
            offset=(417-x//3)/2 if x>=0 else None
            r,g,b=f.crop((564,292,716,393)).split()
            mask=ImageChops.darker(r,g).point(lambda v:255 if v>=207 else 0)
            box=ImageChops.darker(mask,b.point(lambda v:255 if v>224 else 0)).getbbox()
            check(box and box[2]-box[0]>8,(i,box))
            # Until vertical input, the camera and foot anchor remain exactly at y=448.
            rows.append([i,round(t,5),offset,box[2]-box[0],448-(292+box[1]) if t<4.6 else None])
        with (self.run/'measure.csv').open('w',newline='',encoding='utf8') as out:
            c=csv.writer(out); c.writerow(['frame','second','lamp_dx_world','hair_highlight_width','anchor_to_hair']); c.writerows(rows)
        self.rows=rows
        for name,a,b in [('idle',0,.75),('left',1.1,1.9),('right',2.46,3.17),('rest',3.55,4),('run',10.43,10.59),('wall',11.1,11.7),('back',12.6,12.96),('end',13.54,13.84)]:
            def stat(index):
                sub=[r[index] for r in rows if a<=r[1]<b and r[index]!=None]
                return (min(sub),statistics.median(sub),max(sub)) if sub else None
            print(name,'lamp_dx',stat(2),'hair width',stat(3),'anchor',stat(4))
        (self.run/'frames.sha256').write_text(''.join(f'{digest(p)}  frames/{p.name}\n' for p in self.frames),encoding='utf8')

def video(path,size,duration,frame):
    n=round(duration*30)
    args=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-n','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{size[0]}x{size[1]}','-framerate','30','-i','pipe:0','-an','-threads','3','-c:v','libx264','-preset','veryfast','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    with subprocess.Popen(args,stdin=subprocess.PIPE,creationflags=subprocess.CREATE_NO_WINDOW) as proc:
        for k in range(n):
            view=frame(k/30); check(view.size==size and view.mode=='RGB',view)
            proc.stdin.write(view.tobytes())
        proc.stdin.close(); check(proc.wait()==0,path)
    with av.open(str(path)) as media:
        check(len(media.streams.audio)==0 and len(media.streams.video)==1,path)
        stream=media.streams.video[0]
        check((stream.width,stream.height)==size and stream.average_rate==30 and sum(1 for _ in media.decode(video=0))==n,path)
    print(path,n,'frames decoded',flush=True)

def closeup(f,t):
    return f.shot(t).crop((524,288,756,480)).resize((696,576),Image.Resampling.NEAREST)

def comparison(before,after,t):
    base=Image.new('RGB',(1440,664),'#131924')
    label(base,(364,35),'原版',26,'#E6D8BD',True)
    label(base,(1076,35),'修复版',26,'#97E1BF',True)
    label(base,(719,35),f'{t:05.2f} s',20,'#AFBED1')
    for film,x in [(before,16),(after,728)]: base.paste(closeup(film,t),(x,72))
    return base

def sheet(films,path):
    shots=[(.5,'待机'),(.96,'起步'),(1.32,'左走'),(2.14,'换向'),(2.87,'右走'),(3.43,'收步'),(10.34,'加速'),(10.53,'跑步'),(13.11,'刹停'),(13.7,'待机')]
    board=Image.new('RGB',(76+178*len(shots),86+180*len(films)),'#131924')
    for i,(t,title) in enumerate(shots):
        x=70+178*i; label(board,(x+86,27),title,21,'#F6F1DF',True)
        label(board,(x+86,56),f'{t:.2f} s',16,'#AFBED1')
        for j,(name,film) in enumerate(films):
            y=78+180*j
            if not i: label(board,(35,y+86),name,19,'#E6D8BD' if name=='原版' else '#97E1BF',True)
            board.paste(film.shot(t).crop((554,299,726,473)),(x,y))
    board.save(path)

def inspect(film):
    for first in range(0,len(film.frames),12*9):
        board=Image.new('RGB',(12*160,9*182),'#131924')
        for k,p in enumerate(film.frames[first:first+108]):
            x=160*(k%12); y=182*(k//12)
            board.paste(Image.open(p).crop((560,295,720,456)),(x,y))
            label(board,(x+80,y+171),f'{k+first}    {film.times[k+first]:.3f} s',13,'#AFBED1')
        board.save(film.run/f'continuous-{first:03}.png')

def main(names):
    old=Film(names[0]); films=[('原版',old)]
    if len(names)==1:
        sheet(films,old.run/'before.png'); return
    new=Film(names[1]); films.append(('修复版',new))
    check(old.rec['schedule']==new.rec['schedule'],'different input schedule')
    check([s[1] for s in old.rec['sent']]==[s[1] for s in new.rec['sent']],'different input')
    print('max skew (s)',max(abs(a[0]-b[0]) for a,b in zip(old.rec['sent'],new.rec['sent'])),flush=True)
    new.measure(); inspect(new)
    out=Path(tempfile.mkdtemp(prefix='review-',dir=OUT)); print(out,flush=True)
    sheet(films,out/'frames.png')
    video(out/'south-gate.mp4',(1280,720),13.85,new.shot)
    video(out/'walk-comparison.mp4',(1440,664),13.85,lambda t:comparison(old,new,t))
    files=[old.run/'before.mp4',out/'frames.png',out/'south-gate.mp4',out/'walk-comparison.mp4']
    for f in [old,new]:
        files.extend(f.run/p for p in ['inputs.json','native.log','record.json','measure.csv','frames.sha256'])
    (out/'review.sha256').write_text(''.join(f'{digest(p)}  {p.relative_to(OUT).as_posix()}\n' for p in files),encoding='utf8')

if __name__=='__main__': main(sys.argv[1:])
