"""Build the independent, tightly spaced Win64 preview from PolishJoin04."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = spec_from_file_location('digits03', HERE.parent / 'PolishBuild03/digits.py')
digits = module_from_spec(spec)
spec.loader.exec_module(digits)
polish = digits.polish
digits.HERE = polish.HERE = HERE
digits.RUN = 'run-polish04'
digits.CASE = polish.OUT / digits.RUN
polish.JOIN = HERE.parent / 'PolishJoin04'
polish.FILM = polish.build.TMP / 'polish-film04'
polish.LABEL = '六套伤害数字'
PREVIOUS = 'ddbc78c5ccc53066fa3e4a6caae04d140b6436fde9ae5c40678a42ee5f0cbf45'
check_digits = digits.inspect
check_compiled = digits.digit_report


def inspect(approved):
    changes = check_digits(approved)
    prior = HERE.parent / 'PolishJoin03/SHA256SUMS'
    polish.check(polish.digest(prior) == PREVIOUS, 'Previous revision differs')
    files = {n.removeprefix('overlay/'): h for n, h in polish.rows(prior).items()}
    modified = {n for n in changes if files.get(n) != changes[n]}
    polish.check(files.keys() == changes.keys() and modified == {polish.DIGITS},
                 ('Only spacing renderer may change', modified))
    print('New digit renderer:', changes[polish.DIGITS], flush=True)
    return changes


def digit_report(dll, project):
    report = check_compiled(dll, project)
    il = polish.walk.il(dll)[0]
    end = il.index(b'// end of method ArtDigits::Advance')
    body = il[il.rindex(b'.method', 0, end):end]
    scale = [float(v) for v in re.findall(rb'ldc\.r4\s+([0-9.]+)', body)]
    polish.check(scale == [11,16] and b'Mathf::RoundToInt(' in body and
                 il.count(b'ArtDigits::Advance(') >= 3, 'Wrong compiled spacing')
    report['pitch'] = {size: round(size * scale[0] / scale[1]) for size in (16,19,22)}
    return report


if __name__ == '__main__':
    digits.inspect = inspect
    digits.digit_report = digit_report
    digits.main()
