"""Build only this candidate package. Run python -B build.py [--check]."""
import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

sys.dont_write_bytecode = True
from planes import HERE, PACK, FILES, SIZE, digest, create, require
import tilemap
import review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tiled-dir', type=Path, default=Path('C:/Program Files/Tiled'))
    parser.add_argument('--check', action='store_true', help='Rebuild in scratch space and compare the delivery')
    args = parser.parse_args()
    with TemporaryDirectory(dir=HERE) as scratch:
        tmp = Path(scratch)
        stage = tmp/'candidate'
        tiled = stage/'tiled'
        layers, report = create()
        tilemap.pack(tiled, layers, report)
        images = tilemap.verify(tiled, tmp, args.tiled_dir, layers, report)
        del layers
        review.verify_states(images, report)
        (stage/'exports').mkdir()
        for n, name in FILES.items():
            path = stage/'exports'/name
            images[n].save(path)
            with Image.open(path) as exported:
                require(exported.mode == 'RGBA' and exported.size == SIZE and
                        exported.tobytes() == images[n].tobytes(), name)
        review.previews(stage, images, report)
        sources = report['sourceSha256RelativeToParent']
        for source in (PACK/'assembly/assemble.py', PACK.parent/'tiled-scaffold/check_scaffold.py'):
            key = ('../' if source.parent != PACK/'assembly' else '') + source.parent.name+'/'+source.name
            sources[key] = digest(source)
        require(all(digest(PACK/key) == value for key, value in sources.items()), 'Source changed during build')
        report.update(size=SIZE, camera=[640, 360], status='candidate', npc=False,
                      scripts={p.name: digest(p) for p in sorted(HERE.glob('*.py'))},
                      artifacts=tilemap.asm.snapshot(stage))
        manifest = HERE/'provenance.json'
        encoded = (json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode('utf-8')
        previous = json.loads(manifest.read_bytes())['artifacts'] if manifest.exists() else {}
        for key, value in report['artifacts'].items():
            dest = HERE/key
            require(dest.resolve().is_relative_to(HERE), key)
            if args.check:
                require(dest.exists() and digest(dest) == value, f'Delivery mismatch: {key}')
            elif dest.exists():
                require(digest(dest) in (value, previous.get(key)), f'Preserve manual edit first: {key}')
        if args.check:
            require(manifest.read_bytes() == encoded, 'Manifest mismatch')
        else:
            for key, value in report['artifacts'].items():
                dest = HERE/key
                dest.parent.mkdir(exist_ok=True, parents=True)
                if not dest.exists() or digest(dest) != value:
                    (stage/key).replace(dest)
            manifest.write_bytes(encoded)
    print('Verified' if args.check else 'Built', 'Tiled', report['tiledVersion'],
          '| initial pixel differences:', report['initialDifferentPixels'],
          '| isolated raster maximum:', max(report['tiledMaxPremultipliedChannelError'].values()),
          '| layers:', len(report['occupied']), '| exports:', len(images),
          '| combinations:', len(report['combinations']))


if __name__ == '__main__':
    main()
