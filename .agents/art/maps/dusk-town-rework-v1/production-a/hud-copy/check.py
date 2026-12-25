"""Apply the archived HUD and copy delta in a scratch directory; no Unity required."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[5]
ARCHIVE = HERE.parent / 'hud-visible' / 'captures'
HUD = 'Assets/Scripts/Adventure/M3TownHud.cs'
PATCH = HERE / 'M3-U4-copy.patch'


def read(path):
    return path.read_text(encoding='utf8')


def check(ok, message):
    if not ok:
        raise ValueError(message)


with tempfile.TemporaryDirectory(dir=HERE) as scratch:
    dest = Path(scratch) / HUD
    dest.parent.mkdir(parents=True)
    dest.write_bytes(read(ROOT / HUD).encode('utf8'))
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(HERE))

    def apply(path, *opts):
        subprocess.run(['git', 'apply', '--include=' + HUD, *opts, '-'], cwd=scratch,
                       input=read(path).encode('utf8'), env=env, check=True)

    apply(ARCHIVE / 'M3-U4.patch')
    old = read(dest)
    check(read(ARCHIVE.parent / 'Town.cs.src') in old, 'Candidate differs from Town.cs.src')
    apply(PATCH, '--check')
    apply(PATCH)
    new = read(dest)
    apply(PATCH, '--reverse')
    check(read(dest) == old, 'Reverse did not restore candidate')

# Only the text argument may differ. Preserve the whole surrounding file, including all branches.
slots = {'dojo': '236,230,808,64', 'clue': '300,302,680,86', 'workshop': '824,410,360,94'}
copy = {}
for key, rect in slots.items():
    pattern = rf'Text\({rect},(.+?),18,(?:muted,)?wrap:true\);'
    before, = re.findall(pattern, old)
    copy[key], = re.findall(pattern, new)
    check(before != copy[key], f'{key}: unchanged')
    new = new.replace(f'Text({rect},{copy[key]},18,', f'Text({rect},{before},18,')
check(new == old, 'Edit outside the three text arguments')
check('private bool Compact => zoom < .75f;' in old, 'Review compact threshold')
check(copy['clue'] == r'Compact && current.id=="cracked_wall" ? current.description?.Replace("；","；\n") : current.description', 'Check clue data source')
check(copy['workshop'].startswith(r'$"成功率 {rule.successChance:0%}\n'), 'Check dynamic rate')
print('PASS: archived candidate + copy patch; 3 text arguments only; reverse OK')

cfg = json.loads(read(ROOT / 'Assets/Data/CombatConfig.json'))
wall, = [x['description'] for x in cfg['worldInteractables'] if x['id'] == 'cracked_wall']
rates = [f"{x['successChance']:.0%}" for x in cfg['enhancements']]
check(all(x['failureLoss'] == 'materials_only' for x in cfg['enhancements']), 'Check failure rule')
for size in ('640x360', '1280x720'):
    rows = [line.split('\t') for line in read(ARCHIVE / size / 'text.tsv').splitlines()]
    for key, rect in slots.items():
        scale = .5 if size == '640x360' else 1
        box = [str(int(int(v) * scale)) for v in rect.split(',')]
        row, = [r for r in rows if r[0] == key and r[3:7] == box]
        text = copy[key].lstrip('$').strip('"').replace(r'\n', '\n')
        if key == 'clue':
            check(row[-1] == wall and wall.count('；') == 1, 'Check archived clue')
            text = wall.replace('；', '；\n') if scale < .75 else wall
        # Approximate each character as a full em, including ASCII. No font rendering.
        widths = [max(len(line.replace('{rule.successChance:0%}', rate)) for rate in rates) * int(row[1])
                  for line in text.splitlines()]
        print(size, key, 'estimated px by line:', widths, '/', row[5])
        check(max(widths) + int(row[1]) <= int(row[5]), f'{key}: less than one em to spare')
print('Static estimates only; no new captures. Rates:', ', '.join(rates))
