"""Run the original probes against the fourth frozen Win64 build only."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent/'PolishQA'))
import verify as base
from verify import BUILD, check, digest, qa, snapshot, fingerprint

CASE = BUILD/'run-polish04'
OUT = qa.TMP/'polish-qa04'
base.OUT = OUT
check(digest(Path(base.__file__)) == 'd859bfde6132deba5be9d316998ccaae43dfdc064030d2bae04515329af24825', 'first fight probe changed')


def run_first(raw):
    project = CASE/'Project'
    check(CASE.resolve(strict=True) == CASE and not (project/'Temp/UnityLockfile').exists(), CASE)
    check(digest(CASE/'raw.sha256') == raw, 'unconfirmed player')
    check(OUT.resolve() == OUT, OUT)
    OUT.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=OUT, prefix='trial-'))
    print(run, flush=True)
    manifest = CASE/'inputs.sha256'
    inputs = digest(manifest)
    pinned = {name:sha for sha,name in (line.split('  ', 1) for line in manifest.read_text(encoding='utf-8-sig').splitlines())
              if name.startswith('Assets/Campaign/Runtime/') and name.endswith('.cs')}
    hashes = base.compiler(project, run)
    source = json.loads((run/'sources.json').read_bytes())
    check(len(source) == 268 and source == pinned, 'source manifest mismatch')
    check(source['Assets/Campaign/Runtime/Features/report/ArtDigits.cs'] ==
          '654df16e3b772cd56e1079b8332da9ece690252bc5c47d6cf5c9dbaed6aaa617', 'wrong renderer')
    hashes.update(inputs=inputs, runner=digest(Path(__file__)), source=CASE.name)
    base.play(CASE, run, hashes, raw)
    check(digest(manifest) == inputs, 'input manifest changed')
    new = snapshot(run/'profile-fresh')
    check(new == snapshot(run/'profile-reopen'), 'profile changed on restart')
    print('PASS restart', len(new), 'files', fingerprint(new), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', help='Approved SHA-256 of run-polish04/raw.sha256')
    run_first(parser.parse_args().raw)
