"""B: time-only edit of ../frames. No external artwork, no hit event."""
from pathlib import Path
import csv, json, hashlib
from PIL import Image, ImageDraw

OUT=Path(__file__).resolve().parent
A=OUT.parent
# Reach the belt at 200. Two more pixels of compression, 170 ms of stillness.
# The foot is still on the ground at 580. Preserve A's quick release and follow-through.
PRE={0:0,30:20,60:40,90:60,120:80,150:100,180:120,210:140,250:160,290:180,
     330:200,380:300,430:360,470:410}

def table(name):
    with (A/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def save(name,rows):
    with (OUT/name).open('w',encoding='utf8',newline='') as f:
        tab=csv.DictWriter(f,fieldnames=rows[0]);tab.writeheader();tab.writerows(rows)

def clock(t):return PRE[t] if t<500 else t+80

def preview(im,k):
    ink=im.crop((53,39,243,192));bg=Image.new('RGB',ink.size,'#29384e')
    bg.paste(ink,mask=ink.getchannel('A'))
    return bg.resize((190*k,153*k),Image.Resampling.NEAREST)

def export(name,rows,ims):
    pictures=[preview(ims[r['a_ms']],4) for r in rows]
    holds=[r['hold_ms'] for r in rows]
    args={'optimize':False,'disposal':1} if name.endswith('gif') else {}
    pictures[0].save(OUT/name,save_all=True,append_images=pictures[1:],duration=holds,loop=0,**args)
    file=Image.open(OUT/name);assert file.n_frames==len(rows)
    t=0
    for i,r in enumerate(rows):
        file.seek(i)
        assert int(file.info['duration'])==holds[i] and r['t_ms']==t
        assert file.convert('RGB').tobytes()==pictures[i].tobytes()
        t+=holds[i]
    assert t==980
    return {'poses':len(rows),'duration_ms':t,'sha256':hashlib.sha256((OUT/name).read_bytes()).hexdigest()}

def main():
    rows=[];ims={};gif=[]
    for src in table('timeline.csv'):
        a=int(src['t_ms']);t=clock(a);d=int(src['hold_ms']);ref='../'+src['frame']
        ims[a]=Image.open(OUT/ref).convert('RGBA')
        phase='enter' if t<200 else 'compress' if t<410 else 'lock' if t<580 else src['phase']
        rows.append(dict(t_ms=t,hold_ms=clock(a+d)-t,frame=ref,a_ms=a,phase=phase,
                         v05_cel_ms=int(src['source_cel_ms']),v05_event=src['v05_event'],kind=src['kind']))
    save('timeline.csv',rows)
    for r in table('gif.csv'):
        u=int(r['start_ms']);a=int(r['reference_ms']);t=clock(u)
        gif.append(dict(t_ms=t,hold_ms=clock(u+int(r['hold_ms']))-t,frame=f'../frames/{a:03}.png',a_ms=a,exact_ms=clock(a)))
    save('gif.csv',gif)
    assert rows[-1]['t_ms']==980 and not rows[-1]['hold_ms']
    assert next(r for r in rows if r['v05_event']=='hit')['t_ms']==709
    assert min(r['hold_ms'] for r in gif)>=20
    keys=[0,90,180,330,430,470,500,570,600,629,753,870]
    page=Image.new('RGB',(1528,978),'#192538')
    for i,a in enumerate(keys):
        x,y=i%4*382,i//4*326
        page.paste(preview(ims[a],2),(x,y))
        r=next(k for k in rows if k['a_ms']==a)
        caption=f"{r['t_ms']} ms    +{r['hold_ms']} ms"
        ImageDraw.Draw(page).text((x+8,y+308),caption,fill='#cee3fa')
    page.save(OUT/'keys.png')
    audit={name:export(name,rr,ims) for name,rr in [('real.gif',gif),('real.apng',rows[:-1])]}
    (OUT/'checks.json').write_text(json.dumps(audit,indent=2)+'\n','utf8')
    print(audit)

if __name__=='__main__':main()
