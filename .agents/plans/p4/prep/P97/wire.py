"""Install P97 visuals only into an unfrozen P60 + P99 + P95 development copy."""
import argparse
from pathlib import Path
from hashlib import sha256

HERE=Path(__file__).resolve().parent
TMP=HERE.parents[3]/'tmp'
RT=Path('Assets/Campaign/Runtime')
ART=Path('Assets/Resources/P4')
PAGES=('hart','ford','crest','chorus','line','edge')

def apply(project):
    root=Path(project).absolute()
    if (root.name!='Project' or root.resolve(strict=True)!=root or not root.is_relative_to(TMP)
            or not root.relative_to(TMP).parts[0].startswith('p4-prep-p')
            or any((f/'candidate.sha256').exists() for f in (root,*root.parents) if f.is_relative_to(TMP))):
        raise ValueError('P97 requires an unfrozen independent .agents/tmp/p4-prep-p*/.../Project')
    changes={}
    def read(rel):
        path=root/rel
        if path.resolve()!=path or not path.is_file() or path.stat().st_nlink!=1:
            raise ValueError('P97 missing or linked input: '+str(rel))
        return path.read_bytes()
    def stage(rel,content):
        dest=root/rel
        if dest.resolve()!=dest or dest.is_symlink() or dest.exists():
            raise ValueError('P97 collision: '+str(rel))
        changes[dest]=content
    def meta(rel,template=None):
        guid=sha256(('p97/'+rel.as_posix()).encode()).hexdigest()[:32]
        text=template or 'fileFormatVersion: 2\nguid: '+'0'*32+'\n'
        if text.count('guid: ')!=1: raise ValueError('unexpected metadata')
        stage(Path(str(rel)+'.meta'),text.replace(text.split('guid: ')[1][:32],guid,1).encode())
    for name,api in [('TideBattle','public Tidehart Tide'),('PetVariantBattle','public PetVariantCue PetCue(int pet)')]:
        if api.encode() not in read(RT/f'Combat/{name}.cs'): raise ValueError('P97 expected '+api)
    src=RT/'Adventure/SummonArt.cs'
    original=read(src); data=original
    for anchor,after in [('internal sealed class SummonArt','internal sealed partial class SummonArt'),
                         ('new SpriteRenderer[13]','new SpriteRenderer[13 + TideVisual.Capacity]'),
                         ('            OrderFx(8,b.OrderArt.Barrier(s,true),-2);',
                          '            DrawTide(b);\n            OrderFx(8,b.OrderArt.Barrier(s,true),-2);')]:
        if data.count(anchor.encode())!=1: raise ValueError('P97 anchor mismatch: '+anchor)
        data=data.replace(anchor.encode(),after.encode().replace(b'\n',b'\r\n' if b'\r\n' in original else b'\n'))
    for name in ('TideVisual.cs','TideArt.cs'):
        target=RT/'Adventure'/name
        stage(target,(HERE/'Runtime'/name).read_bytes()); meta(target)
    template=read(ART/'j52/summoner/page0.png.meta').decode()
    for key in ('filterMode: 0','enableMipMap: 0','nPOTScale: 0','textureCompression: 0'):
        if key not in template: raise ValueError('P97 pixel import changed: '+key)
    if (root/ART/'p97').exists(): raise ValueError('P97 directory exists')
    meta(ART/'p97','fileFormatVersion: 2\nguid: '+'0'*32+'\nfolderAsset: yes\n')
    for page in PAGES:
        target=ART/f'p97/{page}.png'
        stage(target,(HERE/f'art/{page}.png').read_bytes()); meta(target,template)
    if read(src)!=original: raise ValueError('P97 changed source')
    for path,content in changes.items():
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(content)
    (root/src).write_bytes(data)
    return [*changes,root/src]

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    print('P97 changed',len(apply(cli.parse_args().project)))
