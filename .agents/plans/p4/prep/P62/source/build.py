"""Stage pinned upstream files in P62 scratch; never run a J39 entry against its own output."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from motion import AG, OUT, REF, TMP, pose


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage():
    inputs = {}

    def checked(path, expected, dest=None):
        if sha(path) != expected:
            raise ValueError(f'P62 input changed: {path}')
        inputs[path.relative_to(AG).as_posix()] = expected
        if dest is not None:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dest)
            assert sha(dest) == expected
        return path

    j26 = AG / 'tmp/p4-j26'
    j39 = AG / 'plans/p4/next/J39'
    npc = AG / 'art/production-v1/npc-v01'
    anchor = checked(j26 / 'candidate.sha256', 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e')
    candidate = {p: h for h, p in (line.split('  ', 1) for line in anchor.read_text('utf8').splitlines())}
    upstream = json.loads(checked(j39 / 'sha256.json', '1ec8141e050260add495513e40869dec556563ca77b23a2270f71b7e0989974e').read_text('utf8'))['outputs']
    selected = json.loads(checked(npc / 'sha256.json', '9e16c6f213fe9df6d4a490b903a7bcebae17f92a76450b854df76ee0d07cec70').read_text('utf8'))
    for name in ['source/layers/06A.ora', 'sprites/06A.png', 'sprites/06B.png']:
        checked(npc / name, selected[name], REF / name)
    for name in ['prepare.py', 'export.py', 'blender_j39.py']:
        checked(j39 / 'source' / name, upstream['source/' + name], TMP / 'rig' / name)
    checked(j39 / 'timing/06B.json', upstream['timing/06B.json'], TMP / '06B.json')
    for key in ['Resources/P4/idle/06B.png', 'Resources/TownV02/town_base.bytes',
                'Campaign/Runtime/Features/residents/ResidentStreet.cs',
                'Campaign/Runtime/Features/residents/ResidentStories.cs']:
        checked(j26 / 'Project/Assets' / key, candidate['Assets/' + key], TMP / Path(key).name)
    assert sha(TMP / '06B.png') == upstream['atlas/06B.png']
    return inputs


def polish(tag, f, parts, info):
    from PIL import Image, ImageDraw
    layer = Image.new('RGBA', (64, 64))
    draw = ImageDraw.Draw(layer)
    dx, dy = pose(tag, f)['head'][:2]
    if f == 9:
        for a, b in [(29, 33), (38, 41)]:
            draw.rectangle((a + dx, 25 + dy, b + dx, 28 + dy), fill='#ffb679')
            draw.line((a + dx, 26 + dy, b + dx, 26 + dy), fill='#211b31')
    if 12 <= f <= 15:
        # Pick a paired steel facet in the moving blade, never the outline or air.
        grip = info['sockets']['grip']
        y = round(grip[1]) - 14 - (f - 12) * 3
        steel = parts['sword']
        for x in range(46, 56):
            if steel.getpixel((x, y))[:3] == (184, 210, 216) and steel.getpixel((x, y - 1))[3]:
                draw.line((x, y - 1, x, y), fill='#f1ffff')
                break
    return layer


def build():
    stage()
    rig = TMP / 'rig'
    shutil.copyfile(OUT / 'source/motion.py', rig / 'motion.py')
    blender = os.environ.get('P62_BLENDER', AG / 'tmp/p4-j39/tools/blender-5.2.6-windows-x64/blender.exe')
    subprocess.run([sys.executable, '-B', rig / 'prepare.py', '06A'], cwd=TMP, check=True)
    subprocess.run([blender, '--background', '--factory-startup', '--threads', '2', '--python-exit-code', '1',
                    '--python', rig / 'blender_j39.py', '--', '06A'], cwd=TMP, check=True)
    sys.path.insert(0, str(rig))
    import export
    for folder in ('layers', 'timing', 'atlas', 'review'):
        (OUT / folder).mkdir(exist_ok=True)
    export.polish = polish
    export.export('06A')


if __name__ == '__main__':
    build()
