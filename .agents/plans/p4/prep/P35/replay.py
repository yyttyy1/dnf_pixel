"""Rebuild presentation assets, exercise the real local page, verify ZIP contents and bad examples."""
import copy
import io
import json
import subprocess
import sys
from zipfile import ZipFile
from PIL import Image
from atlas import ART, ATLAS, HERE, SKINS, sha
from check import load, verify

BASE=ART.parents[3]
TMP=BASE.parent/'p4-prep-p35'
PIN='e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'


def inputs():
    source=BASE/'candidate.sha256'
    assert sha(source)==PIN,'Expected the J26 development manifest'
    pinned={line[66:]:line[:64] for line in source.read_text('utf8').splitlines()}
    files=[ART/'court/field.png']
    for actor,books in ATLAS.items():
        for subdir in books.values():
            files.append(ART/subdir/'index.json')
            files.extend(sorted((ART/subdir).glob('page*.png')))
    for file in files:
        path=file.relative_to(BASE/'Project').as_posix()
        assert sha(file)==pinned[path],path
    print('J26 verified',len(files),'input files',PIN,flush=True)


def rejects():
    folder=SKINS/'ember-maple'
    spec, _=load(folder)
    files={f.name:f.read_bytes() for f in folder.glob('*.png')}
    def failed(title,change,expected):
        data=copy.deepcopy(spec)
        images=dict(files)
        change(data,images)
        try:
            verify(folder.name,json.dumps(data).encode(),images)
        except ValueError as err:
            assert expected in str(err),(title,err)
            print('reject',title,flush=True)
        else:
            raise AssertionError(title)
    def paint(files,small):
        im=Image.new('RGBA',(1,1) if small else (57,108),'red')
        out=io.BytesIO();im.save(out,'PNG');files['angled-5.png']=out.getvalue()
    failed('folder mismatch',lambda d,f:d.update(id='other'),'目录同名')
    failed('unknown property',lambda d,f:d.update(attack=200),'字段错误')
    failed('bad color',lambda d,f:d['colors'][0].update(to='#ffffff'),'六位 RGB')
    failed('duplicate dye',lambda d,f:d['colors'].append(d['colors'][0]),'源色重复')
    failed('wrong atlas',lambda d,f:d['patches'][0].update(atlas='action'),'职业不符')
    failed('old atlas version',lambda d,f:d['patches'][0].update(basis='0'*64),'图集版本')
    failed('weapon',lambda d,f:d['patches'][0].update(cell=1),'图层')
    failed('hand',lambda d,f:d['patches'][0].update(cell=11),'图层')
    failed('duplicate tone family',lambda d,f:d['patches'][1].update(cell=6),'同一组')
    failed('wrong size',lambda d,f:paint(f,True),'尺寸')
    failed('overpaint face',lambda d,f:paint(f,False),'衣料遮罩')
    failed('missing image',lambda d,f:f.pop('angled-5.png'),'缺图')
    failed('extra file',lambda d,f:f.update(note=b'abc'),'多余文件')


def exported(file,expected):
    with ZipFile(TMP/file) as z:
        assert not z.testzip()
        prefix=f'Mods/Skins/{expected}/'
        assert all(n.startswith(prefix) for n in z.namelist())
        entries={n[len(prefix):]:z.read(n) for n in z.namelist()}
        assert len(entries)==len(z.namelist())
    manifest=entries.pop('skin.json')
    spec,_=verify(expected,manifest,entries)
    if expected=='jade-maple':
        assert {obj['to'] for obj in spec['colors'][6:8]}=={'288557'}
        for name,data in entries.items():
            orig=(SKINS/'ember-maple'/name).read_bytes()
            if name.startswith('back-'):
                assert data==orig
            else:
                a,b=(Image.open(io.BytesIO(raw)) for raw in (orig,data))
                assert a.getchannel('A').tobytes()==b.getchannel('A').tobytes()
                assert a.tobytes()!=b.tobytes() and b'\x28\x85\x57\xff' in b.tobytes()
    else:
        assert manifest==(SKINS/expected/'skin.json').read_bytes()
        assert all(data==(SKINS/expected/name).read_bytes() for name,data in entries.items())
    print('ZIP OK',file,expected,len(entries),'patches')


if __name__=='__main__':
    inputs()
    rejects()
    subprocess.run([sys.executable,'-B',HERE/'build.py'],check=True)
    subprocess.run(['node',HERE/'browser.mjs'],check=True)
    for path,key in [('sword.zip','ember-maple'),('mage.zip','lilac-orbit'),('edited.zip','jade-maple')]:
        exported(path,key)
