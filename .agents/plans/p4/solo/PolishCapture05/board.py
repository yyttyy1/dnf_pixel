"""Compare aligned, native-pixel crops without painting into the gameplay frame."""
from pathlib import Path
import argparse,sys
from PIL import Image,ImageDraw,ImageFont

def text(draw,xy,title,sz,color,bold=False):
    face='msyhbd.ttc' if bold else 'msyh.ttc'
    draw.text(xy,title,fill=color,font=ImageFont.truetype('C:/Windows/Fonts/'+face,sz),anchor='lm')

def stages(run,target):
    cues=[s.split('\t') for s in (run/'cues.tsv').read_text(encoding='utf-8-sig').splitlines()]
    canvas=Image.new('RGB',(1360,798),'#111523')
    draw=ImageDraw.Draw(canvas)
    groups=[('漏刻汲能',(231,278,324),(440,354,872,640)),('逆时回刻',(948,1026,1104),(402,354,834,640))]
    for row,(title,frames,box) in enumerate(groups):
        y=26+row*388
        text(draw,(22,y+2),title,23,'#fce2a2',True)
        text(draw,(153,y+2),'红圈蓄力' if not row else '封墙与青盘',17,'#b5c5d9')
        for col,n in enumerate(frames):
            x=22+442*col
            phase=('预警出现','蓄力途中','命中前一帧')[col]
            data=cues[n]
            caption=(f'{float(data[3])*100:.0f}%' if row==0 else f'剩余 {float(data[7]):.0f} 毫秒')
            text(draw,(x,y+41),phase,17,'#ffffff',True)
            text(draw,(x+145,y+41),caption,16,'#ff9982')
            text(draw,(x+324,y+41),f'{(n-20)/60:6.3f} 秒',16,'#a8bccd')
            with Image.open(run/f'frame-{n}.png') as game:
                canvas.paste(game.crop(box),(x,y+62))
    canvas.save(target)

if __name__=='__main__':
    run=Path(sys.argv[1]).absolute()
    assert run.resolve()==run and run.parent==Path(__file__).resolve().parents[4]/'tmp/polish-film05'
    assert run.name.startswith('preview-')
    stages(run,run/'stages.png')
