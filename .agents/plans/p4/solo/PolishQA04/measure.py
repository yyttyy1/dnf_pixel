"""Read actual combat digit outlines at nine frames after the first received hit."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
from PIL import Image
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PolishQA04.verify import CASE, OUT, check, qa, digest

OLD = qa.TMP/'polish-qa/trial-n410d443'
OLD_RAW = '6d0429339bcb8b3e51347d6621a5b6ed3de2ac6a7297891e4674c81cfaea4007'
CLIP = (495, 390, 620, 448)


def measure(folder, raw):
    check(json.loads((folder/'inputs.json').read_bytes())['raw'] == raw, folder)
    meta = json.loads((folder/'frames.json').read_bytes())['fresh-hit-9']
    path = folder/'fresh-hit-9.png'
    check(f'{digest(path)}  {path.name}' in (folder/'evidence.sha256').read_text().splitlines(), 'unverified screenshot')
    with Image.open(path) as frame:
        image = frame.convert('RGB')
    boxes = {}
    for name, x0, x1 in [('-24', 495, 564), ('14', 564, 620)]:
        pts = [(x, y) for x in range(x0, x1) for y in range(CLIP[1], CLIP[3])
               if image.getpixel((x, y)) == (37, 23, 39)]
        check(len(pts) > 100, ('missing dark outline', folder, name))
        xs, ys = zip(*pts)
        boxes[name] = dict(x=min(xs), y=min(ys), width=max(xs)-min(xs)+1, height=max(ys)-min(ys)+1)
    return dict(source=folder.name, raw=raw, time=meta, boxes=boxes), image.crop(CLIP)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', type=Path)
    trial = parser.parse_args().trial.resolve(strict=True)
    check(trial.parent == OUT and trial.name.startswith('trial-'), trial)
    before, old = measure(OLD, OLD_RAW)
    after, new = measure(trial, digest(CASE/'raw.sha256'))
    check(before['time'] == after['time'], 'capture timing mismatch')
    for name, b in before['boxes'].items():
        a = after['boxes'][name]
        check(a['height'] == b['height'] and a['width'] < b['width'], (name, b, a))
    run = Path(tempfile.mkdtemp(dir=OUT, prefix='compare-'))
    board = Image.new('RGB', (old.width, old.height * 2 + 2), '#1e1c23')
    board.paste(old, (0, 0))
    board.paste(new, (0, old.height + 2))
    board.resize((board.width * 4, board.height * 4), Image.Resampling.NEAREST).save(run/'before-after.png')
    (run/'measure.json').write_text(json.dumps([before, after], indent=2, ensure_ascii=False), encoding='utf8')
    print(run, before['boxes'], after['boxes'], flush=True)


if __name__ == '__main__':
    main()
