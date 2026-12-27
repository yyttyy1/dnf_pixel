"""End-to-end offline author check; all compiler/browser fixtures stay under P66 scratch."""
import io
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
from zipfile import ZipFile
from PIL import Image
from build import HERE, PREP, PACK, TMP, BASIS, bake, sha

def pixels(data):
    with Image.open(io.BytesIO(data)) as image:
        assert image.mode=='RGBA' and image.size==(64,32) and image.getbbox()
        return image.tobytes()

def unpack(out):
    for key,folder,slots in [('original','jade-koi',['roof','sign','paving','festival']),
                             ('custom','river-silk',['roof','paving','festival']),
                             ('imported','silk',['paving'])]:
        dest=out/'Mods/Towns'/folder
        dest.mkdir(parents=True)
        names=['town.json']+[s+'.png' for s in slots]
        prefix=f'Mods/Towns/{folder}/'
        with ZipFile(TMP/(key+'.zip')) as z:
            assert z.namelist()==[prefix+n for n in names] and z.testzip() is None
            for name in names:
                data=z.read(prefix+name)
                (dest/name).write_bytes(data)
                if key=='original':
                    assert data==(PACK/name).read_bytes(),name
                elif name!='town.json':
                    source=pixels((PACK/('roof.png' if key=='imported' else name)).read_bytes())
                    saved=pixels(data)
                    if key=='custom' and name=='roof.png':
                        assert source[3::4]==saved[3::4] and source!=saved and b'\x44\x55\xaa\xff' in saved
                    else:
                        assert saved==source
        spec=json.loads((dest/'town.json').read_bytes())
        assert spec['id']==folder and spec['basis']==BASIS
        assert [p['slot'] for p in spec['patches']]==slots
        print('ZIP',folder,','.join(slots),'OK',flush=True)

def loader(case):
    # Reuse P52's exact checker entry without creating files in its work area.
    p52=PREP/'P52'
    tools=runpy.run_path(str(p52/'replay.py'))
    base=tools['compile_loader'](case,[p52/'PackCheck.cs'])
    cmd=[tools['MONO'],'Check.exe',base,case]
    print('C# loader:',sha((p52/'Runtime/Features/townMods/TownModStore.cs').read_bytes()),flush=True)
    subprocess.run(cmd,cwd=case,check=True)
    # Missing or incompatible content invalidates only its package. Restore exact bytes after each case.
    folder=case/'Mods/Towns/jade-koi'
    file=folder/'town.json'
    original=file.read_bytes()
    def reject(change):
        doc=json.loads(original)
        change(doc)
        file.write_bytes(json.dumps(doc).encode())
        try:
            bad=subprocess.run(cmd,cwd=case,capture_output=True)
            assert bad.returncode==1 and b'P52 jade-koi:' not in bad.stdout and b'P52 silk:' in bad.stdout and b'P52 river-silk:' in bad.stdout
        finally:
            file.write_bytes(original)
    reject(lambda d:d.update(basis='0'*64))
    reject(lambda d:d.update(route='bridge'))
    reject(lambda d:d['patches'][0].update(slot='gate'))
    reject(lambda d:d['patches'][0].update(x=20))
    reject(lambda d:d['patches'].__setitem__(0,d['patches'][1]))
    reject(lambda d:d['patches'][1].update(file='other.png'))
    print('P52 rejected 6 altered packages independently; restored:',flush=True)
    subprocess.run(cmd,cwd=case,check=True)

if __name__=='__main__':
    if sys.flags.optimize:
        raise SystemExit('Run without -O')
    TMP.mkdir(exist_ok=True)
    bake()
    subprocess.run(['node',HERE/'browser.mjs'],check=True)
    case=Path(tempfile.mkdtemp(prefix='verify-',dir=TMP))
    unpack(case)
    loader(case)
