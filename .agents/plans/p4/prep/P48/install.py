"""V15-Join: install P48 after P56, P57 and a compatible campaign in a fresh scratch copy."""
from pathlib import Path
from hashlib import sha256
import re,sys
from PIL import Image

HERE=Path(__file__).resolve().parent
TMP=HERE.parents[3]/'tmp'
META='Assets/Resources/P4/beast4/court-verdict.png.meta'
ART=[(HERE/'Art/Artisan.png',(640,88)),(HERE.parent/'P64/Art/MirrorHall.png',(640,360)),
     (HERE.parent/'P64/Art/MirrorLayers.png',(768,192))]

def install(root):
    root=Path(root).absolute()
    if root.resolve(strict=True)!=root or not any(root.is_relative_to(TMP/name) for name in
            ('p4-prep-p48','p4-prep-p69','p4-v15-join')):
        raise ValueError('Only private P48/P69/V15-Join scratch copies are accepted')
    adventure=root/'Assets/Campaign/Runtime/Adventure'
    if b'partial void RegisterMirror();' not in (adventure/'FerryHud.cs').read_bytes():
        raise ValueError('Install P56 first')
    if b'SideStore Sides' not in (adventure/'Campaign.cs').read_bytes():
        raise ValueError('Install P57 first')
    pending={}
    art=root/'Assets/Resources/P4/mirror'
    texture=(root/META).read_bytes()
    for option in (b'enableMipMap: 0',b'filterMode: 0',b'nPOTScale: 0',b'textureCompression: 0'):
        if option not in texture: raise ValueError('Texture contract mismatch')
    def add(path,meta):
        guid=sha256(('dnf_pixel:P48:'+path.name).encode()).hexdigest()[:32].encode()
        pending[path.with_name(path.name+'.meta')]=re.sub(rb'guid: [a-f0-9]{32}',b'guid: '+guid,meta,count=1)
    stub=b'fileFormatVersion: 2\nguid: '+b'0'*32+b'\n'
    if art.exists(): raise FileExistsError(art)
    add(art,stub+b'folderAsset: yes\n')
    for source in sorted([*(HERE/'Runtime').glob('*.cs'),*(HERE/'Join').glob('*.cs')]):
        path=adventure/source.name
        pending[path]=source.read_bytes(); add(path,stub)
    for source,size in ART:
        path=art/source.name
        with Image.open(source) as im:
            im.load()
            if im.size!=size or im.format!='PNG': raise ValueError(source)
            if source.name!='MirrorHall.png' and im.convert('RGBA').getchannel('A').getextrema()!=(0,255):
                raise ValueError('Missing transparent layer: '+source.name)
        pending[path]=source.read_bytes(); add(path,texture)
    for path in pending:
        if path.exists() or path.is_symlink() or path.resolve()!=path: raise ValueError('Occupied or unsafe destination: '+str(path))
    art.mkdir()
    for path,raw in pending.items():
        with path.open('xb') as f: f.write(raw)
    return list(pending)

if __name__=='__main__': print('P48 staged files:',len(install(sys.argv[1])))
