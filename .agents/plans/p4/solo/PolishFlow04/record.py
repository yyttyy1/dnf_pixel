"""Capture the approved build once; keep that roll if encoding needs a retry."""
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
SOLO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(SOLO/'PolishFlow'), str(SOLO/'PolishMovie')]
import flow
import movie


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', help='SHA-256 of the validated player raw.sha256 file')
    parser.add_argument('--source', choices=('run-polish04','run-polish05'), default='run-polish04')
    args = parser.parse_args()
    case = flow.BUILD/args.source
    approved = json.loads((case/'validated.json').read_bytes())
    manifest = SOLO/('PolishJoin'+args.source[-2:])/'SHA256SUMS'
    flow.check(flow.digest(manifest)==approved['polish.sha256']==flow.digest(case/'polish.sha256'), 'source freeze changed')
    take = flow.record(case, args.raw, True,
                       pipe=SOLO/'PolishFlow04/Pipe.cs',encoder=Path(movie.get_ffmpeg_exe()).resolve(strict=True))
    flow.validate(take)
    result = json.loads((take/'report.json').read_bytes())
    marks = [('first', next(i for i,p in result['phases'] if p=='FIGHT')),
             ('shop', next(i for i,p in result['phases'] if p=='LOOKSHOP')),
             (result['award'],result['won_at']), ('equipped',result['equipped_at']),
             ('second',result['second_at'])]
    print('Chapters (seconds):', [(name, round(i/60,3)) for name,i in marks], flush=True)
    movie.main(argparse.Namespace(takes=[take], chapter4=None, publish=args.raw))


if __name__=='__main__':
    main()
