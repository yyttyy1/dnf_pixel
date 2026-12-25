"""Optional: rebuild the two editable, tagged Aseprite files under source/."""
import os
from pathlib import Path
import subprocess

src = Path(__file__).resolve().parent
ase = Path(os.environ['LOCALAPPDATA']) / 'Programs/Aseprite-1.3.18.2/aseprite.exe'
index = (src / 'index.json').read_text(encoding='utf-8')
result = subprocess.run([ase,'-b','--script-param','index='+index,'--script-param',f'src={src}',
                         '--script',src / 'edit.lua'], capture_output=True,
                        creationflags=subprocess.CREATE_NO_WINDOW)
log = (result.stdout + result.stderr).decode('utf-8', errors='replace').strip()
print(log)
result.check_returncode()
assert log.count('tags and RGBA matches') == 2
