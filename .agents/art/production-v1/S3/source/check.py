"""Read back the deliverables; verify their actual pixels against the reference inputs."""
from post import OUT,ROOT,ART,H7,POST,CLIPS,DATA,Image,json,csv,zlib,struct
from PIL import ImageChops,ImageSequence
from hashlib import sha256

def readback(path):
    data=path.read_bytes()
    def unpack(fmt,off): return struct.unpack_from('<'+fmt,data,off)
    size,magic,n,w,h,bits=unpack('I5H',0)
    assert (size,magic,w,h,bits)==(len(data),0xa5e0,96,96,32)
    off=128
    for i in range(n):
        size,magic,_,ms,count=unpack('IHHH2xI',off)
        assert magic==0xf1fa
        end=off+size; off+=16; layers=0
        image=Image.new('RGBA',(w,h))
        for _ in range(count):
            size,kind=unpack('IH',off)
            if kind==0x2005:
                assert unpack('HhhBHh5xHH',off+6)==(layers,0,0,255,2,0,w,h)
                cel=Image.frombytes('RGBA',(w,h),zlib.decompress(data[off+26:off+size]))
                image.alpha_composite(cel); layers+=1
            off+=size
        assert off==end and layers==4
        yield image,ms
    assert off==len(data)

def digest(p): return sha256(p.read_bytes()).hexdigest()

def run():
    ref=Image.new('RGBA',(96,96)); ref.paste(POST,(16,8))
    report={}
    for nm,sha in [('DuskDojo','a03c5c05f5330623c471538c8db49fd861f36c6ca2a4f85d1d585ce5c9ee7489'),
                   ('TrainingDummy','a9eaaceb3b8ff882b63341a2ee82a557f6991e24666fff52e7b1f72a2e98c764')]:
        assert digest(ART/(nm+'.png'))==sha
    with (OUT/'timing.csv').open(encoding='utf8') as f: timing=list(csv.DictReader(f))
    for clip in CLIPS:
        rows=[row for row in timing if row['clip']==clip]
        elapsed=0; left=96; right=96; top=96
        for row,(sprite,ms) in zip(rows,readback(OUT/'source'/(clip+'.aseprite')),strict=True):
            img=Image.open(OUT/row['path'])
            assert img.mode=='RGBA' and img.size==(96,96) and sprite.tobytes()==img.tobytes()
            assert img.crop((0,76,96,96)).tobytes()==ref.crop((0,76,96,96)).tobytes()
            assert {v for _,v in img.getchannel('A').getcolors()}=={0,255}
            x,y,x1,y1=img.getbbox()
            left,right,top=min(x,left),min(96-x1,right),min(y,top)
            assert min(left,right,top)>0 and y1==96
            assert int(row['hold_ms'])==ms and int(row['start_ms'])==elapsed
            elapsed+=ms
        assert ref.tobytes()==img.tobytes()
        assert elapsed==(320 if clip=='reset' else 420)
        report[clip]={'keys':len(rows),'active_ms':elapsed,'padding_min_LRT':[left,right,top],'idle_delta':0,'foot_delta':0}
    for name,factor in [('speed',1),('slow',4)]:
        gif=Image.open(OUT/'review'/(name+'.gif'))
        duration=sum(f.info['duration'] for f in ImageSequence.Iterator(gif))
        assert duration==890*factor
        report[name+'_ms']=duration
    base=Image.open(ART/'DuskDojo.png').convert('RGB')
    patch=Image.open(OUT/'plates/floor-only.png')
    result=Image.open(OUT/'plates/dojo-floor-test.png')
    bbox=ImageChops.difference(result,base).getbbox()
    assert bbox==(0,207,600,302)
    assert Image.alpha_composite(base.convert('RGBA'),patch).convert('RGB').tobytes()==result.tobytes()
    report['changed_bbox']=bbox
    hero_path=ROOT/'Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png'
    boot=Image.open(hero_path).getchannel('A')
    assert list(boot.getbbox())==DATA['idle_bbox_exclusive']
    alpha=Image.new('L',(1194,672))
    alpha.paste(boot,(366-64,445-115))
    occluded=[760-alpha.crop((360,341-dy,436,351-dy)).histogram()[0] for dy in (0,22)]
    assert occluded[0]>0 and occluded[1]==0
    report['tick566_idle_substitution_bar_overlap_px']=occluded
    trace={int(row['tick']):row for row in json.loads((OUT/'trace.json').read_text(encoding='utf-8-sig'))}
    assert trace[91]['frozen'] and trace[91]['flash']==trace[99]['flash'] and trace[91]['hp']==24
    assert trace[312]['flash']==trace[419]['flash']>0 and trace[312]['hp']==0
    assert trace[422]['wave']==2 and trace[0]['hp']==36 and trace[0]['xy']==[682,502]
    report['verified_trace_ticks']=list(trace)
    inputs=[*ART.glob('*.png*'),hero_path,H7/'scale.json',H7/'palette.csv',H7/'review/actual.png',
            *[ROOT/f'Assets/Scripts/Training/Training{part}.cs' for part in ['Game','View','Hud','Room','Sprites']],
            ROOT/'Assets/Data/CombatConfig.json',ROOT/'Assets/Scripts/Combat/SkillTimeline.cs',ROOT/'Assets/Scenes/Main.unity']
    report['inputs_sha256']={p.relative_to(ROOT).as_posix():digest(p) for p in inputs}
    report['art_sha256']={p.relative_to(OUT).as_posix():digest(p) for p in sorted(OUT.rglob('*')) if p.suffix in ('.png','.gif','.aseprite','.csv')}
    (OUT/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print({k:v for k,v in report.items() if not k.endswith('sha256')})

if __name__=='__main__': run()
