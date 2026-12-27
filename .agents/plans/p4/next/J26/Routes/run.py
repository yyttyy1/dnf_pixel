"""Offline J26 sword runs. The original is read-only; copy all compiler inputs before use."""
import argparse
import csv
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
PACK = HERE.parents[1]
TMP = HERE.parents[4] / 'tmp'
OUT = TMP / 'p4-j26-routes'
ROOT = TMP / 'p4-j26/Project'
INDEX = ROOT.parent / 'candidate.sha256'
PIN = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
J25 = run_path(str(PACK/'J25/Replay/run.py'))
manifest, digest, run = (J25[k] for k in ('manifest','digest','run'))
J16 = run_path(str(PACK/'J16/Checks/run.py'))
require, fingerprint = (J16[k] for k in ('require','fingerprint'))


def rows(file):
    with file.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def stage(folder):
    # Use J16/J17's pinned pilots and operations, never old profile/level data.
    # The four original fixtures also live in the repository, so no J07 temp tree is needed.
    source = PACK.parents[1]/'m4'
    def read(f):
        return f.read_text(encoding='utf-8-sig')
    def extract(s, begin, end):
        start=s.index(begin)
        return s[start:s.index(end,start)]
    plans=json.loads((source/'journey/report.json').read_bytes())
    builds=[{k:r[k] for k in ('template','preset','operations')} for r in plans['runs']]
    baseline=[r for r in rows(PACK/'J25/Replay/evidence/journey.csv') if r['route']=='swordsman-standard']
    require(len(baseline)==36 and len(builds)==3, 'fixture count')
    plan=dict(builds=builds,keys=[r['added'] for r in baseline],levels=[int(r['level']) for r in baseline],
              xp=[int(r['xp']) for r in baseline])
    (folder/'plans.json').write_bytes(json.dumps(plan,indent=2).encode())
    pilot=read(source/'battle-join/BattlePilot.cs')
    trial=read(source/'trial-gate/TrialInputs.cs.in').replace('// INPUTS',extract(
        read(source/'solo-trial/TrialChecks.cs'),'        static CombatCommand X()','        static string Replay('))
    keyboard=extract(read(PACK/'J25/Replay/Replay.cs'),'namespace DnfPixel.Input','internal sealed partial class Replay')
    prepare=extract(read(PACK/'J16/Checks/Check.cs'),'        void Prepare(string node','        int ContinueRoute()')
    matrix=read(PACK/'J17/Matrix.cs')
    for anchor, replacement in [
        ('partial class M4Game','partial class Route'),('new M4Game {','new Route {'),
        ('P.level == 90','P.level == 50'),('        void Repair()',prepare+'        void Repair()'),
        ('if (boss) TraceStart();','Begin(); if (boss) TraceStart();'),
        ('var c = BattlePilot.Next(b, tick++);','var c = tape==null ? BattlePilot.Next(b,tick) : default; ++tick;'),
        ('            Press();\n            ++rooms;', '            End(); Press();\n            ++rooms;'),
    ]:
        require(matrix.count(anchor)==1,anchor)
        matrix=matrix.replace(anchor,replacement)
    for name,text in [('Matrix.cs',matrix),('TrialInputs.cs',trial),('Pilot.cs',pilot),
                      ('Keys.cs','using System;\nusing System.Collections.Generic;\nusing static DnfPixel.Input.InputKey;\n'+keyboard)]:
        (folder/name).write_bytes(text.encode())
    shutil.copyfile(HERE/'Routes.cs',folder/'Routes.cs')


def compile_rules(folder):
    sdk=Path(os.environ['ProgramFiles'])/'dotnet'
    compiler=max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs=max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    engine=Path(os.environ.get('UNITY_EDITOR_DIR','D:/Unity/2022.3.62f3/Editor'))/'Data/Managed/UnityEngine'
    compiled=sorted(f for f in folder.rglob('*.cs') if f.name!='UnityKeyboardAdapter.cs')
    inputs=compiled+[folder/'plans.json',folder/'Assets/Data/Campaign.json']
    hashes=manifest(folder,inputs)
    (folder/'inputs.sha256').write_bytes(hashes)
    flags=['/nologo','/nostdlib+','/nowarn:0649,0414','/langversion:9','/target:exe','/out:Routes.dll']
    flags += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))+sorted(engine.glob('*.dll'))]
    flags += [f'"{p}"' for p in compiled]
    (folder/'build.rsp').write_text('\n'.join(flags),encoding='utf-8-sig')
    config={'runtimeOptions':{'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (folder/'Routes.runtimeconfig.json').write_bytes(json.dumps(config).encode())
    print('Compiling',len(compiled)-5,'candidate sources + 5 fixtures',digest(hashes),flush=True)
    run(folder,'build',[compiler,'/noconfig','@build.rsp'],folder)
    for step in ['record','play']:
        (folder/step).mkdir()
        print(step,flush=True)
        run(folder,step,[folder/'Routes.dll',step],folder/step)
    require(hashes==manifest(folder,inputs),'compiler inputs changed')


def main(pin):
    before=INDEX.read_bytes()
    require(digest(before)==pin and ROOT.resolve()==ROOT and OUT.resolve()==OUT,'wrong version or directory')
    OUT.mkdir(exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix='run-',dir=OUT))
    print(folder,pin,flush=True)
    require(fingerprint(ROOT)==before,'original changed')
    (folder/'source.sha256').write_bytes(before)
    for line in before.decode().splitlines():
        h,key=line.split('  ',1)
        if key=='Assets/Data/Campaign.json' or (key.startswith(('Assets/Campaign/Runtime/','Assets/Scripts/Characters/'))
                and key.endswith('.cs') and not key.endswith('/UnityKeyboardAdapter.cs')):
            f=folder/key
            f.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/key,f)
            require(digest(f.read_bytes())==h,key)
    stage(folder)
    try:
        compile_rules(folder)
    finally:
        after=fingerprint(ROOT)
        (folder/'after.sha256').write_bytes(after)
        require(before==after==INDEX.read_bytes(),'candidate changed during replay')
    proof=manifest(folder/'record',(folder/'record'/name for name in OUTPUTS))
    require(proof==manifest(folder/'play',(folder/'play'/name for name in OUTPUTS)),'different replay outputs')
    (folder/'outputs.sha256').write_bytes(proof)
    print('record/play match',digest(proof),flush=True)


OUTPUTS='results.csv ledger.csv signals.csv fights.csv trials.csv keys.bin'.split()
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pin',default=PIN)
    main(parser.parse_args().pin)
