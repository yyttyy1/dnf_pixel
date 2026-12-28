"""Isolated fourth-edition replay, fixed-input battle and spacing checkpoints."""
from pathlib import Path
import argparse, sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'PolishFilm'))
import film

film.PINS[Path(film.__file__)] = '7776fe7a50fb0ae6f3682ca536789ca33c8afd2220c0b3d1e95e8e3dd95b7b45'
film.__file__ = __file__
film.OUT = film.qa.TMP / 'polish-film04'
control = film.compare


def compare(run, rows, report):
    control(run, rows, report)
    film.check(len(rows)==1696, 'Unexpected duration')
    checks = report['spacing_checks'] = []
    with (run/'frames.rgb').open('rb') as rgb:
        for n, hit in enumerate([782,1002,1338]):
            loss = float(rows[hit-1]['enemy']) - float(rows[hit]['enemy'])
            film.check(rows[hit]['action']=='BasicAttack' and round(loss)==62 and
                       all(int(r['theme'])==n for r in rows[hit:hit+9]), rows[hit])
            checks.append(dict(theme=n, damage=loss, hit=hit, held=hit+8))
            for i in (hit,hit+8):
                film.old.frame(rgb, i).save(run/f'frame-{i}.png')
        film.old.frame(rgb,145).save(run/'frame-145.png')
    print('Verified spacing checkpoints',checks,flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task',choices=['prepare','capture','evidence','movie'])
    parser.add_argument('arg',nargs='?')
    args = parser.parse_args()
    film.compare = compare
    record = film.prepare()
    if args.task=='capture':
        record(film.BUILD/'run-polish04', args.arg)
    elif args.task in ('evidence','movie'):
        getattr(film,args.task)(Path(args.arg).absolute())
