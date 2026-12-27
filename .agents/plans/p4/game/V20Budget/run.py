"""Rebuild the private, opt-in share projection from a locked V15 tree. Run at repository root."""
import argparse
import hashlib
from pathlib import Path
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
AG = HERE.parents[3]
P4 = HERE.parents[1]
PREP = P4 / 'prep'
TMP = AG / 'tmp'
WORK = TMP / 'p4-game-v20budget'
V15 = 'c2d72a244541b3c2940442ba7b98861a1067da465b8b5746fc2a1f752b3315e3'
FIX = 'b57ad87a31992f6256584e6ce7b77d715dd6a19ffda4b9534a5e99d918791253'
RT = 'Assets/Campaign/Runtime/'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def need(ok, label):
    if not ok:
        raise ValueError(label)


def once(text, before, after):
    need(text.count(before) == 1, before)
    return text.replace(before, after)


def stage(project, out, focus):
    inputs = {}

    def read(path, expected=None):
        data = path.read_bytes()
        pin = sha(data)
        need(expected is None or expected == pin, path)
        inputs[path.relative_to(AG).as_posix()] = pin
        return data

    def emit(dest, data):
        path = out / dest
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def manifest(path, pin):
        rows = read(path, pin).decode().splitlines()
        return {name: digest for digest, name in (r.split('  ', 1) for r in rows)}

    original = manifest(HERE.parent / 'V15/candidate.sha256', V15)
    files = manifest(HERE.parent / 'V15/Fix/candidate.sha256', FIX)
    need(len(files) == len(original) == 1915 and files.keys() == original.keys() and
         [k for k in files if original[k] != files[k]] == [RT + 'MirrorPairEntry.cs'], 'V15 lineage')
    need(sha((project.parent / 'candidate.sha256').read_bytes()) == FIX, 'V15/Fix required')
    need({f.relative_to(project).as_posix() for f in project.rglob('*') if f.is_file()} == files.keys(), 'tree')
    for rel, digest in files.items():
        data = (project / rel).read_bytes()
        need(sha(data) == digest, rel)
        if rel == 'Assets/Data/Campaign.json' or (rel.endswith('.cs') and rel.startswith((RT, 'Assets/Scripts/Characters/'))):
            emit(rel, data)
        if rel in ('Assets/Resources/TownV02/Mist/mist-west.bytes', 'Assets/Resources/TownV02/Mist/mist-east.bytes'):
            emit(Path(rel).name, data)

    read(HERE / 'run.py')
    read(PREP / 'P101/run.py')
    for name in ('next/J25/Echo/EchoPilot.cs', 'prep/P13/Checks/RaidPilot.cs', 'prep/P16/Checks/RaidProfiles.cs',
                 'prep/P15/Verify/ExpeditionFixture.cs', 'prep/P54/Runtime/Budget.cs', 'prep/P54/Runtime/Conversion.cs'):
        emit(name, read(P4 / name))
    emit('ExpeditionLoop.cs', read(PREP / 'P14/Validation/ExpeditionLoop.cs'))
    # Keep the existing input tapes, not the old candidate's copied rules or assertions.
    hunt = read(PREP / 'P28/Verify/SideHuntCheck.cs').decode()
    mirror = read(PREP / 'P48/Tests/Check.cs').decode()
    lamp = read(PREP / 'P46/Checks/LinkedProbe.cs').decode()
    def section(src, start, end):
        i = src.index(start)
        return src[i:src.index(end, i)]
    controls = ('using System; using System.Linq; using DnfPixel.Combat; using DnfPixel.SideHunts; '
                'using DnfPixel.MirrorHall; static partial class Check {\n' +
                section(hunt, '    static int Axis(', '    static void Journey(') +
                section(mirror, '    static MirrorInput Input(', '    static int Play(') + '}\n')
    emit('Tapes.cs', controls.encode())
    lamps = lamp[:lamp.index('        int writes=0;')]
    lamps = once(lamps, '    static void Start(bool summoner,LanternOrder order)',
                 '''    internal static LanternRun Clear(CombatConfig shared, bool summoner,LanternOrder order)
    {
        config = shared;
        Start(summoner,order);
        Battle(LanternEnding.Guarded);
        return run;
    }
    static void Start(bool summoner,LanternOrder order)''') + '    }\n}\n'
    emit('Lamps.cs', lamps.encode())
    for folder in (PREP / 'P101', HERE):
        for path in sorted(folder.rglob('*.cs')):
            data = read(path)
            if path.name == 'Replay.cs':
                text = data.decode()
                text = once(text, 'File.WriteAllText("vectors.tsv"', 'V15Checks();\n        File.WriteAllText("vectors.tsv"')
                if focus:
                    text = text[:text.index('        foreach (var (suite,')] + text[text.index('        V15Checks();'):]
                data = text.encode()
            emit(folder.name + '/' + path.relative_to(folder).as_posix(), data)
    return ''.join(f'{inputs[k]}  {k}\n' for k in sorted(inputs)).encode()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=TMP / 'p4-game-v15/Fix/Project')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--write', action='store_true', help='refresh reviewed evidence')
    mode.add_argument('--focus', action='store_true', help='only run new cases without recording evidence')
    args = parser.parse_args()
    need(WORK.resolve() == WORK, 'private directory required')
    WORK.mkdir(exist_ok=True)
    out = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(out, flush=True)
    evidence = {'inputs.sha256': stage(args.project.resolve(strict=True), out, args.focus)}
    if not args.write and not args.focus:
        need(evidence['inputs.sha256'] == (HERE / 'inputs.sha256').read_bytes(), 'inputs changed')
    runpy.run_path(str(PREP / 'P101/run.py'))['build'](out)
    if args.focus:
        raise SystemExit(0)
    for name in ('vectors.tsv', 'live.tsv'):
        evidence[name] = (out / name).read_bytes()
    need(sha(evidence['vectors.tsv']) == 'ec5a4d069766cf9eb65f31c585c97f94c76fe974ef9aec5670f2594f95f9d6e8',
         'P101 parity')
    need(len(evidence['live.tsv'].splitlines()) == 139, 'incomplete V15 evidence')
    for name, data in evidence.items():
        if args.write:
            (HERE / name).write_bytes(data)
        need((HERE / name).read_bytes() == data, name)
        print(name, len(data.splitlines()), sha(data))
