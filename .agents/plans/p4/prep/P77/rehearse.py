"""Read frozen upstream drivers; compile each against the same isolated P74 runtime."""
import csv
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP, PLANS = HERE.parent, HERE.parents[2]
WORK = PLANS.parent / 'tmp/p4-prep-p77'
PIN = '4bc4904a07df0f29fe99d92048d0040ada0b80965ccbf9e54763e15301bf1048'
TOOLS = '2a05eabeaaa67257766c307cecb1ae370572e0cc92c7623d632e0e1c829844bb'


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs():
    index = HERE / 'inputs.sha256'
    need(sha(index) == TOOLS, 'driver list changed')
    files = []
    for row in index.read_text('utf8').splitlines():
        pin, name = row.split('  ', 1)
        path = PLANS / name
        need(path.resolve(strict=True) == path and sha(path) == pin, 'driver drift: ' + name)
        files.append(path)
    return files


def load(name):
    spec = importlib.util.spec_from_file_location(name, PREP / name / 'run.py')
    driver = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(driver)
    return driver


DRIVERS = inputs()
sys.path.insert(0, str(PREP / 'P20'))
import projects
import release

s, n, u = map(load, ('P37', 'P58', 'P59'))


def inspect(src):
    index = src.parent / 'candidate.sha256'
    need(src.is_relative_to(PLANS.parent / 'tmp') and src.name == 'Project' and
         src.resolve(strict=True) == src and index.resolve(strict=True) == index, 'local Project required')
    need(sha(index) == PIN, 'wrong P74 candidate')
    report, files = projects.inspect(src, PIN)
    need(report['ok'] and not report['notes'] and release.manifest(files) == index.read_bytes(), report)
    return report


def read(path, sep=','):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, delimiter=sep))


def stage(src, folder, packet):
    need(folder.is_relative_to(WORK) and folder.resolve() == folder, 'outside private workspace')
    folder.mkdir(parents=True)
    u.stage(src, folder, PIN)
    for f in DRIVERS:
        if f.is_relative_to(PREP / packet) and f.suffix == '.cs':
            (folder / f.name).write_bytes(f.read_bytes())


def invoke(folder, name, cmd):
    env = dict(os.environ, TMP=str(folder), TEMP=str(folder), APPDATA=str(folder), LOCALAPPDATA=str(folder),
               DOTNET_CLI_HOME=str(folder), DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1')
    log = folder / (name + '.log')
    with log.open('xb') as dest:
        result = subprocess.run(cmd, cwd=folder, stdout=dest, stderr=subprocess.STDOUT, env=env, timeout=240)
    if result.returncode:
        print(log.read_text('utf8', errors='replace')[-3000:])
        result.check_returncode()


def build(folder, keyboard=True):
    sdk = Path(os.environ['ProgramFiles']) / 'dotnet'
    compiler = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor')) / 'Data/Managed/UnityEngine'
    files = sorted(p for p in folder.rglob('*.cs') if keyboard or p.name != 'UnityKeyboardAdapter.cs')
    flags = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:runner.dll']
    flags += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(engine.glob('*.dll'))]
    flags += [f'"{p}"' for p in files]
    (folder/'build.rsp').write_text('\n'.join(flags), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm':'net8.0', 'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (folder/'runner.runtimeconfig.json').write_bytes(json.dumps(cfg).encode())
    (folder/'compile.sha256').write_bytes(u.manifest(folder, files + [folder/u.TABLE]))
    invoke(folder, 'build', ['dotnet', compiler, '/noconfig', '@build.rsp'])


def saves(src, run):
    # Keep Journey's original fresh-folder check intact inside an isolated, uniquely allocated run.
    folder = run / 'p4-prep-p37/j26-controls'
    stage(src, folder, 'P37')
    for path in (s.PILOT, s.REPLAY / 'evidence/full/frames.rle.csv', s.REPLAY / 'evidence/full/journey.csv'):
        (folder / path.name).write_bytes(path.read_bytes())
    stub = s.KEYS.read_bytes().split(b'internal sealed partial class Replay')
    need(len(stub) == 2, 'keyboard stub boundary changed')
    (folder/u.SRC/'Input/UnityKeyboardAdapter.cs').write_bytes(stub[0])
    build(folder)
    invoke(folder, 'play', ['dotnet', 'runner.dll', 'p37'])
    summary = s.analyze(folder)
    for name in ('cases.csv', 'samples.zip'):
        need(sha(folder/name) == sha(s.HERE/name), 'P37 mismatch: '+name)
    return summary


def network(src, run):
    folder = run / 'P58'
    stage(src, folder, 'P58')
    for path in DRIVERS:
        if path.suffix == '.cs' and path.relative_to(PLANS).parts[2] in ('P13', 'P15', 'P16'):
            (folder/path.name).write_bytes(path.read_bytes())
    build(folder)
    invoke(folder, 'play', ['dotnet','runner.dll','all','both'])
    trace = folder/'trace.tsv'
    need(n.compare(trace, 'all', 'both') == 0, 'P58 trace diverged')
    rows = n.rows(trace)
    return dict(cases=len({(r['case'], r['host']) for r in rows}), observations=len(rows))


def cues(src, run):
    folder = run / 'P59'
    stage(src, folder, 'P59')
    (folder/'cases.json').write_bytes((u.HERE/'cases.json').read_bytes())
    u.inject(folder)
    build(folder, keyboard=False)
    for mode in ('record', 'replay'):
        dest = folder/mode
        dest.mkdir()
        invoke(dest, 'play', ['dotnet',folder/'runner.dll',mode])
        traces = u.manifest(dest, [*dest.glob('*.csv'), dest/'tapes.json'])
        (dest/'trace.sha256').write_bytes(traces)
        need(traces == (u.HERE/'Evidence/trace.sha256').read_bytes(), 'P59 '+mode+' diverged')
    u.inspect(folder, None)
    need(sha(folder/'keyframes.csv') == sha(u.HERE/'Evidence/keyframes.csv'), 'keyframe drift')
    rows = read(folder/'replay/cases.csv')
    return dict(cases=len({r['case'] for r in rows}), tapes=len(rows), ticks=sum(int(r['ticks']) for r in rows))
