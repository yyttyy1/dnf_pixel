"""Apply the J12 overlay to a fresh subset of J07 and run offline checks."""
from pathlib import Path
from hashlib import sha256
import os, shutil, subprocess, tempfile

PACK = Path(__file__).resolve().parent
AGENTS = PACK.parents[3]
BASE = AGENTS/'tmp/p4-j07'
PIN = '61bed70424fa5c41f4cad8b98b8278412626a40a5e6e47546f1747309421783f'
tmp = AGENTS/'tmp/p4-j12'
tmp.mkdir(exist_ok=True)
work = Path(tempfile.mkdtemp(prefix='check-',dir=tmp))
print('J12:',work,flush=True)
manifest = (BASE/'built-input.sha256').read_bytes()
assert sha256(manifest).hexdigest() == PIN
for row in manifest.decode().splitlines():
    digest, name = row.split('  ',1)
    if not name.startswith(('Assets/Campaign/Runtime/', 'Assets/Scripts/Characters/', 'Config/Campaign/', 'Tools/', 'Assets/Resources/P4/beast3/')): continue
    raw = (BASE/'Project'/name).read_bytes()
    assert sha256(raw).hexdigest() == digest, name
    (work/name).parent.mkdir(parents=True,exist_ok=True)
    (work/name).write_bytes(raw)

env = dict(os.environ, TMP=str(work), TEMP=str(work), GIT_CEILING_DIRECTORIES=str(tmp))
def execute(*command):
    subprocess.run(command,cwd=work,env=env,check=True)

execute('git','apply','--check',PACK/'shared.patch')
execute('git','apply',PACK/'shared.patch')
shutil.copytree(PACK/'Assets', work/'Assets',dirs_exist_ok=True)
execute('node','Tools/export-campaign.mjs')
execute('node','Tools/export-campaign.mjs','--verify')
execute('node','Tools/export-campaign.mjs','--tables','--verify')
execute('pwsh','-NoProfile','-File',PACK/'rules.ps1','-Work',work)
