"""Rebuild and validate the isolated overlay against the pinned J16 player references."""
import json
import os
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageOps

sys.dont_write_bytecode = True
import pack
from pack import require

DATA = Path('D:/Unity/2022.3.62f3/Editor/Data')
MONO = DATA / 'MonoBleedingEdge'
SCRIPT = pack.RUNTIME / 'Features/j49/LayeredHeroSprites.cs'


def compile_and_replay(folder):
    build = folder / 'checks'
    build.mkdir()

    def run(*args):
        env = dict(os.environ, TEMP=str(build), TMP=str(build))
        p = subprocess.run(args, cwd=build, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=50)
        with (build / 'result.log').open('ab') as log:
            log.write(p.stdout)
        print(p.stdout.decode('utf8', errors='replace').lstrip('\ufeff'), end='', flush=True)
        p.check_returncode()

    files = pack.pinned()
    for name in files:
        if name.startswith(pack.RUNTIME.as_posix() + '/') and name.endswith('.cs'):
            dest = build / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(pack.read_base(files, name))
    sources = sorted((build / pack.RUNTIME).rglob('*.cs'))
    require(len(sources) == 152, 'J16 source count changed')
    rsp, = (pack.PROJECT / 'Library/Bee/artifacts').glob('*P.dag/DnfPixel.Campaign.rsp')
    refs = [line.replace('"Library/', f'"{pack.PROJECT.as_posix()}/Library/')
            for line in rsp.read_text(encoding='utf-8-sig').splitlines() if line.startswith(('-r:', '-define:'))]
    args = ['-nologo', '-nostdlib+', '-target:library', '-langversion:9.0', '-nowarn:0649,0414',
            '-out:DnfPixel.Campaign.dll', *refs, *(f'"{p.as_posix()}"' for p in sources + [folder / SCRIPT])]
    (build / 'compile.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    run(DATA / 'NetCoreRuntime/dotnet.exe', DATA / 'DotNetSdkRoslyn/csc.dll', '-noconfig', '@compile.rsp')
    print('PASS J16 + J49 Campaign: 152 pinned sources + 1, Unity player assemblies', flush=True)
    mono = MONO / 'bin/mono.exe'
    run(mono, MONO / 'lib/mono/4.5/csc.exe', '/nologo', '/langversion:7.3', '/r:System.Web.Extensions.dll',
        '/out:Replay.exe', pack.HERE / 'Replay.cs', folder / SCRIPT)
    run(mono, 'Replay.exe', folder / pack.FOLDER)


def compare(folder, actor, root):
    dest = folder / pack.FOLDER / actor
    index = json.loads((dest / 'index.json').read_bytes())
    pages = []
    for i, shape in enumerate(index['pages']):
        png = dest / f'page{i}.png'
        with Image.open(png) as im:
            require(im.size == (shape['w'], shape['h']) and max(im.size) <= 2048, png)
            pages.append(im.convert('RGBA'))
        meta = Path(str(png) + '.meta').read_bytes()
        for key in [b'enableMipMap: 0', b'filterMode: 0', b'nPOTScale: 0', b'textureCompression: 0']:
            require(key in meta, key)
    frames = {(r['clip'], r['frame'], r['side']): r for r in index['frames']}
    sword = actor == 'swordsman'
    raw = json.loads((root / 'index.json').read_bytes())['frames']
    if not sword:
        raw.extend(json.loads((root / 'bridge.json').read_bytes())['frames'])
    require(len(raw) == len(frames) == (37 if sword else 216), 'Unexpected pose count')
    count = 0
    for row in raw:
        if sword:
            clip = 'idle' if row['id'] == 'i00' else 'X'
            frame = 0 if clip == 'idle' else sum(r['id'].startswith('x') and r['ms'] < row['ms'] for r in raw)
            pose = frames[clip, frame, 0]
        else:
            pose = frames[row['action'], int(row['id'].split('/')[-1]), row['side']]
        originals = {}

        def draw_raw(out, name):
            if name not in originals:
                with Image.open(root / name) as im:
                    originals[name] = im.convert('RGBA')
            out.alpha_composite(originals[name])

        def draw_cell(out, n, flip):
            if n == -1:
                return
            require(1 <= n <= len(index['cells']), n)
            cell = index['cells'][n-1]
            page = pages[cell['page']]
            x, bottom = cell['x'], page.height - cell['y']
            image = page.crop((x, bottom-cell['h'], x+cell['w'], bottom))
            left = 128 + cell['dx']
            if flip:
                image = ImageOps.mirror(image)
                left = 128 - cell['dx'] - image.width
            out.alpha_composite(image, (left, 180 - cell['dy'] - image.height))

        for s, sleeve in enumerate(index['sleeves']):
            for w, visual in enumerate(index['weapons']):
                paths = [row['body']]
                if sword:
                    paths.extend(row['sleeves'][sleeve][k] for k in ('back', 'front'))
                paths.insert(0 if row.get('weaponBehind') else len(paths) - int(sword), row['weapons'][visual]['image'])
                paths.append(row['hands'])
                expected = Image.new('RGBA', (256, 192))
                for name in paths:
                    draw_raw(expected, name)
                ids = [pose['body'], pose['back'][s], pose['front'][s], pose['hands']]
                ids.insert(0 if pose['behind'] else 2, pose['weapon'][w])
                for flip in ([False, True] if sword else [False]):
                    actual = Image.new('RGBA', expected.size)
                    for cell in ids:
                        draw_cell(actual, cell, flip)
                    ref = ImageOps.mirror(expected) if flip else expected
                    require(ref.tobytes() == actual.tobytes(), (row['id'], visual, sleeve, flip))
                    count += 1
    print(f'PASS {actor}: {count} exact RGBA composites', flush=True)


if __name__ == '__main__':
    folder = pack.scratch()
    roots = {actor: pack.NEXT / job for actor, job in pack.CLASSES.items()}
    pack.pack(folder, roots)
    for actor, root in roots.items():
        compare(folder, actor, root)
    compile_and_replay(folder)
