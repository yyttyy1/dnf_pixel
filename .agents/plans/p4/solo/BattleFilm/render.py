"""Validate the continuous take, export unmodified stills and render the final 20 seconds."""
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone, timedelta
from itertools import groupby
import argparse, csv, importlib.util, json, math, re, shutil, subprocess, sys
import av
from imageio_ffmpeg import get_ffmpeg_exe
from PIL import Image, ImageChops, ImageStat
sys.dont_write_bytecode=True
from capture import HERE, OUT, BUILD, check, digest, qa, load_manifest

W,H,N = 1280,720,1200
BYTES = W*H*3
TITLES = ('A-熔金双仪','B-苔灯旅团','C-霓虹断层')


def frame(file,index):
    file.seek(index*BYTES)
    return Image.frombytes('RGB',(W,H),file.read(BYTES),'raw','RGB',0,-1)


def validate(run):
    check(run.parent==OUT and run.resolve(strict=True)==run and re.fullmatch('take-[0-9a-z_-]+', run.name),run)
    info=json.loads((run/'inputs.json').read_bytes())
    case=BUILD/info['source']
    check(case.resolve(strict=True)==case and case.parent==BUILD,case)
    check(digest(case/'inputs.sha256')==info['inputs'] and digest(case/'raw.sha256')==info['raw'],'manifest changed')
    check(json.loads((run/'exit.json').read_bytes())==dict(exit=0,raw=info['raw'],source=case.name),'unverified exit')
    text=(run/'game.log').read_text(encoding='utf8',errors='replace')
    first,count=map(int,re.search(r'END_RECORD start=(\d+) count=(\d+)',text).groups())
    with (run/'frames.tsv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    check(count==len(rows)>=N and (run/'frames.rgb').stat().st_size==count*BYTES,'truncated take')
    check(all(int(row['index'])==i and int(row['frame'])==first+i for i,row in enumerate(rows)),'frame sequence')
    paused=[r for r in rows if r['paused']=='True']
    check(len(paused)>=10 and len({(r['ms'],r['x'],r['y'],r['clip'],r['slot'],r['theme']) for r in paused})==1,'pause not frozen')
    check([t for t,_ in groupby(r['theme'] for r in rows)]==list('012012'),'switch sequence')
    cut=rows[-N:]
    counts=Counter(int(r['theme']) for r in cut)
    check([int(t) for t,_ in groupby(r['theme'] for r in cut)]==[0,1,2] and min(counts.values())>=360,counts)
    check(all(r['paused']=='False' for r in cut) and cut[-1]['cleared']=='True' and float(cut[-1]['enemy'])==0, 'unfinished battle')
    check(all(r['clip'] for r in rows) and all(float(b['ms'])>=float(a['ms']) for a,b in zip(cut,cut[1:])), 'motion clock')
    report=dict(exit=0,themes=[0,1,2],source=case.name,raw=info['raw'],first=first,count=count,paused=len(paused),
                cut_start=first+count-N,cut_last=first+count-1,theme_frames=counts,clips=Counter(r['clip'] for r in rows),
                driver=info['qa_dll'],renderer=digest(Path(__file__)))
    print('capture',report,flush=True)
    return rows,report


def stills(run,rows,report,folder,options):
    def locate(test):
        return next(i for i,r in enumerate(rows) if test(r) and r['paused']=='False')
    def hit(clip):
        return next(i for i,r in enumerate(rows) if i and r['clip']==clip and float(r['enemy'])<float(rows[i-1]['enemy']))
    start=len(rows)-N
    picks={}
    for i,label in enumerate(TITLES):
        hits=[k for k,r in enumerate(rows) if k>=start and int(r['theme'])==i and r['cleared']=='False' and float(r['enemy'])<float(rows[k-1]['enemy'])]
        picks[label]=options.get('ABC'[i],hits[len(hits)//2])
        check(start<=picks[label]<len(rows) and int(rows[picks[label]]['theme'])==i,label)
    combo=max(range(start,len(rows)),key=lambda i:int(rows[i]['combo']))
    report['max_combo']=int(rows[combo]['combo'])
    check(report['max_combo']>=2,'missing combo')
    warning=[i for i in range(start,len(rows)) if rows[i]['keeper_warning']=='True']
    report['keeper_warning_frames']=len(warning)
    check(warning,'no warning')
    picks.update({'01-待机':locate(lambda r:r['clip']=='combatIdle'),
                  '02-迈步':locate(lambda r:r['clip']=='walk'),
                  '03-起跑':locate(lambda r:r['clip']=='run')+3,
                  '04-普攻命中':hit('X'),'05-追斩命中':hit('A'),'06-破势命中':hit('S'),
                  '07-暂停':next(i for i,r in enumerate(rows) if r['paused']=='True')+8,
                  '08-暂停返回':next(i for i,r in enumerate(rows) if i and rows[i-1]['paused']=='True' and r['paused']=='False'),
                  '09-连击':combo,'10-首领预警':warning[len(warning)//2],
                  '11-击败守晷人':len(rows)-1})
    for idx,key in enumerate(('combatIdle','walk','run','X','A','S')):
        check(rows[list(picks.values())[idx+3]]['clip']==key,key)
    folder.mkdir(exist_ok=True)
    shots={}
    sheet=Image.new('RGB',(1440,270*((len(picks)+2)//3)))
    with (run/'frames.rgb').open('rb') as file:
        for pos,(name,i) in enumerate(picks.items()):
            target=folder/(name+'.png')
            image=frame(file,i)
            check(image.getcolors(64) is None, name)
            image.save(target)
            shots[target.name]=dict(raw=i,frame=rows[i]['frame'],sha256=digest(target))
            sheet.paste(image.resize((480,270),Image.Resampling.LANCZOS),(pos%3*480,pos//3*270))
    sheet.save(run/'contact.jpg',quality=95)
    report['stills']=shots


def render(run,report,target):
    # Same mixer as the previous film; resolve all WAVs against the NEW game's approved inputs.
    path=qa.TMP/'p4-fightmix/mix.py'
    check(digest(path)=='5fa4c1d98030c793fd4b81ae4e80ae0453547019b27e1a97a04ab2959b24a9c7',path)
    spec=importlib.util.spec_from_file_location('film_mix',path)
    mix=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mix)
    case=BUILD/report['source']
    project=case/'Project'
    pinned=load_manifest(case/'inputs.sha256')
    bank=project/'Assets/Resources/CampaignSounds'
    check(bank.resolve()==bank and all(pinned.get(f.relative_to(project).as_posix())==digest(f) for f in bank.glob('*.wav')),'unmatched WAV')
    mix.BANK=bank
    report['mixer']=digest(path)
    voices=mix.parse(run/'audio.tsv')
    selected=[voices[k] for k in range(report['cut_start'],report['cut_last']+1)]
    check(any('RoomClear' in slot for item in selected for slot in item[4]) and all(item[0]=='Boss' for item in selected[:-25]),'boss sound')
    pcm=target.with_suffix('.wav')
    mix.render(run/'audio.tsv',report['cut_start'],pcm)
    cmd=[get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','error','-n','-f','rawvideo','-pixel_format','rgb24',
         '-video_size','1280x720','-framerate','60','-ss',f"{(report['count']-N)/60:.9f}",'-i',run/'frames.rgb','-i',pcm,
         '-map','0:v','-map','1:a','-t','20','-vf','vflip,scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
         '-c:v','libx264','-preset','veryfast','-crf','15','-g','120','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
         '-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',target]
    subprocess.run(cmd,check=True,creationflags=subprocess.CREATE_NO_WINDOW)


def verify(run,report,target):
    count=samples=quiet=0
    peak=0
    checks={}
    switches=[report['theme_frames'][0],N-report['theme_frames'][2]]
    images={0,N-1,*(n+d for n in switches for d in (-1,0,8)),*range(50,N,100)}
    sheet=Image.new('RGB',(1440,1080))
    with av.open(str(target)) as stream,(run/'frames.rgb').open('rb') as file:
        video=stream.streams.video[0]; audio=stream.streams.audio[0]
        check((video.name,audio.name,video.width,video.height,video.average_rate)==('h264','aac',W,H,60),'codecs')
        check(video.start_time==audio.start_time==0 and video.duration*video.time_base==audio.duration*audio.time_base==20,'duration')
        for decoded in stream.decode():
            if isinstance(decoded,av.VideoFrame):
                check(decoded.pts*decoded.time_base*60==count,'video pts')
                if count in images:
                    image=decoded.to_image()
                    raw=frame(file,report['count']-N+count)
                    diff=ImageStat.Stat(ImageChops.difference(image,raw)).mean
                    check(max(diff)<7,(count,diff))
                    checks[count]=[round(x,2) for x in diff]
                    if count%100==50:
                        i=count//100
                        sheet.paste(image.resize((480,270),Image.Resampling.LANCZOS),(i%3*480,i//3*270))
                count+=1
            else:
                check(decoded.format.name=='fltp' and decoded.sample_rate==48000 and len(decoded.planes)==2,'audio format')
                check(decoded.pts*decoded.time_base*48000==samples,'audio pts')
                samples+=decoded.samples
                local=max(abs(x) for plane in decoded.planes for x in memoryview(plane).cast('f')[:decoded.samples])
                peak=max(peak,local)
                quiet+=int(local<.0001)
    check(count==N and 960000<=samples<961024 and .02<peak<1 and quiet<40,(count,samples,peak,quiet))
    sheet.save(run/'decoded.jpg',quality=95)
    report.update(movie=digest(target),frames=count,samples=samples,peak_db=round(20*math.log10(peak),3),rgb_mae=checks)


def publish(run,report,stills_dir,target):
    stamp=datetime.now(timezone(timedelta(hours=8))).strftime('%Y%m%d-%H%M%S')
    builds=HERE.parents[4]/'Builds'
    check(builds.resolve(strict=True)==builds,builds)
    folder=builds/('暮铃镇-战斗三案实录-'+stamp)
    folder.mkdir()
    motion=folder/'角色动作与暂停'
    motion.mkdir()
    movie=folder/'剑士对战守晷人-战斗界面三案-20秒.mp4'
    shutil.copyfile(target,movie)
    check(digest(movie)==report['movie'],'copy mismatch')
    for name,info in report['stills'].items():
        dest=(folder if name[0] in 'ABC' else motion)/name
        shutil.copyfile(stills_dir/name,dest)
        check(digest(dest)==info['sha256'],name)
    report.update(folder=folder.name,movie_name=movie.name)
    (run/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')
    files=sorted(p for p in run.iterdir() if p.is_file() and p.name!='evidence.sha256')
    with (run/'evidence.sha256').open('x',encoding='utf8') as f:
        for path in files:
            f.write(f'{digest(path)}  {path.name}\n')
    print(folder,report['movie'],digest(run/'evidence.sha256'),flush=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('take',type=Path)
    cli.add_argument('--shots',nargs=3,type=int,metavar=('A','B','C'),help='absolute zero-based indices in frames.rgb')
    cli.add_argument('--publish',action='store_true')
    args=cli.parse_args()
    run=args.take.absolute()
    check(not (run/'evidence.sha256').exists(),'already published')
    rows,report=validate(run)
    options=dict(zip('ABC',args.shots or []))
    stills(run,rows,report,run/'stills',options)
    if args.publish:
        target=run/'battle.mp4'
        render(run,report,target)
        verify(run,report,target)
        publish(run,report,run/'stills',target)
