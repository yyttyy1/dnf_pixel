"""Offline C# compile of the complete overlay plus a battle replay using an inert draw sink."""
from subprocess import check_output, run
from pathlib import Path
from prepare import HERE, RUNTIME, options, assemble
import hashlib
import json
from PIL import Image


def fixtures(work):
    # Non-art fixtures have odd-sized cells, distinct pivots and clips crossing row boundaries.
    bindings = {
        'mine': ['EnemyAttack mine_cart source', 'EnemyAttack mine_ore source', 'EnemyAttack mine_ore target',
                 'EnemyAttack mine_hammer target', 'EnemyAttack mine_vent source', 'WallStunned mine.pin point',
                 'WallStunned mine.recoil source'],
        'rift': ['MpDrained rift_ebb|rift_flood|rift_reflux point', 'EnemyAttack rift_hammer source',
                 'EnemyAttack rift_flash source', 'Interrupted rift_rebound point'],
        'court': [f'{kind} court_{move} {anchor}' for kind in ['EnemyWarning', 'EnemyAttack']
                  for move in ['glint', 'script', 'arc', 'drain', 'seal']
                  for anchor in ['point' if kind == 'EnemyAttack' and move in ('glint', 'drain') else 'source']] +
                 ['EnemyAttack court_echo point', 'Interrupted court_script source', 'CourtCoreOpen  source']
    }
    for key, values in bindings.items():
        path = work / 'overlay/Assets/Resources/P4/chapterfx' / key
        if path.with_suffix('.png').is_file():
            sheet = json.loads(path.with_name(key + '-clips.json').read_text(encoding='utf-8-sig'))
            with Image.open(path.with_suffix('.png')) as im:
                w, h = sheet['frameWidth'], sheet['frameHeight']
                assert im.mode == 'RGBA' and max(im.size) <= 4096
                assert im.width == w * sheet['columns'] and im.height % h == 0
                cells = im.height // h * sheet['columns']
                assert all(c['start'] + c['count'] <= cells for c in sheet['clips'])
                rows = im.height // h
                alpha = im.getchannel('A')
                assert alpha.getextrema() == (0, 255)
                for clip in sheet['clips']:
                    for n in range(clip['start'], clip['start'] + clip['count']):
                        x, y = n % sheet['columns'] * w, n // sheet['columns'] * h
                        assert alpha.crop((x, y, x+w, y+h)).getbbox(), (key, clip['id'], n)
            print(key, 'art', len(sheet['clips']), sum(c['count'] for c in sheet['clips']), flush=True)
        else:
            sheet = dict(frameWidth=11, frameHeight=17, columns=5, clips=[])
            for i, binding in enumerate(values):
                event, detail, anchor = binding.split(' ')
                sheet['clips'].append(dict(id=key + str(i), start=i*9, count=9, fps=20, pivotX=3,
                                           pivotY=15, event=event, detail=detail, anchor=anchor))
            rows = (len(values)*9 + 4)//5
        actual = [' '.join((c['event'], c['detail'], c['anchor'])) for c in sheet['clips']]
        assert sorted(actual) == sorted(values), (key, set(actual) ^ set(values))
        (work / f'{key}.json').write_text(json.dumps(dict(sheet, rows=rows)), encoding='utf-8')


def compiler():
    sdk = check_output(['dotnet', '--list-sdks'], text=True).splitlines()
    version, location = [line for line in sdk if line.startswith('8.')][-1].split(' [')
    root = Path(location.rstrip(']'))
    dll = root / version / 'Roslyn/bincore/csc.dll'
    refs = sorted((root.parent / 'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))[-1]
    return ['dotnet', dll, '/nologo', '/utf8output', '/nostdlib'], refs


def campaign(project, work, cli):
    # Only borrow compiler defines/references. No outputs, analyzers or generated files in the baseline.
    bee = sorted(project.glob('Library/Bee/artifacts/*P.dag/DnfPixel.Campaign.rsp'))[-1]
    settings = []
    for line in bee.read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('-r:'):
            dll = project / line[3:].strip('"')
            if not dll.is_file():
                raise FileNotFoundError(dll)
            settings.append(f'/r:"{dll}"')
        elif line.startswith('-define:'):
            settings.append(line)
    sources = sorted((project / RUNTIME).rglob('*.cs'))
    overrides = {f.relative_to(work / 'overlay'): f for f in (work / 'overlay' / RUNTIME).rglob('*.cs')}
    resolved = [overrides.pop(f.relative_to(project), f) for f in sources] + list(overrides.values())
    fingerprint = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in resolved + [project / 'Assets/Data/Campaign.json']}
    (work / 'input.json').write_text(json.dumps(fingerprint, indent=2), encoding='utf-8')
    rsp = settings + [f'"{s}"' for s in resolved]
    (work / 'standalone.rsp').write_text('\n'.join(rsp), encoding='utf-8')
    run([*cli, '/target:library', '/langversion:9', '/nowarn:0169,0649,0282,1701,1702',
         '/out:DnfPixel.Campaign.dll', '@standalone.rsp'], cwd=work, check=True)
    print(f'Win64 managed references: all {len(resolved)} campaign sources compiled', flush=True)


def replay(project, work, cli, refs):
    base = project / RUNTIME
    src = [*sorted((base / 'Combat').glob('*.cs')), base / 'World/WorldDefinition.cs',
           base / 'Features/boss1/GateBellFight.cs', work / 'overlay' / RUNTIME / 'Features/chapterfx/ChapterSkillFx.cs',
           *sorted((HERE / 'checks').glob('*.cs'))]
    args = [f'/r:"{p}"' for p in refs.glob('*.dll')] + [f'"{p}"' for p in src]
    (work / 'replay.rsp').write_text('\n'.join(args), encoding='utf-8')
    run([*cli, '/target:exe', '/nowarn:0649', '/out:Replay.dll', '@replay.rsp'], cwd=work, check=True)
    (work / 'Replay.runtimeconfig.json').write_text(json.dumps({'runtimeOptions': {'tfm': 'net8.0',
        'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}), encoding='utf-8')
    run(['dotnet', 'Replay.dll', project / 'Assets/Data/Campaign.json'], cwd=work, check=True)


if __name__ == '__main__':
    args = options()
    project = args.project.resolve()
    work = assemble(project, args.art)
    cli, refs = compiler()
    campaign(project, work, cli)
    fixtures(work)
    replay(project, work, cli, refs)
