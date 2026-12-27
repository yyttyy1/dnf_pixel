"""Stage P46 and P47 once after the ferry contract has been installed in a private copy."""
from pathlib import Path
from hashlib import sha256
import sys
from PIL import Image

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3] / 'tmp'
MASKS = HERE.parent / 'P47'
RUNTIME = Path('Assets/Campaign/Runtime')


def apply(project):
    project = Path(project).absolute()
    if project.resolve(strict=True) != project or not project.is_relative_to(TEMP):
        raise ValueError('Expected private Project under .agents/tmp')
    if not project.relative_to(TEMP).parts[0].startswith(('p4-prep-p','p4-v14-')):
        raise ValueError('Refusing to change an upstream candidate')
    dst = project/RUNTIME/'Adventure'
    if 'partial void RegisterLantern();' not in (dst/'FerryHud.cs').read_text('utf-8-sig'):
        raise ValueError('Missing P56 RegisterLantern')
    assets = project/'Assets/Resources/TownV02/Lantern'
    sources = [file for folder in (HERE/'Runtime', HERE/'Join', MASKS/'Runtime') for file in sorted(folder.glob('*.cs'))]
    additions = {dst/file.name:file.read_bytes() for file in sources}
    if len(additions)!=len(sources):
        raise ValueError('Source name collision')
    for source,size in ((HERE/'Art/street.png',(640,360)), (HERE/'Art/signs.png',(640,240)), (MASKS/'Art/masks.png',(640,640))):
        with Image.open(source) as image:
            if image.size != size or image.mode!='RGBA':
                raise ValueError(source)
            image.verify()
        additions[assets/(source.stem+'.bytes')] = source.read_bytes()
    for dest in [assets,*additions]:
        guid=sha256(('P46:'+dest.relative_to(project).as_posix()).encode()).hexdigest()[:32]
        folder='folderAsset: yes\n' if dest==assets else ''
        additions[Path(str(dest)+'.meta')] = f'fileFormatVersion: 2\nguid: {guid}\n{folder}'.encode()
    for path in additions:
        if path.resolve()!=path or path.is_symlink() or path.exists():
            raise ValueError(f'Already installed or redirected: {path}')
    assets.mkdir(parents=True,exist_ok=True)
    for path,data in additions.items():
        path.write_bytes(data)
    return list(additions)


if __name__=='__main__':
    print('P46 + P47 files:',len(apply(sys.argv[1])))
