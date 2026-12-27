"""C# 9 joint build, headless replays and deterministic PCM checks in a fresh private copy."""
from array import array
import contextlib
import csv
from hashlib import sha256
import io
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import wave

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[3]
J26 = AGENTS/'tmp/p4-j26'
PREP = HERE.parent
HASH = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
TEMP = AGENTS/'tmp/p4-prep-p68'
RT = Path('Assets/Campaign/Runtime')
META = Path('Assets/Resources/CampaignSounds/Bell.wav.meta')
digest = lambda p: sha256(p.read_bytes()).hexdigest()


def inputs():
    files = [J26/'candidate.sha256',J26/'compile.rsp',J26/'Project'/META]
    assert digest(files[0]) == HASH
    for pattern in ('P46/check.py','P46/apply.py','P46/Runtime/*.cs','P46/Join/*.cs','P46/Art/street.png',
                    'P46/Art/signs.png','P47/Runtime/*.cs','P47/Art/masks.png','P56/apply.py','P56/Runtime/Ferry*.cs'):
        paths = sorted(PREP.glob(pattern))
        assert paths,pattern
        files.extend(paths)
    return ''.join(f'{digest(p)}  {p.relative_to(AGENTS).as_posix()}\n' for p in files)


def audio(work, project, stage):
    runpy.run_path(str(HERE/'forge.py'))['render'](work)
    assert (work/'bank.csv').read_bytes() == (HERE/'bank.csv').read_bytes()
    clips = {}
    code = (project/RT/'Adventure/SoundBank.cs').read_text('utf8')
    with (work/'bank.csv').open(encoding='utf8') as f:
        for row in csv.DictReader(f):
            key, ms = row['id'], int(row['ms'])
            name = key+'.wav'
            p = project/stage['SFX']/name
            assert digest(p)==digest(work/'Sounds'/name)==row['sha256']
            assert f'"{key}" => ({row["rank"]}, {ms}),' in code
            with wave.open(str(p)) as wav:
                assert wav.getparams()[:5] == (1,2,48000,48*ms,'NONE')
                x = array('h',wav.readframes(48*ms))
            assert x[0]==x[-1]==0 and max(map(abs,x))<.30*32768
            assert sum(t*t for t in x)/len(x) > (32768*.018)**2
            assert abs(sum(x)/len(x)) < 8
            clips[key] = x
    assert len({x.tobytes() for x in clips.values()})==12
    print('PASS 12 distinct deterministic 48 kHz, mono, 16-bit PCM effects; DC, endpoints, peak, RMS, IDs, duration and staged hashes')
    return clips


def mix_check(work,clips):
    # Sum the actual PCM at the recorded 120 Hz cue offsets, without attenuation or voice stealing.
    mixed = {}
    with (work/'events.csv').open(encoding='utf8') as f:
        for e in csv.DictReader(f):
            if e['goal'] not in ('Guarded','Reclaimed','Uncovered'):
                continue
            scene = (e['order'],e['hero'],e['goal'])
            out = mixed.setdefault(scene,{})
            for i,v in enumerate(clips[e['cue']],int(e['frame'])*400):
                out[i] = out.get(i,0)+v
    peak = max(max(map(abs,o.values())) for o in mixed.values())/32768
    assert len(mixed)==12 and peak<.75
    print(f'PASS peak of 12 cue-only PCM sums at full gain: {peak:.4f} FS')


def check(work):
    build = runpy.run_path(str(PREP/'P46/check.py'))
    project = build['take_inputs'](work,True)
    line = digest(J26/'Project'/META)+'  '+META.as_posix()
    assert line in (J26/'candidate.sha256').read_text('utf8').splitlines()
    (project/META).parent.mkdir(parents=True,exist_ok=True)
    (project/META).write_bytes((J26/'Project'/META).read_bytes())
    for dependency in ['P56','P46']:
        runpy.run_path(str(PREP/dependency/'apply.py'))['apply'](project)
    stage = runpy.run_path(str(HERE/'apply.py'))
    paths = stage['apply'](project)
    before = [digest(p) for p in paths]
    try:
        stage['apply'](project)
        raise AssertionError('double install')
    except ValueError:
        assert before==[digest(p) for p in paths]
    clips = audio(work,project,stage)
    src = project/RT
    adv = src/'Adventure'
    opts = [l for l in (J26/'compile.rsp').read_text('utf-8-sig').splitlines() if not l.startswith('"')]
    all_cs = sorted(src.rglob('*.cs'))
    build['compile_cs'](work,opts,all_cs)
    print(f'PASS J26 + P56 + P46 + P47 + P68, {len(all_cs)} C# 9 sources, {len(paths)} staged paths; duplicate refused')
    files = sorted((src/'Combat').glob('*.cs'))
    files += [src/file for file in ('World/WorldDefinition.cs','Features/j52/SummonPose.cs','Features/j52/SignalTable.cs',
        'Features/boss1/GateBellFight.cs','Features/hero/BattleHeroPose.cs','Input/InputKey.cs',
        'Input/InputActionCatalog.cs','Input/ActionInputBuffer.cs','Progression/SaveJson.cs')]
    files += [adv/(name+'.cs') for name in ('CampaignPreferences','CampaignMixer','SoundBank','CampaignSounds',
        'LanternContract','LanternRoute','LanternRun','LanternDuel','LanternActions','LanternMasks',
        'LanternCues','LanternGuide','LanternAudio')]
    files += sorted((HERE/'Checks').glob('*.cs'))
    ref = build['REF']
    flags = ['-nologo','-nostdlib+','-langversion:9.0','-target:exe','-nowarn:0649,0414','-out:Probe.dll']
    flags += [f'-r:"{p.as_posix()}"' for p in sorted(ref.glob('*.dll'))]
    build['compile_cs'](work,flags,files)
    (work/'Probe.runtimeconfig.json').write_text('{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}',encoding='utf8')
    result = subprocess.run(['dotnet','Probe.dll',project/'Assets/Data/Campaign.json'],cwd=work,stdout=subprocess.PIPE,check=True)
    print('\n'.join(result.stdout.decode('utf8').splitlines()))
    mix_check(work,clips)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    pins = inputs()
    record = '--record' in sys.argv
    if not record:
        assert pins==(HERE/'inputs.sha256').read_text('utf8'),'Input changed'
    TEMP.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=TEMP,prefix='check-'))
    with contextlib.redirect_stdout(io.StringIO()) as log:
        check(work)
    assert pins==inputs(),'Inputs changed during check'
    (work/'results.txt').write_text(log.getvalue(),encoding='utf8',newline='\n')
    (work/'inputs.sha256').write_text(pins,encoding='utf8',newline='\n')
    for name in ('inputs.sha256','results.txt','events.csv'):
        if record:
            (HERE/name).write_text((work/name).read_text('utf8'),encoding='utf8',newline='\n')
        else:
            assert (HERE/name).read_text('utf8')==(work/name).read_text('utf8'),name
    print(log.getvalue(),end='')


if __name__ == '__main__':
    main()
