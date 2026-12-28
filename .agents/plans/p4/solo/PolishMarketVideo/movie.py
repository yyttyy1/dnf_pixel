"""Encode the entire 60 Hz Win64 campaign take, then audit the decoded video and audio."""
import argparse, csv, hashlib, importlib.util, io, json, math, re, shutil, subprocess, sys, tempfile, wave
from collections import Counter
from contextlib import redirect_stdout
from datetime import datetime, timezone, timedelta
from pathlib import Path

import av
from imageio_ffmpeg import get_ffmpeg_exe
from PIL import Image, ImageChops, ImageStat

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[5]
TMP = ROOT / '.agents/tmp'
OUT = TMP / 'polish-marketvideo'
MIX = TMP / 'p4-fightmix/mix.py'
MIX_HASH = '5fa4c1d98030c793fd4b81ae4e80ae0453547019b27e1a97a04ab2959b24a9c7'
W,H,FPS,SR = 1280,720,60,48000
BYTES,STEP = W*H*3,SR//FPS


def check(condition, hint):
    if not condition:
        raise ValueError(hint)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def manifest(path):
    pairs = [line.split('  ',1) for line in path.read_text(encoding='utf-8-sig').splitlines()]
    values = {key:sha for sha,key in pairs}
    check(len(pairs)==len(values) and all(re.fullmatch(r'[0-9a-f]{64}',v) for v in values.values()),path)
    return values


def read(path):
    return json.loads(path.read_bytes())


def approve(run, offset, out_index, publish):
    check(run.resolve(strict=True)==run and run.parent.parent==TMP and re.fullmatch('polish-[a-z0-9-]+',run.parent.name),run)
    evidence = manifest(run/'evidence.sha256')
    lossless='frames.mkv' in evidence
    files=['frames.mkv','pixels.tsv'] if lossless else ['frames.rgb']
    for name in files+['inputs.json','audio.tsv','frames.tsv','report.json']:
        path = run/name
        check(path.resolve(strict=True)==path and digest(path)==evidence[name], path)
    info,report = read(run/'inputs.json'), read(run/'report.json')
    source = report['source']
    check(source==info['source'] and re.fullmatch('run-polish[0-9]+',source) and report['exit']==0, source)
    case = TMP/'polish-build'/source
    check(case.resolve(strict=True)==case, case)
    approved = read(case/'validated.json')
    check(report['raw']==info['raw']==approved['raw.sha256']==digest(case/'raw.sha256'), 'raw player manifest mismatch')
    check(info['inputs']==approved['inputs.sha256']==digest(case/'inputs.sha256'), 'input manifest mismatch')
    if publish:
        check(info['raw']==publish and source=='run-polish04', 'publish requires an approved final take')
        marks=report['marks']
        check(lossless and report['award'] and report['auction_cancel'] and
            0<marks['PAID']<marks['WON']<marks['EQUIPPED']<marks['BOUGHT']<marks['POSTED']<marks['RETURNED']<report['count'],
            'missing purchase, equip, auction or cancellation')
    count, first = report['count'],report['first']
    check(0<=offset<count and (offset==0 if lossless else (run/'frames.rgb').stat().st_size==count*BYTES), 'truncated or invalid take')
    with (run/'frames.tsv').open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f,delimiter='\t'))
    check(len(rows)==count and all((int(r['index']),int(r['frame']))==(i,i+first) for i,r in enumerate(rows)), 'frame gap')
    changes = []
    for i,r in enumerate(rows[offset:]):
        phase = r.get('phase',run.parent.name)
        if i==0 or phase!=changes[-1]['phase']:
            changes.append(dict(phase=phase, index=out_index+i, seconds=round((out_index+i)/FPS,3)))
    return dict(take=run.relative_to(TMP).as_posix(), evidence=digest(run/'evidence.sha256'),
                source=source, raw=info['raw'], inputs=info['inputs'], changes=changes,
                index=out_index, first=first+offset, offset=offset, count=count-offset, lossless=lossless)


def mixer_for(case):
    check(digest(MIX)==MIX_HASH, MIX)
    spec=importlib.util.spec_from_file_location('flow_mix',MIX)
    mix=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mix)
    pinned=manifest(case/'inputs.sha256')
    project=case/'Project'
    mix.BANK=project/'Assets/Resources/CampaignSounds'
    check(mix.BANK.resolve(strict=True)==mix.BANK and mix.STEP==STEP, mix.BANK)
    files=list(mix.BANK.glob('*.wav'))
    check(files and all(f.resolve()==f and pinned.get(f.relative_to(project).as_posix())==digest(f) for f in files),'unapproved WAV')
    return mix


def audio(folder,takes):
    mix=mixer_for(TMP/'polish-build'/takes[0]['source'])
    pcm=folder/'sound.wav'
    with wave.open(str(pcm),'wb') as out:
        out.setparams((2,2,SR,0,'NONE','not compressed'))
        for j,item in enumerate(takes):
            events=TMP/item['take']/'audio.tsv'
            part=folder/f'scene-{j}.wav'
            mix.FRAMES=item['count']
            mix.SIZE=mix.FRAMES*STEP
            trace=mix.parse(events)
            seq=[trace[i] for i in range(item['first'],item['first']+mix.FRAMES)]
            item['tracks']=dict(Counter(row[0] for row in seq))
            item['events']=[dict(index=item['index']+i, voice=name) for i,row in enumerate(seq) for k,name in enumerate(row[4])
                            if name!='-' and (not i or name!=seq[i-1][4][k])]
            with redirect_stdout(io.StringIO()) as log:
                mix.render(events,item['first'],part)
            item['mix']=log.getvalue().replace('20.000s', f'{mix.FRAMES/FPS:.3f}s')
            print(item['mix'],flush=True)
            with wave.open(str(part),'rb') as src:
                check(src.getparams()[:4]==(2,2,SR,mix.SIZE),part)
                out.writeframesraw(src.readframes(mix.SIZE))
    return pcm


def encode(folder,takes,pcm):
    target=folder/'flow.mp4'
    cmd=[get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','error','-n']
    for item in takes:
        if item.get('lossless'):
            cmd+=['-threads','3','-i',TMP/item['take']/'frames.mkv']
            continue
        cmd += ['-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate',str(FPS),
                '-skip_initial_bytes',str(item['offset']*BYTES),'-i',TMP/item['take']/'frames.rgb']
    cmd += ['-i',pcm]
    n=len(takes)
    pipeline=''.join(f'[{i}:v]' for i in range(n))
    if n>1:
        pipeline+=f'concat=n={n}:v=1:a=0,'
    pipeline+='settb=1/60,setpts=N,vflip,scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p[v]'
    cmd += ['-filter_complex_threads','3','-filter_complex',pipeline,'-map','[v]','-map',f'{n}:a',
            '-c:v','libx264','-threads','6','-r',str(FPS),'-preset','veryfast','-crf','14','-g','120',
            '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
            '-c:a','aac','-b:a','192k','-ar',str(SR),'-movflags','+faststart',target]
    print('Encoding',sum(t['count'] for t in takes),'frames',target,flush=True)
    subprocess.run(cmd,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    return target


def frame(takes,index):
    item=next(t for t in reversed(takes) if t['index']<=index)
    with (TMP/item['take']/'frames.rgb').open('rb') as file:
        file.seek((index-item['index']+item['offset'])*BYTES)
        return Image.frombytes('RGB',(W,H),file.read(BYTES),'raw','RGB',0,-1)


def references(takes,points):
    for item in takes:
        start,count=item['index'],item['count']
        wanted={i-start for i in points if start<=i<start+count}
        if not item.get('lossless'):
            for i in sorted(wanted):
                yield start+i,frame(takes,start+i)
            continue
        folder=TMP/item['take']
        samples={int(i):h for i,h in (line.split('\t') for line in (folder/'pixels.tsv').read_text(encoding='utf-8-sig').splitlines())}
        check(set(samples)==set(range(0,count,120)), 'missing original RGB24 frame hashes')
        n=0
        with av.open(str(folder/'frames.mkv')) as media:
            video,=media.streams.video
            video.thread_count=3
            check((video.name,video.width,video.height,video.average_rate)==('h264',W,H,FPS), 'unexpected lossless stream')
            for source in media.decode(video):
                # Matroska timestamps round each 60 Hz frame to the nearest millisecond.
                check(abs(source.pts*source.time_base*FPS-n)<=.031,('lossless PTS',n))
                if n in wanted or n in samples:
                    image=source.to_image()
                    if n in samples:
                        check(hashlib.sha256(image.tobytes()).hexdigest()==samples[n], ('different original frame',n))
                    if n in wanted:
                        yield start+n,image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                n+=1
        check(n==count, ('lossless frame count', n, count))


def sample_points(takes,total):
    # Cover both sides of each menu transition, the main hits and the last frame.
    points=set(range(FPS//2,total,FPS))
    for item in takes:
        for change in item['changes']:
            points.update(change['index']+d for d in (-1,0,5))
        for event in item['events']:
            if 'Hit' in event['voice'] or 'RoomClear' in event['voice']:
                points.add(event['index']+6)
    points.add(total-1)
    return sorted(i for i in points if 0<=i<total)


def verify(target,takes):
    total=sum(t['count'] for t in takes)
    points=sample_points(takes,total)
    originals=references(takes,points)
    sheet=Image.new('RGB',(1280,180*((len(points)+3)//4)))
    n=samples=quiet=0
    peak=0.
    differences={}
    with av.open(str(target)) as media:
        check(len(media.streams.video)==len(media.streams.audio)==1, 'unexpected streams')
        video,sound=media.streams.video[0],media.streams.audio[0]
        check((video.name,video.width,video.height,video.average_rate,video.format.name,sound.name)==
              ('h264',W,H,FPS,'yuv420p','aac'), 'unexpected stream format')
        check(video.start_time==sound.start_time==0 and video.duration*video.time_base*FPS==total, 'video length')
        check(abs(sound.duration*sound.time_base*SR-total*STEP)<=48, 'sound length')
        for decoded in media.decode():
            if isinstance(decoded,av.VideoFrame):
                check(decoded.pts*decoded.time_base*FPS==n, ('video PTS',n))
                luma=decoded.planes[0]
                check(max(memoryview(luma)[::313])>55, ('black frame',n))
                if n in points:
                    image=decoded.to_image()
                    index,original=next(originals)
                    check(index==n, ('missing source frame',n))
                    error=ImageStat.Stat(ImageChops.difference(image,original)).mean
                    check(max(error)<7,(n,error))
                    cell=len(differences)
                    sheet.paste(image.resize((320,180),Image.Resampling.LANCZOS),(cell%4*320,cell//4*180))
                    differences[n]=[round(x,3) for x in error]
                n+=1
            else:
                check(decoded.format.name=='fltp' and decoded.sample_rate==SR and len(decoded.planes)==2, 'sound format')
                check(decoded.pts*decoded.time_base*SR==samples, ('sound PTS',samples))
                local=max(abs(x) for plane in decoded.planes for x in memoryview(plane).cast('f')[:decoded.samples])
                peak=max(peak,local)
                samples+=decoded.samples
                quiet+=int(local<.0001)
    check(next(originals,None) is None, 'missing media frames')
    check(n==total and total*STEP<=samples<total*STEP+1024 and .02<peak<1 and quiet<40, (n,total,samples,peak,quiet))
    sheet.save(target.with_name('decoded.jpg'),quality=94)
    return dict(frames=n,duration=n/FPS,samples=samples,silent_packets=quiet,peak_db=round(20*math.log10(peak),3),
                rgb_mae=differences,movie=digest(target),source=takes[0]['source'],raw=takes[0]['raw'],
                takes=takes,mixer=MIX_HASH,encoder=digest(SCRIPT))


def publish(target, report):
    stamp=datetime.now(timezone(timedelta(hours=8))).strftime('%Y%m%d-%H%M%S')
    builds=ROOT/'Builds'
    check(builds.resolve(strict=True)==builds,builds)
    dest=builds/f'暮铃镇-商城与拍卖-{stamp}'
    dest.mkdir()
    movie=dest/'暮铃镇-商城与拍卖.mp4'
    shutil.copyfile(target,movie)
    check(digest(movie)==report['movie'],movie)
    report['output']=movie.relative_to(ROOT).as_posix()
    print(movie, report['movie'],flush=True)


def main(args):
    check(OUT.resolve()==OUT,OUT)
    OUT.mkdir(exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='encode-',dir=OUT))
    print('Inspecting',folder,flush=True)
    inputs=[(run,0) for run in args.takes]
    takes=[]
    for run,start in inputs:
        item=approve(run.absolute(),start,sum(t['count'] for t in takes),args.publish)
        print(item['take'],item['count'],'frames',item['changes'],flush=True)
        takes.append(item)
    check(len({t['raw'] for t in takes})==len({t['inputs'] for t in takes})==1, 'inconsistent take sources')
    if args.publish:
        check(len(takes)==1 and takes[0]['take'].startswith('polish-marketvideo/'),'expected a single complete take')
    pcm=audio(folder,takes)
    movie=encode(folder,takes,pcm)
    report=verify(movie,takes)
    if args.publish:
        take=takes[0]
        check(take['tracks']=={'Town':take['count']}, 'missing town music')
        expected={'SHOP':'UiConfirm','CHECKOUT':'UiConfirm','PAID':'Saved','GIFT':'UiConfirm','WON':'Saved','EQUIPPED':'Saved',
                  'STREET':'UiCancel','AUCTION':'UiConfirm','END':'UiCancel'}
        events=[(e['index'],e['voice'].split(':',1)[1]) for e in take['events']]
        check(events==[(c['index'],expected[c['phase']]) for c in take['changes'] if c['phase'] in expected],
              'shop or auction event desynchronised')
        publish(movie,report)
    (folder/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    with (folder/'evidence.sha256').open('x',encoding='utf8') as f:
        for p in sorted(folder.iterdir()):
            if p.name!='evidence.sha256':
                f.write(f'{digest(p)}  {p.name}\n')
    print('Decoded',report['frames'],report['duration'],report['samples'],report['peak_db'],len(report['rgb_mae']),flush=True)
    print('Evidence',folder,digest(folder/'evidence.sha256'),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('takes',nargs='+',type=Path,help='market video capture')
    parser.add_argument('--publish',metavar='RAW_SHA256',help='publish the verified final build locally')
    main(parser.parse_args())
