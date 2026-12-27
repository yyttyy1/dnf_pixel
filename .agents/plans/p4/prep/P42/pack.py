"""Build the two native foot masks, their hotspot index and the V13-Map overlay."""
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
TEMP = ROOT / '.agents/tmp/p4-prep-p42'
BASE = ROOT / '.agents/tmp/p4-j26'
RUNTIME = Path('Assets/Campaign/Runtime/Adventure')
RES = Path('Assets/Resources/TownV02/Mist')
ART = HERE.parent / 'P61/Art'
MANIFEST = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'


def track(x):
    return [(320, 296), (320, 248), (x, 248), (x, 192), (x, 144), (320, 144), (320, 80)]


def make_mask(cx):
    buf = bytearray(640 * 360)
    pts = track(cx)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        left, right = sorted((x0, x1))
        top, bottom = sorted((y0, y1))
        for y in range(top - 20, bottom + 21):
            dy = max(top - y, 0, y - bottom)
            for x in range(left - 20, right + 21):
                dx = max(left - x, 0, x - right)
                if dx * dx + dy * dy <= 400:
                    buf[y * 640 + x] = 255
    return bytes(buf)


def masks():
    data = {'mapId':'mist_crossing', 'size':[640,360], 'origin':'top-left',
            'arrival':[320,248], 'facing':'north', 'radiusExclusive':32,
            'sites':{'cable':[144,192], 'reed':[496,192], 'lamp':[320,144],
                     'board':[320,80], 'quay':[320,296]},
            'paths':{'cable':track(144), 'reed':track(496)}}
    return {'mist-west.bytes':make_mask(144), 'mist-east.bytes':make_mask(496),
            'mist-hotspots.json':(json.dumps(data, indent=2)+'\n').encode()}


def verify_art(png):
    from io import BytesIO
    from PIL import Image, ImageChops
    with Image.open(BytesIO(png)) as image:
        if image.format != 'PNG' or image.size != (1920,1080) or image.mode != 'RGBA':
            raise ValueError('expected 3x3 RGBA atlas')
        tiles = [image.crop((i%3*640,i//3*360,i%3*640+640,i//3*360+360)) for i in range(9)]
        for layer in tiles:
            if layer.getbbox() is None:
                raise ValueError('blank mist layer')
        for name in ['mist-west.bytes','mist-east.bytes']:
            mask = Image.frombytes('L',(640,360),(HERE / 'Masks' / name).read_bytes())
            if ImageChops.subtract(mask,tiles[1].getchannel('A')).getbbox():
                raise ValueError(name + ': foot outside pier')
        return tiles


def wire(project, atlas=None):
    """P56 + P57 first; P43/P44 linked at compile time. Refuse pre-existing hooks."""
    project = Path(project).absolute()
    if (project.resolve(strict=True) != project or not project.is_relative_to(ROOT/'.agents/tmp') or
            project.relative_to(ROOT/'.agents/tmp').parts[0] not in ('p4-prep-p42','p4-prep-p67','p4-v13-map','p4-v13-join')):
        raise ValueError('Use a private V13-Map/Join copy')
    hud = project / RUNTIME / 'M4Game.cs'
    original = hud.read_bytes()
    anchor = b'void DrawStage()'
    newline = b'\r\n' if b'\r\n' in original else b'\n'
    anchor += newline + b'        {'
    if original.count(anchor) != 1 or b'DrawMistStage()' in original:
        raise ValueError('M4Game.DrawStage anchor drift or duplicate install')
    updates = {hud:original.replace(anchor,anchor+newline+b'            if (DrawMistStage()) return;')}
    def add(name, data=None):
        target = project / name
        if target.exists() or target in updates: raise FileExistsError(target)
        if data is not None: updates[target] = data
        typ = 'folderAsset: yes\nDefaultImporter:' if data is None else 'MonoImporter:' if name.suffix == '.cs' else 'TextScriptImporter:'
        guid = sha256(('P42:'+name.as_posix()).encode()).hexdigest()[:32]
        updates[Path(str(target)+'.meta')] = f'fileFormatVersion: 2\nguid: {guid}\n{typ}\n  externalObjects: {{}}\n'.encode()
    for source in sorted((HERE/'Runtime').glob('*.cs')):
        add(RUNTIME / source.name,source.read_bytes())
    add(RES)
    for name, blob in masks().items():
        if (HERE/'Masks'/name).read_bytes() != blob: raise ValueError(name+' drift')
        if name.endswith('.bytes'): add(RES/name,blob)
    png = (ART/'mist-atlas.png').read_bytes() if atlas is None else atlas
    verify_art(png)
    add(RES/'mist-atlas.bytes',png)
    for file in updates:
        if file.resolve() != file or file.is_symlink() or file.exists() and (file != hud or file.stat().st_nlink != 1):
            raise ValueError('not a private new file: '+str(file))
    for file, data in updates.items():
        file.parent.mkdir(parents=True,exist_ok=True)
        file.write_bytes(data)
    return updates


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 2:
        print('P42 wired',len(wire(sys.argv[1])))
    else:
        (HERE / 'Masks').mkdir(exist_ok=True)
        for name, blob in masks().items():
            (HERE / 'Masks' / name).write_bytes(blob)
            print(sha256(blob).hexdigest(), name, blob.count(255))
