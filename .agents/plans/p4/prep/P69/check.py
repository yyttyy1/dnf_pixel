"""Offline build, deterministic PCM and fixed-input replay. Requires the local J26 source copy."""
from pathlib import Path
from hashlib import sha256
from runpy import run_path
import csv, shutil, struct, subprocess, sys, tempfile, wave

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
AGENTS = HERE.parents[3]
WORK = AGENTS / 'tmp/p4-prep-p69'
RT = Path('Assets/Campaign/Runtime/Adventure')
TEMPLATE = Path('Assets/Resources/CampaignSounds/UiConfirm.wav.meta')


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def check_pcm(case):
    run_path(str(HERE/'forge.py'))['print_bank'](case)
    if digest(case/'bank.csv') != digest(HERE/'bank.csv'):
        raise ValueError('Bank drift')
    clips = set()
    for row in csv.DictReader((case/'bank.csv').read_text().splitlines()):
        name = row['id']+'.wav'
        path = case/'Wav'/name
        h = digest(path)
        if h in clips or h != row['sha256'] or h != digest(HERE/'Wav'/name):
            raise ValueError('Duplicate or changed print: '+name)
        clips.add(h)
        with wave.open(str(path)) as wav:
            n = 48*int(row['ms'])
            if wav.getparams()[:4] != (1,2,48000,n):
                raise ValueError(name)
            pcm = struct.unpack(f'<{n}h', wav.readframes(n))
            if (pcm[0] or pcm[-1] or abs(sum(pcm)/n) > 12 or
                not .07 < max(map(abs,pcm))/32767 < (.131 if name.startswith('Ui') else .301) or
                not .01 < float(row['rms']) < .08):
                raise ValueError('PCM levels: '+name)
    if len(clips) != 15:
        raise ValueError('Incomplete prints')
    print('PCM 15: reprint, distinctness, endpoints, DC, RMS and peaks pass')


def inputs(case):
    # Reuse P50's exact P23/P39 staging, including J26 manifest and source checks.
    p50 = run_path(str(PREP/'P50/check.py'))
    p50['inputs'](case)
    run_path(str(PREP/'P50/wire.py'))['apply'](case)
    run_path(str(PREP/'P56/apply.py'))['apply'](case)
    for source in [PREP/'P57/Runtime/SideKeepsakes.cs', PREP/'P48/Join/MirrorVisit.cs']:
        shutil.copyfile(source,case/RT/source.name)
    manifest = (p50['BASE']/'candidate.sha256').read_text().splitlines()
    meta = p50['BASE']/'Project'/TEMPLATE
    if digest(meta)+'  '+TEMPLATE.as_posix() not in manifest:
        raise ValueError('J26 audio importer drift')
    (case/TEMPLATE).parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(meta,case/TEMPLATE)
    files = [meta,PREP/'P50/check.py',PREP/'P50/wire.py',PREP/'P56/apply.py',
             PREP/'P57/Runtime/SideKeepsakes.cs', PREP/'P48/Join/MirrorVisit.cs',
             *sorted((PREP/'P50/Runtime').glob('*.cs*')), *sorted((PREP/'P56/Runtime').glob('*.cs'))]
    listing = ''.join(f'{digest(p)}  {p.relative_to(AGENTS).as_posix()}\n' for p in files)
    with (case/'inputs.sha256').open('ab') as f:
        f.write(listing.encode())
    return p50['G08']


def main():
    WORK.mkdir(exist_ok=True)
    if WORK.resolve() != WORK:
        raise ValueError('Private staging folder redirected')
    case = Path(tempfile.mkdtemp(dir=WORK))
    print(case,flush=True)
    check_pcm(case)
    g08 = inputs(case)
    apply = run_path(str(HERE/'wire.py'))['apply']
    installed = apply(case)
    try:
        apply(case)
    except ValueError as e:
        if 'P69 collision' not in str(e):
            raise
    else:
        raise ValueError('Duplicate install')
    for p,data in installed.items():
        if p.read_bytes()!=data:
            raise ValueError('Unexpected writes: '+str(p))
    print('Install and duplicate rejection:',len(installed),'files,',len(list((case/'Assets').rglob('*.cs'))),'C# sources')
    shutil.copyfile(HERE/'Check.cs',case/'Check.cs')
    run_path(str(g08))['compile_and_run'](case)
    record = (case/'plays.csv').read_bytes()
    subprocess.run(['dotnet','G08.dll'],cwd=case,check=True)
    if record != (case/'plays.csv').read_bytes():
        raise ValueError('Replay drift')
    outputs = ['inputs.sha256','plays.csv']
    allfiles = ['Check.cs','wire.py','forge.py','check.py','Runtime/MirrorSounds.cs','bank.csv',
                *sorted('Wav/'+p.name for p in (HERE/'Wav').glob('*.wav'))]
    evidence = ''.join(f'{digest(HERE/p)}  {p}\n' for p in allfiles)
    evidence += ''.join(f'{digest(case/p)}  {p}\n' for p in outputs)
    (case/'evidence.sha256').write_bytes(evidence.encode())
    for name in [*outputs,'evidence.sha256']:
        if '--record' in sys.argv:
            shutil.copyfile(case/name,HERE/name)
        elif digest(case/name) != digest(HERE/name):
            raise ValueError('Evidence drift: '+name)
    print('PASS',digest(case/'evidence.sha256'))


if __name__=='__main__':
    main()
