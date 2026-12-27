"""Rebuild from the signed J34 and test the installed runtime, release compile and rollback."""
import os
import runpy
import shutil
import sys
import tempfile
from pathlib import Path
from subprocess import run
from hashlib import sha256
sys.dont_write_bytecode = True
from install import HERE, P4, TMP, RT, TOWN, STYLES, apply
sys.path.insert(0, str(P4/'prep/P31'))
from isolated import digest, tree, manifest, compile_offline, local, json_bytes

WORK = TMP/'p4-ui-townswitch'
PIN = 'a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78'


def check_pref(folder, source):
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    args = ['/nologo','/nostdlib+', '/langversion:9','/target:exe','/out:Probe.dll']
    args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))]
    args += [f'"{source}"', f'"{HERE / "Probe.cs"}"']
    (folder/'test.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    (folder/'Probe.runtimeconfig.json').write_bytes(json_bytes({'runtimeOptions':{'tfm':'net8.0',
        'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}))
    env = dict(os.environ,TMP=str(folder),TEMP=str(folder),DOTNET_CLI_HOME=str(folder),DOTNET_NOLOGO='1')
    run(['dotnet',csc,'/noconfig','@test.rsp'],cwd=folder,check=True,env=env)
    run(['dotnet','Probe.dll'],cwd=folder,check=True,env=env)


def build(hub):
    WORK.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='hub-' if hub else 'sword-', dir=local(WORK)))
    print(folder, flush=True)
    base = local(TMP/'p4-j34')
    assert digest(base/'candidate.sha256') == PIN
    project = folder/'Project'
    shutil.copytree(base/'Project',project)
    assert manifest(tree(project)) == (base/'candidate.sha256').read_bytes()
    runpy.run_path(str(P4/'solo/WinSword/Entry/entry.py'))['apply'](project)
    if hub:
        sys.path.insert(0, str(HERE.parent/'Hub'))
        package = runpy.run_path(str(HERE.parent/'Hub/install.py'))
        package['install'](project,['Hub'],{'ui/Hub/Runtime/TownHub.cs':''})
    before = tree(project)
    dry = apply(project,check=True)
    assert before == tree(project) and dry == apply(project)
    actual = tree(project)
    assert len(dry)==16 and actual == {**before,**dry}
    apply(project,reverse=True)
    assert before == tree(project)
    apply(project)
    assert actual == tree(project)
    report = compile_offline(folder,project)
    check_pref(folder,project/RT/'TownStyle.cs')
    (folder/'candidate.sha256').write_bytes(manifest(actual))
    (folder/'report.json').write_bytes(json_bytes(dict(offline=report,hub=hub,changes=dry,player='NOT_RUN')))
    print('PASS',len(actual),digest(folder/'candidate.sha256'),report,flush=True)


if __name__ == '__main__':
    build('--hub' in sys.argv)
