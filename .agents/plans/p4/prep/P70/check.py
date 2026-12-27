"""Verify the actual P38+39+40+41 campaign, cue binding, silent retries and PCM."""
import argparse
import csv
from hashlib import sha256
import math
from pathlib import Path
from runpy import run_path
import shutil
import struct
import tempfile
import wave
from forge import render
from wire import HERE, TEMP, apply

P39 = HERE.parent/'P39'
P41 = HERE.parent/'P41'
BASE = TEMP/'p4-prep-p38/Project'
WORK = TEMP/'p4-prep-p70'
META = BASE/'Assets/Resources/CampaignSounds/Hit.wav.meta'


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def inputs(case):
    refs = {P39/'evidence.sha256':'4ed06b739aaf987de6421cf519aa1f792d50177a147a04ab23f7c01cc1cb4ba5',
            P41/'evidence.sha256':'3106e5fbb42a2c172b5171cf3cfb98ab9e352e64053eda0904ae2be903b2b684',
            META:'98e0fdb30388e74633742add3613ac6e7ad833fe0cb99aa1b88d4b67014eb1e4'}
    for f in list(refs):
        if digest(f)!=refs[f]:
            raise ValueError('Input drift: '+str(f))
    for manifest,root in [(P39/'evidence.sha256',P39),(P41/'evidence.sha256',P41),(P41/'inputs.sha256',TEMP.parent)]:
        for line in manifest.read_text('utf8').splitlines():
            h,path=line.split('  ',1)
            f=root/path
            if digest(f)!=h:
                raise ValueError('Input drift: '+path)
            refs[f]=h
    stage = run_path(str(P41/'check.py'))
    stage['stage'](case)
    for f in ['inputs.sha256','changes.sha256']:
        if digest(case/f)!=digest(P41/f):
            raise ValueError('P41 staging drift '+f)
    data=''.join(f'{v}  {f.relative_to(TEMP.parent).as_posix()}\n' for f,v in sorted(refs.items()))
    (case/'inputs.sha256').write_bytes(data.encode())
    return stage


def instrument(case):
    def hook(src, dest, patches):
        text=src.read_text('utf8')
        for a,b in patches:
            if text.count(a)!=1:
                raise ValueError('Test hook drift: '+a)
            text=text.replace(a,b)
        dest.write_bytes(text.encode())
    hook(P39/'Check.cs',case/'Assets/Orders.cs',[
        ('static void Main()', 'internal static void VerifyOrders()'),
        ('battle.OrderSignal += trace.Add;', 'battle.OrderSignal += trace.Add; Watch.Cover(battle);'),
        ('IOrderView view = b.Summon.Orders;', 'IOrderView view = b.Summon.Orders; var watch = new Watch(b,reconnect,secondPress);'),
        ('b.Tick(n switch', 'watch.Begin(true); b.Tick(n switch'),
        ('if (reconnect)\n', 'watch.End(b); if (reconnect)\n'),
        ('if (reconnect) Need(observed', 'watch.Finish(); if (reconnect) Need(observed')])
    hook(P41/'Check.cs',case/'Check.cs',[
        ('config = JsonSerializer.', 'Watch.Setup(); Check.VerifyOrders(); config = JsonSerializer.'),
        ('Need(original == Json(config)', 'Watch.Coverage(); Need(original == Json(config)'),
        ('var text=new StringBuilder();', 'var text=new StringBuilder(); var watch=new Watch(game,name,replay);'),
        ('game.Battle.SuspendSummons();','Watch.CheckExit(game);'),
        ('game.Tick(edge.Resolve(game));\n                for(int i=0;i<3;', 'watch.Begin(); game.Tick(edge.Resolve(game)); watch.End();\n                for(int i=0;i<3;'),
        ('Need(r.Hits==count', 'watch.Finish(r); Watch.Cover(game); Need(r.Hits==count')])
    shutil.copyfile(HERE/'Check.cs',case/'Assets/Watch.cs')
    shutil.copyfile(HERE/'bank.csv',case/'bank.csv')


def audio(case):
    regenerated=case.parent/'regenerated'
    render(regenerated,META)
    peaks=[]
    files=sorted((HERE/'Sounds').glob('*.wav'))
    if len(files)!=21 or len({digest(f) for f in files})!=21:
        raise ValueError('Missing or repeated samples')
    for f in [HERE/'bank.csv',*(HERE/'Sounds').iterdir()]:
        if digest(f)!=digest(regenerated/f.relative_to(HERE)):
            raise ValueError('Regenerated asset drift: '+str(f))
    with (case/'levels.csv').open('w',encoding='utf8',newline='') as out:
        rows=csv.writer(out,lineterminator='\n')
        rows.writerow(['id','ms','peak','rms_dbfs','mean'])
        for f in files:
            with wave.open(str(f),'rb') as w:
                n=w.getnframes()
                samples=struct.unpack(f'<{n}h',w.readframes(n))
            peak=max(map(abs,samples))/32768
            rms=10*math.log10(sum(x*x for x in samples)/n/32768**2)
            mean=sum(samples)/n/32768
            if not (-49 < rms < -19 and abs(mean)<.002 and samples[0]==samples[-1]==0):
                raise ValueError((f,rms,mean))
            rows.writerow([f.stem,n//48,round(peak,5),round(rms,2),round(mean,6)])
            peaks.append(peak)
    if max(peaks)*2+4*max(x for x in peaks if x<.18)>=1:
        raise ValueError('No six-voice headroom')
    print('PASS 21 distinct regenerated mono PCM16/48k clips, zero ends, six-voice peak bound',flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record',action='store_true')
    args=parser.parse_args()
    WORK.mkdir(exist_ok=True)
    if WORK.resolve()!=WORK:
        raise ValueError('Redirected work dir')
    case=Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))/'Project'
    case.mkdir()
    print(case,flush=True)
    stage=inputs(case)
    audio(case)
    changes=apply(case)
    try:
        apply(case)
    except ValueError:
        pass
    else:
        raise ValueError('Double install')
    (case/'changes.sha256').write_bytes(''.join(f'{digest(f)}  {f.relative_to(case).as_posix()}\n' for f in sorted(changes)).encode())
    instrument(case)
    run_path(str(stage['BUILD']))['compile_and_run'](case)
    stage['audit'](case)
    for pack,files in [(P39,['replay.csv']),(P41,['hits.csv','matrix.csv','edges.csv','ticks.sha256'])]:
        for name in files:
            if (pack/name).read_bytes()!=(case/name).read_bytes():
                raise ValueError('Gameplay drift: '+name)
    report=(case/'run.log').read_bytes().replace(b'\r\n',b'\n')
    report+=b'PASS P39 replay + P41 hits, matrix, edges and ticks byte-identical\n'
    (case/'results.txt').write_bytes(report)
    outputs=['inputs.sha256','changes.sha256','levels.csv','results.txt','feedback.csv']
    refs=[HERE/n for n in ['Check.cs','check.py','wire.py','forge.py','bank.csv']]
    refs.extend((HERE/'Runtime').glob('*'))
    refs.extend((HERE/'Sounds').glob('*'))
    manifest=''.join(f'{digest(f)}  {f.relative_to(HERE).as_posix()}\n' for f in sorted(refs))
    manifest+=''.join(f'{digest(case/name)}  {name}\n' for name in outputs)
    (case/'evidence.sha256').write_bytes(manifest.encode())
    for name in outputs+['evidence.sha256']:
        if args.record:
            shutil.copyfile(case/name,HERE/name)
        elif digest(case/name)!=digest(HERE/name):
            raise ValueError('Evidence drift: '+name)
    print('P70 PASS',digest(case/'evidence.sha256'))


if __name__=='__main__':
    main()
