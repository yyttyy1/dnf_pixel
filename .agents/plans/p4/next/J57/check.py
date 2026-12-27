"""Read G08's tested source snapshot and J16 art; apply and probe only in p4-j57."""
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import tempfile

from PIL import Image
from art import HERE, SHEET, KEYS, sheet

TMP = HERE.parents[3] / 'tmp'
PRIVATE = TMP / 'p4-j57'
G08 = HERE.parent / 'G08'
SNAPSHOT = TMP / 'p4-g08/run-lg07hkf4'
PAGE = Path('Assets/Campaign/Runtime/Features/forge/ForgePage.cs')
ITEMS = SHEET.with_name('items.png')
META = SHEET.with_suffix('.png.meta')


def text(p):
    return p.read_text(encoding='utf-8-sig')


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def csv_rows(p):
    return list(csv.DictReader(text(p).splitlines()))


def prepare(work):
    assert digest(G08/'evidence.sha256')=='0b42c8ea9b69e62a91239ceaf8b0b04016251c793c26286448f5f96b7706de82'
    for line in text(G08/'evidence.sha256').splitlines():
        checksum, name = line.split('  ', 1)
        assert digest(G08/name) == checksum, name
    for line in text(G08/'changes.sha256').splitlines():
        checksum, name = line.split('  ', 1)
        assert digest(SNAPSHOT/name) == checksum, name
    files = [*sorted((SNAPSHOT/'Assets').rglob('*.cs')), SNAPSHOT/'Assets/Data/Campaign.json']
    for src in files:
        dest = work/src.relative_to(SNAPSHOT)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    j16 = TMP/'p4-j16/Project'
    assert digest(work/PAGE) == digest(j16/PAGE) == '6513a4911224d4e95825545910495b54eb190f1e6eedfa3d9cd39ca6cca9e2a1'
    shutil.copytree(HERE/'Assets',work/'Assets',dirs_exist_ok=True)
    shutil.copyfile(j16/ITEMS,work/ITEMS)
    assert digest(work/ITEMS) == '153e1405d64cb8447bb37b0e6aec9647a4ed802be76252bd5655410bf6ebd12e'
    subprocess.run(['git','apply','--no-index','--whitespace=error',str(HERE/'J57.patch')],check=True,
                   cwd=work,env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(PRIVATE)))
    print('G08 snapshot + J57 patch applied:',len(files)-1,'production C# files')


def artwork(work):
    entries = csv_rows(G08/'weapons.csv')
    ids = [row['itemId'] for row in entries]
    assert ids == list(KEYS) == [row['visualId'] for row in entries]
    assert ids == [r['itemId'] for r in csv_rows(HERE.parent/'J46/visuals.csv') if r['rig']=='key_c3']
    props = json.loads(text(HERE.parent/'J48/index.json'))['weapons']
    assert [(r['id'],r['name']) for r in props if r['id']!='none'] == [(r['itemId'],r['name']) for r in entries]
    new = Image.open(work/SHEET)
    old = Image.open(work/ITEMS).convert('RGBA')
    assert new.mode=='RGBA' and new.size==(96,24) and new.tobytes()==sheet().tobytes()
    assert set(new.get_flattened_data()) <= set(old.get_flattened_data())
    assert {color[3] for count,color in new.getcolors()} == {0,255}
    def cell(im, i):
        x, y = (i*24)%im.width, (i*24)//im.width*24
        return im.crop((x,y,x+24,y+24))
    signatures = {cell(old,i).getchannel('A').tobytes() for i in range(4)}
    all_tiles = {cell(old,i).tobytes() for i in range(31)}
    for i, item in enumerate(ids):
        tile = cell(new,i)
        assert tile.getbbox()==(1,1,23,23), item
        all_tiles.add(tile.tobytes())
        signatures.add(tile.getchannel('A').tobytes())
        print(item, 'x='+str(24*i), 'opaque='+str(tile.getchannel('A').histogram()[255]))
    assert len(signatures)==8 and len(all_tiles)==35
    meta = text(work/META)
    for setting in ['enableMipMap: 0','filterMode: 0','wrapU: 1','wrapV: 1','nPOTScale: 0','alphaUsage: 1']:
        assert setting in meta, setting
    assert meta.count('textureCompression: 0')==meta.count('buildTarget:')==4
    print('G08/J46/J48 aligned; J14 palette; 35 unique tiles, 8 distinct weapon silhouettes')


def probe(work):
    page = text(work/PAGE)
    fields = page[page.index('        Texture2D forgeTiles'):page.index('        GUIStyle forgeText')]
    method = page[page.index('        void ForgeTile('):page.index('        void DrawForge(')]
    shim = text(HERE/'Probe.cs').replace('    // INSERT_FORTILE', fields+method)
    source = text(G08/'Check.cs')
    hook = 'var book=new ForgeBook(s);'
    assert source.count(hook)==1
    source = source.replace(hook, hook+'\n        IconProbe.Check(job,book,s.Catalog.Config,Staff);')
    (work/'Check.cs').write_bytes((source+'\n'+shim).encode())
    run_path(str(G08/'check.py'))['compile_and_run'](work)
    for name in ('weapons.csv','checks.csv','levels.csv'):
        assert digest(work/name) == digest(G08/name), name
    print('G08 ledger unchanged:',len(csv_rows(work/'checks.csv')),'checks')
    for name in (PAGE,SHEET,META):
        print(digest(work/name), name.as_posix(), sep='  ')


if __name__=='__main__':
    PRIVATE.mkdir(parents=True,exist_ok=True)
    assert PRIVATE.resolve()==PRIVATE
    project = Path(tempfile.mkdtemp(dir=PRIVATE,prefix='probe-'))
    print(project, flush=True)
    prepare(project)
    artwork(project)
    probe(project)
