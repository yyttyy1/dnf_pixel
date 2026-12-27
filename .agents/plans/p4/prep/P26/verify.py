"""Re-run the isolated P28 battle check, inspect the atlas and capture offline previews."""
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys
from PIL import Image

HERE = Path(__file__).resolve().parent
AGENTS = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE/'Source'))
from review import review


def main():
    runner = HERE.parent/'P28/run.py'
    case = run_path(str(runner))['run']('P26')
    base = AGENTS/'tmp/p4-j23'
    field = base/'Project/Assets/Resources/P4/rift/field.png'
    assert sha256(field.read_bytes()).hexdigest() == '62fe0da7b0141e32fbf786bf51dfbf177f90c111336be83839282cebb3f056da'
    with Image.open(field) as terrain:
        review(case, terrain)
    files = [base/'candidate.sha256', field, HERE/'verify.py', HERE/'Art/elite3.png',
             HERE/'Source/shell.py', HERE/'Source/review.py', *(HERE/'Review').iterdir()]
    original = (case/'inputs.sha256').read_text(encoding='utf8')
    assert f'{sha256(runner.read_bytes()).hexdigest()}  plans/p4/prep/P28/run.py\n' in original, 'P28 runner changed during capture'
    original += ''.join(f'{sha256(f.read_bytes()).hexdigest()}  {f.relative_to(AGENTS).as_posix()}\n' for f in sorted(files))
    (case/'review.sha256').write_bytes(original.encode())
    print('Evidence:', case/'review.sha256')


if __name__ == '__main__':
    main()
