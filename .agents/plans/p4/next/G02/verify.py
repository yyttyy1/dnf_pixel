"""Replay synthetic v2/v3 fixtures against G01 + G02, in a new private run directory."""
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

here = Path(__file__).resolve().parent
baseline = here.parents[4] / '.agents/tmp/p4-baseline-1226'
expected = '462df2329b77c37a0399d36f0b3e63b968500477cf527cc44206b5f08af4e2c8'
manifest = (baseline / 'sources.sha256').read_bytes()
if sha256(manifest).hexdigest() != expected:
    raise ValueError('G02 baseline mismatch')
files = {line[66:]: line[:64] for line in manifest.decode().splitlines()}
(here / '.tmp').mkdir(exist_ok=True)
run = Path(tempfile.mkdtemp(prefix='test-', dir=here / '.tmp'))
print(run, flush=True)
with zipfile.ZipFile(baseline / 'source.zip') as z:
    for name, digest in files.items():
        if not (name.startswith('Assets/Campaign/Runtime/') and name.endswith('.cs') or name == 'Assets/Data/Campaign.json'):
            continue
        if sha256(z.read(name)).hexdigest() != digest:
            raise ValueError('G02 input mismatch: ' + name)
        z.extract(name, run / 'old')
shutil.copytree(run / 'old', run / 'candidate')
subprocess.run(['git', 'apply', '--no-index', '--whitespace=error',
                '--directory=' + (run/'candidate').relative_to(here.parents[4]).as_posix(), here.parent/'J04/J04.patch'],
               cwd=here.parents[4], check=True)
for package in ['G01', 'G02']:
    subprocess.run([sys.executable, '-B', here.parent/package/'apply.py', run/'candidate'], check=True)
for phase in ['old', 'candidate']:
    subprocess.run(['pwsh', '-NoProfile', '-File', here/'verify.ps1', run, phase], check=True, cwd=run)
report = (run/'actual.csv').read_bytes()
if (here/'actual.csv').is_file() and report != (here/'actual.csv').read_bytes():
    raise ValueError('Replay output differs from recorded result')
print('PASS', len(report.splitlines()) - 1, 'rows', sha256(report).hexdigest())
