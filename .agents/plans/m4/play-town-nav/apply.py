"""Add only TownWalkV02.cs to a private town test or the reserved world join copy."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[2]
TMP = AGENTS / 'tmp'
OWN = TMP / 'm4-play-town-nav'
JOIN = TMP / 'm4-play-world-join'
TOWN = AGENTS / 'art/maps/dusk-town-rework-v1/production-a'
NAV = TOWN / 'nav-v02'
HASHES = {
    'nav.json': '7a9e88e8e0cb33d568c8a7aaf6f6a9b45ecbea8331f4e9ac823ab6a80b5097f6',
    'walk-broken.png': '821460c9538f6ceac6653f844e74866e89b8ce794fc888aa509b4446397e4a98',
    'walk-repaired.png': '22558eee199444db66baf55f50d9c59ad9a7b4f5b24864156406b6179d5ea21f',
}


def read_v02(name):
    data = (NAV / name).read_bytes()
    if sha256(data).hexdigest() != HASHES[name]:
        raise ValueError('Recheck town v02 input: ' + name)
    return data


def red_masks():
    """Return (broken, repaired) bytes in C# constructor order. No asset writes."""
    from PIL import Image
    masks = []
    for name in ('walk-broken.png', 'walk-repaired.png'):
        with Image.open(BytesIO(read_v02(name))) as image:
            if image.size != (1536, 864) or image.mode != 'L':
                raise ValueError('Expected a 1536x864 grayscale image: ' + name)
            masks.append(image.convert('RGB').getchannel('R').tobytes())
    return tuple(masks)


def install(scripts):
    scripts = Path(scripts).absolute()
    base = scripts.parents[2] if len(scripts.parents) >= 3 else None
    if (base is None or scripts != base / 'Project/Assets/Scripts' or
            not (base in (OWN, JOIN) or
                 base.parent == OWN and re.fullmatch(r'run-[a-f0-9]{32}', base.name))):
        raise ValueError('Expected the private town-nav test or the reserved world join Scripts path')
    folder = scripts / 'Adventure'
    if folder.resolve(strict=True) != folder or not folder.is_dir():
        raise ValueError('Linked or invalid Adventure directory')
    for name in ('M4Game.cs', 'Campaign.cs'):
        src = folder / name
        if (src.resolve(strict=True) != src or not src.is_file() or src.stat().st_nlink != 1 or
                'namespace DnfPixel.Adventure' not in src.read_text(encoding='utf-8-sig')):
            raise ValueError('Expected private M4 source: ' + name)
    dest = folder / 'TownWalkV02.cs'
    if (folder / 'TownWalkV02.cs.meta').exists():
        raise FileExistsError('TownWalkV02.cs.meta already exists')
    read_v02('nav.json')
    source = (HERE / dest.name).read_bytes()
    with dest.open('xb') as output:
        output.write(source)
    return dest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scripts', type=Path)
    install(parser.parse_args().scripts)
