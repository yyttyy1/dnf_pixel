"""Build the offline comparison's file list from the actual cel clocks."""
import csv
import json
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent
hero = root.parent


def rows(package, relative):
    with (package / 'timeline.csv').open(encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f):
            yield int(float(r['t_ms'])), int(float(r['hold_ms'])), relative / r['frame']


def read(path):
    return json.loads((root / path).read_text(encoding='utf-8'))


def clip(source):
    end = 0
    frames = []
    for t, hold, frame in source:
        assert t == end and hold >= 0, (frame, t, end)
        frame = frame.resolve(strict=True)
        path = frame.relative_to(hero).as_posix()
        with Image.open(frame) as im:
            assert im.size == (256, 192) and im.mode == 'RGBA' and im.getbbox(), path
        frames.append([t, path])
        end = t + hold
    return dict(duration=end, frames=frames)


if __name__ == '__main__':
    data = {
        'base': clip(rows(hero / 'B1-recovery/H7', hero)),
        'slow': clip(rows(root / 'draw', root / 'draw')),
        'snap': clip(rows(root / 'draw/snap', root / 'draw/snap')),
        'grand': clip(rows(root / 'grand', root / 'grand')),
        'walk': clip((r['start_ms'], r['duration_ms'], root / 'walk' / r['path'])
                     for r in read('walk/clock.json')['timeline']),
        'run': clip((r['t_ms'], r['hold_ms'], root / 'run/frames' / f"{r['t_ms']:03d}.png")
                    for r in read('run/anchors.json')['frames']),
    }
    for key, v in data.items():
        print(key, v['duration'], len(v['frames']))
    payload = json.dumps(data, separators=(',', ':'))
    (root / 'clips.js').write_text('const clips = ' + payload + ';\n', encoding='utf-8')
