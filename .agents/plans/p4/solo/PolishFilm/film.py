"""Replay the same controls as BattleFilm in an isolated, manifest-pinned polish player."""
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
import argparse, csv, importlib.util, inspect, json, math, shutil, subprocess, sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent / 'BattleFilm'
sys.path.insert(0, str(TOOLS))
import capture as original
import render as old
from capture import check, digest, qa, replace, snapshot, fingerprint
from render import Image, ImageStat, ImageChops, get_ffmpeg_exe, av

OUT = qa.TMP / 'polish-film'
BUILD = qa.TMP / 'polish-build'
BASE = qa.TMP / 'p4-battlefilm/take-2zhxyk8_'
MIX = qa.TMP / 'p4-fightmix/mix.py'
OLD_REPORT = 'TickReport(Time.unscaledDeltaTime);'
QA_REPORT = '''TickReport(Time.deltaTime);
            if (phase=="FIGHT" && wins==3)
            {
                Require(Time.captureFramerate==60 && Mathf.Abs(Time.deltaTime-1f/60f)<.000001f,"report capture dt");
                if (age>=119 && age<=135)
                    Trace(FormattableString.Invariant($"POLISH_CLOCK frame={Time.frameCount} dt={Time.deltaTime:R} native={Time.unscaledDeltaTime:R} numbers={battleReport.Count}"));
            }'''
PINS = {
    TOOLS/'Film.cs': 'c1f6a137dff5083ddd75e089ad69928e03fe283f005c361577deb8ca35dd9283',
    TOOLS/'capture.py': 'c27768789a83753ce6ca2bd5219399a69a299b7c14153f64c828e0e2e652ecdc',
    TOOLS/'render.py': '96f6db11e20f5b90b5304e6f602fd9a84a8e07936cd856ea040756dfabf2d120',
    MIX: '5fa4c1d98030c793fd4b81ae4e80ae0453547019b27e1a97a04ab2959b24a9c7',
    BASE/'frames.tsv': '5cf6661d4376372382bffc024b264d69de9c573cd2b22790334358d44a5b96be',
    BASE/'stills/06-破势命中.png': '2b3341b302d284220f8707b5b409e7176e01add6df6eb90a3738e594771f7d8c',
    qa.DRIVER: '5a159586407f60a2139829affe9af1ceef48f5f191221975e615f5113adb89ea',
}


def driver_tools():
    # BattleFilm puts the world on the capture clock but leaves TickReport on wall time.
    # Add a single QA-only replacement to its compiler's existing M4Game patch list.
    source = inspect.getsource(original.driver_tools)
    anchor = "    changes['CampaignSounds.cs']="
    patch = "    changes['M4Game.cs'].append(" + repr((OLD_REPORT, QA_REPORT)) + ")\n"
    # The patch list itself lives inside a Python triple-quoted literal in BattleFilm.
    source = replace(source, anchor, patch.replace('\\', '\\\\') + anchor)
    scope = dict(vars(original))
    exec(source, scope)
    return scope['driver_tools']()


def prepare():
    for file, expected in PINS.items():
        check(digest(file) == expected, file)
    check(fingerprint(snapshot(original.SEED)) == original.SEED_HASH, 'changed synthetic save')
    check((BASE/'frames.rgb').stat().st_size == 1696 * old.BYTES, 'old take truncated')
    data = qa.UNITY.parent/'Data'
    for tool in [data/'NetCoreRuntime/dotnet.exe', data/'DotNetSdkRoslyn/csc.dll', Path(get_ffmpeg_exe())]:
        check(tool.is_file(), tool)
    check(OUT.resolve() == OUT and shutil.disk_usage(qa.TMP).free > 8*1024**3, OUT)
    driver_tools()
    # Keep BattleFilm's controls and checks intact, using the private clock and roots.
    body = replace(inspect.getsource(original.capture), "'run-battle[0-9a-z-]+'", "'run-polish[0-9]+'")
    scope = dict(vars(original), BUILD=BUILD, OUT=OUT, __file__=__file__, driver_tools=driver_tools)
    exec(body, scope)
    old.OUT, old.BUILD = OUT, BUILD
    print('Prepared', BUILD, OUT, 'AV', av.__version__, flush=True)
    return scope['capture']


def compare(run, rows, report):
    with (BASE/'frames.tsv').open(encoding='utf-8-sig') as f:
        baseline = list(csv.DictReader(f, delimiter='\t'))
    check(len(rows) == len(baseline), 'take length differs')
    ignored = {'frame', 'clip', 'slot'}  # Unity frame counter before capture and art may differ.
    keys = baseline[0].keys() - ignored
    changes = [(i, k, a[k], b[k]) for i, (a,b) in enumerate(zip(baseline, rows)) for k in keys if a[k]!=b[k]]
    check(not changes, ('simulation or HUD timing differs', len(changes), changes[:8]))
    check(rows[142]['clip']=='S' and rows[142]['segment']=='strike' and
          float(rows[141]['enemy'])-float(rows[142]['enemy']) == 460, 'not the same hit')
    report.update(baseline=BASE.name, matched_fields=sorted(keys), matched_frames=len(rows),
                  hit=rows[142], visual_changes=sum((a['clip'],a['slot'])!=(b['clip'],b['slot']) for a,b in zip(baseline,rows)))
    # Each pair consists of two exact crops from readback, with no enlargement, text or filters.
    times = (130, 138, 141, 142, 148, 156, 164, 178)
    box = (400, 230, 800, 600)
    grid = Image.new('RGB', (2*802, 4*372), '#101620')
    with (BASE/'frames.rgb').open('rb') as prev, (run/'frames.rgb').open('rb') as now:
        for n,i in enumerate(times):
            left = old.frame(prev, i).crop(box)
            right = old.frame(now, i).crop(box)
            pair = Image.new('RGB',(800,370))
            pair.paste(left, (0,0)); pair.paste(right, (400,0))
            grid.paste(pair, ((n%2)*802, (n//2)*372))
            if i == 142:
                pair.resize((1600,740), Image.Resampling.NEAREST).save(run/'hit-pair.png')
                old.frame(now, i).save(run/'hit.png')
        for i in (94, 102, 141, 148, 156, 164, 178, 630, 1010, 1116, 1484):
            old.frame(now, i).save(run/f'frame-{i}.png')
    grid.save(run/'adjacent.png')
    report['pairs'] = dict(raw=times, box=box, order='before/after')
    print('Same simulation for', len(rows), 'frames; hit:', rows[142], flush=True)


def evidence(run):
    check(run.resolve(strict=True)==run and run.parent==OUT and not (run/'evidence.sha256').exists(), run)
    rows, report = old.validate(run)
    game = (run/'M4Game.cs').read_text(encoding='utf-8-sig')
    check(game.count(QA_REPORT)==1 and OLD_REPORT not in game and
          game.count('world.Frame(Time.deltaTime * 1000f,false);')==1, 'QA clocks not paired')
    clock = [s.split('POLISH_CLOCK ',1)[1] for s in (run/'game.log').read_text(encoding='utf8',errors='replace').splitlines() if 'POLISH_CLOCK ' in s]
    check(any(s.startswith('frame='+rows[142]['frame']+' ') for s in clock), 'missing clock sample at hit')
    report['clock'] = dict(hz=60, baseline_world='Time.deltaTime', baseline_report='Time.unscaledDeltaTime',
                           qa_world_and_report='Time.deltaTime', release_world_and_report='Time.unscaledDeltaTime',
                           note='原版跳字数量及停留步数受采集时钟影响，不作同帧因果比较。正式游戏时钟未改。',
                           hit_samples=clock)
    compare(run, rows, report)
    old.stills(run, rows, report, run/'stills', dict(A=630, B=1116, C=1484))
    report['renderer'] = digest(Path(__file__))
    report['tools'] = {p.name: sha for p,sha in PINS.items()}
    report['full_movie_source'] = {'first':20, 'last':len(rows)-1, 'fps':60}
    (run/'report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf8')
    files = sorted(p for p in run.iterdir() if p.is_file()) + sorted((run/'stills').glob('*.png'))
    lines = [f'{digest(p)}  {p.relative_to(run).as_posix()}\n' for p in files]
    with (run/'evidence.sha256').open('x', encoding='utf8') as f:
        f.writelines(lines)
    print('Evidence',run,digest(run/'evidence.sha256'),flush=True)


def movie(run):
    check(run.resolve(strict=True)==run and run.parent==OUT, run)
    hashes=original.load_manifest(run/'evidence.sha256')
    for name in ('report.json', 'frames.rgb', 'audio.tsv'):
        check(hashes[name]==digest(run/name), name)
    report=json.loads((run/'report.json').read_bytes())
    case = BUILD / report['source']
    check(case.parent==BUILD and case.resolve(strict=True)==case, case)
    project = case/'Project'
    pinned = original.load_manifest(case/'inputs.sha256')
    check(digest(case/'inputs.sha256')==json.loads((run/'inputs.json').read_bytes())['inputs'], 'different inputs')
    bank=project/'Assets/Resources/CampaignSounds'
    check(bank.resolve()==bank and all(pinned.get(f.relative_to(project).as_posix())==digest(f) for f in bank.glob('*.wav')), 'unexpected WAV')
    encode(run, run/'film', report, bank)


def encode(run, folder, report, bank):
    check(folder.resolve()==folder and folder.is_relative_to(OUT),folder)
    start = report['full_movie_source']['first']
    count = report['count'] - start
    spec = importlib.util.spec_from_file_location('polish_mix', MIX)
    mix = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mix)
    mix.BANK, mix.FRAMES, mix.SIZE = bank, count, count*mix.STEP
    folder.mkdir()
    target = folder/'battle.mp4'
    pcm = folder/'battle.wav'
    # The previous mixer's message mentions its historical 20 s cut; report actual samples.
    with redirect_stdout(StringIO()) as tape:
        mix.render(run/'audio.tsv', report['first']+start, pcm)
    print(tape.getvalue().replace('20.000s',f'{count/60:.3f}s'),flush=True)
    cmd=[get_ffmpeg_exe(),'-nostdin','-hide_banner','-loglevel','error','-n','-f','rawvideo','-pixel_format','rgb24',
         '-video_size','1280x720','-framerate','60','-skip_initial_bytes',str(start*old.BYTES),'-i',run/'frames.rgb','-i',pcm,
         '-map','0:v','-map','1:a','-vf','vflip,scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p',
         '-c:v','libx264','-threads','6','-preset','veryfast','-crf','15','-g','120','-color_primaries','bt709',
         '-color_trc','bt709','-colorspace','bt709','-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',target]
    subprocess.run(cmd,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    frames=samples=quiet=0
    peak=0
    rgb={}
    with av.open(str(target)) as stream, (run/'frames.rgb').open('rb') as raw:
        video,audio=stream.streams.video[0],stream.streams.audio[0]
        check((video.name, audio.name, video.width, video.height, video.average_rate)==('h264', 'aac',1280,720,60), 'format')
        check(video.start_time==audio.start_time==0 and video.duration*video.time_base*60==count, 'video length')
        check(abs(audio.duration*audio.time_base*48000-mix.SIZE)<=48, 'audio length')
        for item in stream.decode():
            if isinstance(item,av.VideoFrame):
                check(item.pts*item.time_base*60==frames,'video clock')
                i=start+frames
                if i in {20, 94, 142, 148, 630, 1010, 1116, 1484, 1695}:
                    delta=ImageStat.Stat(ImageChops.difference(item.to_image(),old.frame(raw,i))).mean
                    check(max(delta)<7,(i,delta))
                    rgb[i]=[round(x,2) for x in delta]
                frames+=1
            else:
                check(item.pts*item.time_base*48000==samples and item.format.name=='fltp' and len(item.planes)==2,'audio clock')
                local=max(abs(x) for plane in item.planes for x in memoryview(plane).cast('f')[:item.samples])
                peak=max(peak,local)
                quiet+=int(local<.0001)
                samples+=item.samples
    check(frames==count and mix.SIZE<=samples<mix.SIZE+1024 and .02<peak<1 and quiet<40,(frames,samples,peak,quiet))
    details = dict(raw=report['raw'], sha256=digest(target), start=start, frames=frames, seconds=frames/60,
                   samples=samples, pcm_samples=mix.SIZE, peak_db=round(20*math.log10(peak),3), rgb_mae=rgb)
    (folder/'verified.json').write_text(json.dumps(details,indent=2),encoding='utf8')
    print('Decoded',target,details,flush=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task',choices=['prepare', 'capture', 'evidence', 'movie'])
    parser.add_argument('path',type=Path,nargs='?')
    parser.add_argument('raw',nargs='?')
    opts=parser.parse_args()
    capture=prepare()
    if opts.task=='capture':
        capture(opts.path.absolute(),opts.raw)
    elif opts.task=='evidence':
        evidence(opts.path.absolute())
    elif opts.task=='movie':
        movie(opts.path.absolute())
