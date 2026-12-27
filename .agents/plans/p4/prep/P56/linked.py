"""Optional compile of the real P48 Visit and a smoke replay of all three route controllers."""
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
from verify import ADVENTURE, HERE, J43, SRC, WORK, apply, pin


def main():
    pin()
    sys.path.insert(0, str(J43))
    import merge
    WORK.mkdir(exist_ok=True)
    merge.require(WORK.resolve()==WORK, 'redirect')
    merge.SRC, merge.WORK = SRC, WORK
    case = Path(tempfile.mkdtemp(prefix='linked-', dir=WORK))
    project = case/'Project'
    print(case, flush=True)
    def copy(key, source, target):
        data = source.read_bytes()
        merge.require(merge.digest(data)==key, str(source))
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_bytes(data)
    for key, sha in merge.index((SRC.parent/'candidate.sha256').read_bytes()).items():
        if key.startswith('Assets/Campaign/Runtime/') and key.endswith('.cs'):
            copy(sha, SRC/key, project/key)
    apply(project)
    folder = project/ADVENTURE
    sources = [folder/'FerryContract.cs',folder/'FerryRoutes.cs']
    current = {}
    for key, old in merge.index((HERE/'linked.sha256').read_bytes()).items():
        path = HERE.parent/key
        current[key] = merge.sha(path)
        if current[key] != old:
            print('New peer revision:', key, current[key])
        target = (folder if path.suffix=='.cs' else case)/path.name
        copy(current[key], path, target)
        if path.suffix=='.cs' and path.stem not in ('MirrorVisit','SideKeepsakes'):
            sources.append(target)
    (case/'linked.sha256').write_bytes(merge.manifest(current))
    merge.compile_campaign(project)
    merge.put(case/'Linked.cs',merge.text(HERE/'Linked.cs.in'))
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    flags = ['/nologo','/nostdlib+','/utf8output','/langversion:9','/target:exe','/out:Link.dll','Linked.cs']
    flags += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))] + [f'"{p}"' for p in sources]
    (case/'link.rsp').write_bytes('\n'.join(flags).encode('utf-8-sig'))
    merge.put(case/'Link.runtimeconfig.json',json.dumps({'runtimeOptions':{'tfm':'net8.0',
              'framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}))
    merge.run(case,'dotnet',csc,'/noconfig','@link.rsp')
    merge.run(case,'dotnet','Link.dll')


if __name__ == '__main__':
    main()
