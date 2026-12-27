"""Install only into a disposable J43/J26 candidate under .agents/tmp; requires J42 at compile time."""
from pathlib import Path
from hashlib import sha256
import sys

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3]/'tmp'


def apply(candidate):
    project = Path(candidate).resolve(strict=True)
    if not project.is_relative_to(TEMP) or project.name != 'Project' or project.relative_to(TEMP).parts[0] in ('p4-j07','p4-j16'):
        raise ValueError('Expected a private copy named Project below .agents/tmp, never a baseline')
    target = project/'Assets/Campaign/Runtime/Adventure/TownCanvas.cs'
    if target.resolve()!=target or target.stat().st_nlink!=1:
        raise ValueError('Expected a private TownCanvas.cs')
    code = target.read_bytes()
    nl = b'\r\n' if b'\r\n' in code else b'\n'
    if b'DrawChapterDecorations(' in code or b'Destroy(chapterDecor)' in code:
        raise ValueError('Already installed')
    for a,b in (
        (b'DrawLandmarks(world.Rumors, -2*f.X, -2*f.Y, 2);', b'DrawChapterDecorations(world, -2*f.X, -2*f.Y, 2);'),
        (b'DrawLandmarks(world.Rumors, 160, 90, .625f);', b'DrawChapterDecorations(world, 160, 90, .625f);'),
        (b'foreach(var image in landmarks.Values)', b'if (chapterDecor) UnityEngine.Object.Destroy(chapterDecor);')):
        if code.count(a)!=1: raise ValueError(f'TownCanvas has drifted at {a}')
        code = code.replace(a,b+nl+b'            '+a)
    changes={}
    for rel in ('Assets/Campaign/Runtime/Adventure/TownDecorations.cs','Assets/Resources/TownV02/chapter_decor.bytes'):
        guid=sha256(('dnf_pixel:v0.8:J40:'+rel).encode()).hexdigest()[:32]
        changes[project/rel]=(HERE/rel).read_bytes()
        changes[project/(rel+'.meta')]=f'fileFormatVersion: 2\nguid: {guid}\n'.encode()
    for path in changes:
        if path.resolve()!=path or path.exists(): raise ValueError(f'Existing or redirected asset: {path}')
    for path,blob in changes.items():
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(blob)
    target.write_bytes(code)
    print('J40 installed: 2 assets + meta; street/overview/dispose hooks. Requires J42.SouthRingOpen.')


if __name__=='__main__': apply(sys.argv[1])
