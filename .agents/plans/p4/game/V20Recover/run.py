"""Offline process recovery replay. Each phase starts a fresh CLR in the private run directory."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
AG = HERE.parents[3]
WORK = AG / 'tmp/p4-game-v20recover'
PREP = HERE.parents[1] / 'prep'
base = runpy.run_path(str(HERE.parent / 'V20Budget/run.py'))
need, sha = base['need'], base['sha']


def stage(project, out):
    old = base['stage'](project, out, True)
    need(sha(old) == 'c13e0e2e0e76db5834542753af0981a154ece4c973672ad213d835ee12281ab9', 'budget lineage')
    inputs = old.decode().splitlines()
    for source in [HERE/'run.py', *HERE.rglob('*.cs'), *PREP.glob('P102/Runtime/*.cs'),
                   PREP/'P103/Runtime/StoneExchange.cs']:
        data = source.read_bytes()
        inputs.append(f'{sha(data)}  {source.relative_to(AG).as_posix()}')
        if source.suffix == '.cs':
            (out / source.name).write_bytes(data)
    path = out / base['RT'] / 'Adventure/ExpeditionSession.cs'
    src = path.read_text(encoding='utf8')
    marker = '            if (!ExpeditionSettlement.CommitPair('
    path.write_text(base['once'](src, marker, '#if DEVELOPMENT_BUILD && V20_RECOVER_SAMPLES\n'
                                '            if (!StageSamplePair()) return false;\n#endif\n' + marker), encoding='utf8')
    path = path.with_name('EchoCampaign.cs')
    marker = '            var r = P.echo.Pending ?? Echo.Victory;'
    path.write_text(base['once'](path.read_text(encoding='utf8'), marker,
                                 '#if DEVELOPMENT_BUILD && V20_RECOVER_SAMPLES\n'
                                 '            if (P.echo.Pending == null && SampleRecipient != null && '
                                 '!SampleRecipient.StageEcho()) return;\n#endif\n' + marker), encoding='utf8')
    (out/'synthetic.txt').write_text('V15/Fix:synthetic-only')
    return ('\n'.join(sorted(inputs, key=lambda line: line[66:])) + '\n').encode()


def run(out):
    dotnet = Path(os.environ['ProgramFiles']) / 'dotnet'
    csc = max((dotnet / 'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((dotnet / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    unity = Path(os.environ.get('UNITY_EDITOR_DIR', 'D:/Unity/2022.3.62f3/Editor')) / 'Data/Managed/UnityEngine'
    env = dict(os.environ, TMP=str(out), TEMP=str(out), APPDATA=str(out), LOCALAPPDATA=str(out),
               DOTNET_CLI_HOME=str(out), DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1')
    def launch(*args):
        subprocess.run([dotnet/'dotnet.exe', *args], cwd=out, env=env, check=True, timeout=90)
    sources = sorted(out.rglob('*.cs'))
    args = ['/nologo', '/nostdlib+', '/langversion:9', '/nowarn:0649,0414', '/target:exe', '/main:Cold']
    args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted(unity.glob('*.dll'))]
    args += [f'"{p}"' for p in sources]
    (out/'build.rsp').write_text('\n'.join(args), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    for mode, symbols in [('Off','DEVELOPMENT_BUILD'), ('On','DEVELOPMENT_BUILD;V20_RECOVER_SAMPLES')]:
        (out/f'{mode}.runtimeconfig.json').write_text(json.dumps(cfg))
        launch(csc, '/noconfig', '@build.rsp', '/out:'+mode+'.dll', '/define:'+symbols)
    launch('Off.dll')
    phases = ['init', 'echo-win', 'echo-grant', 'echo-retry', 'echo-five', 'sides',
              'win0', 'retry0', 'ack0', 'both0', 'win1', 'retry1', 'ack1', 'both1', 'trial', 'resume', 'audit',
              'early-win', 'early-retry']
    for phase in phases:
        launch('On.dll', '--synthetic', phase)
    pids = (out/'process.tsv').read_text().splitlines()
    need([row.split()[0] for row in pids] == phases, 'phase order')
    need(len(set(row.split()[1] for row in pids)) == len(phases), 'process reuse')
    print(len(sources), 'sources;', len(phases), 'separate processes')
    return (out/'trace.tsv').read_bytes()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=AG/'tmp/p4-game-v15/Fix/Project')
    parser.add_argument('--write', action='store_true', help='refresh reviewed evidence')
    opt = parser.parse_args()
    need(WORK.resolve() == WORK, 'private directory required')
    WORK.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(folder, flush=True)
    evidence = {'inputs.sha256': stage(opt.project.resolve(), folder)}
    if not opt.write:
        need(evidence['inputs.sha256'] == (HERE/'inputs.sha256').read_bytes(), 'inputs')
    evidence['trace.tsv'] = run(folder)
    for name, data in evidence.items():
        if opt.write:
            (HERE/name).write_bytes(data)
        need((HERE/name).read_bytes() == data, name)
        print(name, len(data.splitlines()), sha(data))
