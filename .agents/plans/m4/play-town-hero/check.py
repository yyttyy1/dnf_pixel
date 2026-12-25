"""Offline parity test. All generated traces, compiled code and installs stay in one fresh run."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image
from apply import HERE, OWN, install

ROOT = HERE.parents[3]
HERO = ROOT / '.agents/art/swordsman/2026-12-25'
OUTFIT = HERO / 'outfit-motion-v01'
MOTION = HERO / 'motion-link-v01'
TOWN = ROOT / '.agents/art/maps/dusk-town-rework-v1/production-a'
STROLL = TOWN / 'stroll-v02'
STYLES = ['base', 'sleeve', 'sword', 'both']


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def resources(manifest):
    sources = [MOTION/'controller.js', MOTION/'motion.js', OUTFIT/'manifest.json',
               STROLL/'src/game.js', TOWN/'nav-v02/nav.json']
    expected = read(STROLL/'inputs.json')
    def pinned(path):
        key, sha = path.relative_to(ROOT).as_posix(), digest(path)
        if path != MOTION/'controller.js':
            assert expected[key] == sha, key
        return sha

    controller = (MOTION/'controller.js').read_text(encoding='utf-8')
    script = (MOTION/'motion.js').read_text(encoding='utf-8')
    start, end = controller.split('/*MOTION_DATA*/null')
    assert script.startswith(start) and script.endswith(end)
    frames = json.loads(script[len(start):-len(end)])['frames']
    assert len(frames) == 296 and frames.keys() == manifest['slots'].keys() == manifest['frames'].keys()
    for key, pose in frames.items():
        cell = manifest['frames'][key]
        assert (cell['hold_ms'], cell['dx'], cell['slot']) == (pose['ms'], pose['dx'], manifest['slots'][key])
    pages = []
    for i, page in enumerate(manifest['pages']):
        for look, key in enumerate(STYLES):
            path = OUTFIT/page[key]
            with Image.open(path) as im:
                assert im.mode == 'RGBA' and im.size == (2048, 1152 if not i else 1536)
                pages.append(dict(page=i, look=look, name=key, path=path.name, width=im.width, height=im.height,
                                  bytes=path.stat().st_size, sha256=pinned(path)))
    assert len(pages) == 20 and manifest['cell'] == [256,192] and manifest['ground'] == [128,179.5]
    return dict(source=OUTFIT.relative_to(ROOT).as_posix(), frames=len(frames), looks=STYLES, pages=pages,
                cell=manifest['cell'], ground=manifest['ground'], ppu=manifest['ppu'], draw=[112,84], foot=[56,79],
                scale='7/16', sampling='Point', origin='top-left',
                provenance={path.relative_to(ROOT).as_posix():pinned(path) for path in sources})


def stage(run):
    scripts = run / 'Project/Assets/Scripts'
    adventure = scripts / 'Adventure'
    adventure.mkdir(parents=True)
    src = HERE.parent/'unity-join/Campaign.cs.in'
    shutil.copyfile(src, adventure/'Campaign.cs')

    def reject(path):
        try:
            install(path)
        except ValueError:
            return
        raise AssertionError(f'Unexpected install: {path}')

    reject(adventure)
    reject(scripts/'..'/'Scripts')
    for marker in (run/'Player', run/'Project/Library', adventure/'TownMotion.cs.meta'):
        marker.touch()
        reject(scripts)
        marker.unlink()
    target = install(scripts)
    reject(scripts)
    assert digest(target) == digest(HERE/'TownMotion.cs') and digest(src) == digest(adventure/'Campaign.cs')
    assert {p.name for p in scripts.rglob('*.cs')} == {'Campaign.cs', 'TownMotion.cs'}
    return target


def replay(run, target):
    env = dict(os.environ, TEMP=str(run), TMP=str(run), HERO_TEST_ROOT=str(run),
               HERO_CSHARP=str(target), HERO_PROBE=str(HERE/'Probe.cs'))
    with (run/'reference.tsv').open('xb') as out:
        subprocess.run(['node', HERE/'reference.cjs'], check=True, stdout=out, cwd=run, env=env)
    command = "$ErrorActionPreference='Stop'\nAdd-Type -Path @($env:HERO_CSHARP, $env:HERO_PROBE)\n[HeroProbe]::Run($env:HERO_TEST_ROOT)"
    subprocess.run(['pwsh', '-NoProfile', '-NonInteractive', '-Command', command], check=True, cwd=run, env=env)


def verify_pixels(run, manifest):
    rows = (run/'regions.tsv').read_text(encoding='utf-8-sig').splitlines()
    atlas = {}
    for row in rows:
        key, look, path, *values = row.split('\t')
        slot, page, x, y, w, h, pw, ph, bottom = map(int, values)
        assert slot == manifest['slots'][key] and page == slot//64 and path == manifest['pages'][page][look]
        assert (x,y,w,h) == (slot%8*256,slot%64//8*192,256,192)
        assert bottom >= 0 and bottom == ph - y - h and x+w <= pw
        atlas[key,look] = (x,y,x+w,y+h), (pw,ph)
    assert len(atlas) == len(rows) == 1184
    for page, paths in enumerate(manifest['pages']):
        images = {k: Image.open(OUTFIT/p) for k,p in paths.items()}
        suffix = ('-' + str(page) if page else '') + '.png'
        parts = {p for combo in manifest['combinations'].values() for p in combo}
        layers = {p: Image.open(OUTFIT/'parts'/(p+suffix)) for p in parts}
        masks = {p: Image.open(OUTFIT/'masks'/(p+suffix)) for p in parts}
        for key, slot in manifest['slots'].items():
            if slot//64 != page:
                continue
            for look, combo in manifest['combinations'].items():
                rect, size = atlas[key, look]
                assert images[look].size == size
                actual = images[look].crop(rect).tobytes()
                if look == 'base':
                    with Image.open(MOTION/'frames'/(key+'.png')) as source:
                        assert actual == source.convert('RGBA').tobytes(), key
                expected = Image.new('RGBA', (256,192))
                for part in combo:
                    expected.paste(layers[part].crop(rect), mask=masks[part].crop(rect))
                assert actual == expected.tobytes(), (key, look)
        for img in [*images.values(), *layers.values(), *masks.values()]:
            img.close()
    print('Matched 20 PNGs, 296 originals, 1184 regions and independent mask composites.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze', action='store_true', help='write the initial resource list once')
    args = parser.parse_args()
    if not __debug__ or OWN.resolve() != OWN:
        raise ValueError('Expected assertions and a private test folder')
    manifest = read(OUTFIT/'manifest.json')
    result = resources(manifest)
    OWN.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='run-', dir=OWN))
    print(run, flush=True)
    replay(run, stage(run))
    verify_pixels(run, manifest)
    listing = HERE/'resources.json'
    if args.freeze:
        with listing.open('x', encoding='utf-8', newline='\n') as out:
            out.write(json.dumps(result, indent=2) + '\n')
    assert result == read(listing)
