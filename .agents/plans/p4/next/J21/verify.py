"""Build a fresh isolated overlay, compile with J16 references, replay J21 + G08."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from PIL import Image
from apply import HERE, ROOT, RUNTIME, assemble

BASE = ROOT / '.agents/tmp/p4-j16/Project'
WORK = ROOT / '.agents/tmp/p4-j21'
GEAR = RUNTIME / 'Progression/SummonGear.cs'
sys.path.insert(0, str(HERE.parents[1] / 'prep/P07'))
import importlib.util
spec = importlib.util.spec_from_file_location('p07_verify', HERE.parents[1] / 'prep/P07/verify.py')
p07 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p07)


def check():
    WORK.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix='verify-', dir=WORK))
    print('work:', work, flush=True)
    project = work / 'overlay'
    for folder in (RUNTIME, Path('Assets/Resources/P4/familiar')):
        shutil.copytree(BASE / folder, project / folder)
    (project / 'Assets/Data').mkdir(parents=True)
    shutil.copyfile(BASE / 'Assets/Data/Campaign.json', project / 'Assets/Data/Campaign.json')
    changes = assemble(project)
    shutil.copyfile(HERE.parent / 'G08' / GEAR, project / GEAR)
    art = HERE.parent / 'J38/Assets/Resources/P4/J38'
    for stem, rows in [('motion', 4), ('spirit', 4), ('fx', 4), ('idle', 8), ('idle-spirit', 8),
                       ('idle-fx', 8), ('bridge', 8), ('bridge-spirit', 8), ('bridge-fx', 8)]:
        image = art / (stem + '.png')
        with Image.open(image) as sheet:
            assert sheet.size == (2048, 192 * rows), image
    atlas = json.loads((HERE.parent / 'J38/atlas.json').read_text(encoding='utf-8-sig'))
    for key, clips in {'bridge': [(0,9), (9,9), (18,5), (23,5), (28,4), (32,4), (36,5), (41,5), (46,9), (55,9)],
                       'idle': [(0,60)], 'motion': [(0,8), (8,8), (16,8), (24,8)]}.items():
        for name, (start, count) in zip(atlas[key], clips, strict=True):
            assert [s['slot'] for s in atlas['clips'][name]] == list(range(start, start + count)), name
    for f in changes:
        if f.suffix == '.png':
            with Image.open(f) as sheet:
                assert sheet.size == (512, 192) and sheet.mode == 'RGBA'
                for slot in range(24):
                    x, y = slot % 8 * 64, slot // 8 * 64
                    assert sheet.crop((x, y, x+64, y+64)).getbbox(), (f, slot)
    print('J38 15 clips / P03 72 frames checked', flush=True)
    cli, _ = p07.compiler()
    p07.campaign(BASE, work, cli)
    subprocess.run([sys.executable, '-B', HERE / 'Checks/run.py', '--project', project], check=True)
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    records = ''.join(f'{digest(f)}  {f.relative_to(project).as_posix()}\n' for f in sorted(changes))
    (work / 'assembled.sha256').write_bytes(records.encode())
    print('J21 overlay:', digest(work / 'assembled.sha256'), 'G08:', digest(project / GEAR), flush=True)


if __name__ == '__main__':
    check()
