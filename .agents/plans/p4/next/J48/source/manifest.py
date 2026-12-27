"""Write a deterministic inventory using POSIX paths relative to this bundle."""
from hashlib import sha256
from pathlib import Path

root=Path(__file__).resolve().parents[1]
out=root/'outputs.sha256'
files=sorted(p for p in root.rglob('*') if p.is_file() and p!=out and '__pycache__' not in p.parts)
out.write_text(''.join(f'{sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}\n' for p in files),
               encoding='utf8',newline='\n')
lines=out.read_text(encoding='utf8').splitlines()
assert len(files)==len(lines)
for line in lines:
    digest,name=line.split('  ',1)
    assert sha256((root/name).read_bytes()).hexdigest()==digest,name
print(len(lines),'payload files verified')
