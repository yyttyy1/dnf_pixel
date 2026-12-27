"""Replay P07 on the frozen J26 battle simulation, using its three real PNG and clip pairs."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
from compose import WORK, PREP, RT, files, read, store, require, digest, run, module


def replay(home, pin):
    project = home/'Project'
    index = home/'candidate.sha256'
    require(digest(index) == pin, index)
    candidate = read(index)
    work = Path(tempfile.mkdtemp(prefix='replay-', dir=home))
    print(work, flush=True)
    sys.path.insert(0, str(PREP/'P07'))
    checks = module(PREP/'P07/verify.py')
    art = Path('Assets/Resources/P4/chapterfx')
    needed = [art/(k+s) for k in ['mine','rift','court'] for s in ['.png','-clips.json']]
    for rel in needed:
        require(digest(project/rel) == candidate[rel.as_posix()], rel)
        (work/'overlay'/rel.parent).mkdir(exist_ok=True, parents=True)
        shutil.copyfile(project/rel, work/'overlay'/rel)
    checks.fixtures(work)
    base = project / RT
    sources = [*sorted((base / 'Combat').glob('*.cs')), base / 'World/WorldDefinition.cs',
               base / 'Features/boss1/GateBellFight.cs', base / 'Features/chapterfx/ChapterSkillFx.cs',
               base / 'Features/hero/BattleHeroPose.cs', *sorted((base / 'Features/j52').glob('*.cs'))]
    config = project/'Assets/Data/Campaign.json'
    selected = {s.relative_to(project).as_posix(): digest(s) for s in [*sources, config, *(project/r for r in needed)]}
    require(all(candidate[k] == h for k,h in selected.items()), 'J26 source drift')
    store(work/'inputs.sha256', selected)
    sources.extend(sorted((PREP/'P07/checks').glob('*.cs')))
    cli, refs = checks.compiler()
    flags = [f'/r:"{p}"' for p in refs.glob('*.dll')] + [f'"{p}"' for p in sources]
    (work/'replay.rsp').write_text('\n'.join(flags), encoding='utf-8')
    run(work,*cli,'/target:exe','/nowarn:0649','/out:Replay.dll','@replay.rsp')
    (work/'Replay.runtimeconfig.json').write_text(json.dumps({'runtimeOptions': {'tfm': 'net8.0',
        'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}), encoding='utf-8')
    run(work,'dotnet','Replay.dll',config)
    require(files(project) == candidate, 'J26 drift')


if __name__ == '__main__':
    replay(WORK, 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e')
