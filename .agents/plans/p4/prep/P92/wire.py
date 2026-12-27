"""Optional C2-03-only tuning experiment. Undefined P92_MINE retains baseline values."""
import argparse, hashlib, os
from pathlib import Path

TMP=Path(__file__).resolve().parents[4]/'tmp'
REL='Assets/Campaign/Runtime/Combat/BattleSimulation.cs'

def apply(project):
    p=Path(project).absolute()
    file=p/REL
    if (not p.is_relative_to(TMP) or p==TMP or not p.relative_to(TMP).parts[0].startswith('p4-prep-p') or
        file.resolve(strict=True)!=file or file.stat().st_nlink!=1 or any((d/'candidate.sha256').exists()
            for d in [p,*p.parents] if d.is_relative_to(TMP))):
        raise ValueError('only fresh unfrozen P workspaces are allowed')
    data=file.read_bytes()
    mark=b'            float taken = Math.Max(1, attack.damage *'
    event=b'"player", attack.damage, X, Y, attack.id);'
    if data.count(mark)!=1 or data.count(event)!=1: raise ValueError('ambiguous hit pipeline')
    body=b'''            float incoming = attack.damage;
#if P92_MINE
            // Keep the original threat in solo-cart lessons and other modes.
            if (EncounterId == "C2-03" && attack.id == "mine_cart" && incoming == 46f) incoming = 37f;
#endif
            float taken = Math.Max(1, incoming *'''
    if b'\r\n' in data: body=body.replace(b'\n',b'\r\n')
    patched=data.replace(mark,body).replace(event,event.replace(b'attack.damage',b'incoming'))
    target=file.with_suffix('.p92.tmp')
    with target.open('xb') as out: out.write(patched)
    if file.read_bytes()!=data: raise ValueError('concurrent edit')
    os.replace(target,file)
    return hashlib.sha256(patched).hexdigest()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    print(apply(parser.parse_args().project))
