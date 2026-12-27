"""Make QA contact sheets or export four human-reviewed files with no image edits."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import argparse
import json
import re

from PIL import Image
from capture import BASE, HOVER_A, TMP, native, digest, check

OUTPUTS = {'day-A': 'A-铜铃青釉.png', 'day-B': 'B-纸墨游记.png', 'day-C': 'C-绯红战徽.png',
           'day-A-style': '城镇风格-界面切换入口.png'}


def sheets(run):
    notes = run/'review'
    notes.mkdir(exist_ok=True)
    boards = {
        'choice': ['day-{}','night-{}','day-{}-style'],
        'buttons': ['{}-hover','{}-map','{}-task','{}-book','{}-settings','{}-site','{}-run'],
        'return': ['{}-back-'+item for item in ('map','task','book','settings','site')],
        'walk': [('old','day-A','night-preview'),('keyboard-site','walk-left','halt'),('walk-up','street','day-C-picked')],
    }
    if (run/'A-hover-clear.png').exists():
        frames = tuple('A-hover-'+v for v in HOVER_A)
        boards['hover'] = [frames[:3],frames[3:],('A-hover-clear','day-A','day-A-style')]
    for name, rows in boards.items():
        board = Image.new('RGB', (3*480,len(rows)*270))
        for y,row in enumerate(rows):
            entries = [row.format(t) for t in 'ABC'] if isinstance(row,str) else row
            for x,item in enumerate(entries):
                file = BASE if item=='old' else run/(item+'.png')
                if file.exists():
                    with Image.open(file) as image:
                        board.paste(image.resize((480,270),Image.Resampling.LANCZOS), (480*x,270*y))
        board.save(notes/(name+'.png'), compress_level=2)
    print(notes)


def export(run, pin):
    manifest = run/'evidence.sha256'
    check(digest(manifest)==pin, 'reviewed QA evidence required')
    expected = {file:sha for sha,file in (row.split('  ',1) for row in manifest.read_text(encoding='utf8').splitlines())}
    check(all(Path(n).name==n and digest(run/n)==sha for n,sha in expected.items()),'changed evidence')
    info = json.loads((run/'record.json').read_bytes())
    check(info['exit']==0 and 'report.json' in expected and info['raw']==json.loads((run/'report.json').read_bytes())['raw'], 'review required')
    builds = TMP.parents[1]/'Builds'
    check(builds.resolve(strict=True)==builds,builds)
    stamp = datetime.now(timezone(timedelta(hours=8))).strftime('%Y%m%d-%H%M%S')
    folder = builds/('暮铃镇-城镇界面三案-'+stamp)
    folder.mkdir()
    for stem,filename in OUTPUTS.items():
        original = stem+'.png'
        path = folder/filename
        check(expected[original]==info['frames'][stem],original)
        with path.open('xb') as output:
            output.write((run/original).read_bytes())
        check(digest(path)==expected[original],path)
        print(path, digest(path))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('run',type=Path)
    cli.add_argument('--export-reviewed',metavar='EVIDENCE_SHA256')
    args=cli.parse_args()
    run=args.run.absolute()
    check(run.parent==native.OUT and run.resolve(strict=True)==run and re.fullmatch('town-[a-z0-9_]+',run.name),run)
    if args.export_reviewed:
        export(run,args.export_reviewed)
    else:
        sheets(run)
