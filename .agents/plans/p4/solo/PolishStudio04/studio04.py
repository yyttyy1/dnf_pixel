"""Use the original practice controls and sealed inputs on the fourth build only."""
from pathlib import Path
import argparse, sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'PolishStudio'))
import studio

studio.PINS[Path(studio.__file__)] = 'fde008c803dc0ac3dbc49b7735f412d57b274cb1d8115354cc9f885d9fd37fb8'
studio.__file__ = __file__
studio.OUT = studio.qa.TMP / 'polish-studio04'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task',choices=['prepare','capture','render'])
    parser.add_argument('arg',nargs='?')
    args = parser.parse_args()
    compiler,record,validate = studio.setup()
    if args.task=='capture':
        record(studio.BUILD/'run-polish04',args.arg)
    elif args.task=='render':
        studio.render(Path(args.arg).absolute(),validate,movies=True)
    else:
        compiler()
        print('Prepared',studio.BUILD,studio.OUT,flush=True)
