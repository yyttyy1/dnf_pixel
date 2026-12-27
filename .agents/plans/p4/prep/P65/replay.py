"""Rebuild into scratch, exercise file://, then load real downloads through P51."""
import json
import shutil
import subprocess
import sys
from zipfile import ZipFile

from PIL import Image

from build import HERE, TEMP, DESIGNS, bake, inputs, sha


def probe(root, accepted, issues=0):
    proc = subprocess.run([sys.executable, '-B', '-X', 'utf8', HERE.parent/'P51/verify_packs.py', root, TEMP],
                          stdout=subprocess.PIPE, encoding='utf8')
    print(proc.stdout.lstrip('\ufeff'), end='')
    assert proc.returncode == (1 if issues else 0)
    assert f'P51 accepted={accepted} issues={issues}' in proc.stdout


def check_download(root, actor, skin, ident, name, reference, data):
    prefix = f'Mods/Residents/{ident}/'
    files = [f'f{i:02}.png' for i in range(24)]
    dest = root / prefix
    dest.mkdir(parents=True)
    with ZipFile(root / (ident+'.zip')) as z:
        assert z.namelist() == [prefix+f for f in ['resident.json', *files]]
        for file in ['resident.json', *files]:
            assert z.getinfo(prefix+file).file_size <= (32768 if file=='resident.json' else 65536)
            (dest/file).write_bytes(z.read(prefix+file))
    assert json.loads((dest/'resident.json').read_text('utf8')) == dict(
        schema=1, id=ident, name=name, resident=actor, skin=skin, action='idle', basis=sha(data), frames=files)
    for i,file in enumerate(files):
        with Image.open(dest/file) as frame:
            assert frame.mode=='RGBA' and frame.size==(64,64)
            assert frame.tobytes()==reference.crop((64*i,0,64*i+64,64)).tobytes(), (ident,file)


def run():
    assert __debug__, 'Run without -O'
    _,_,sheets = inputs()
    scratch = subprocess.check_output(['node', HERE/'browser.mjs'], encoding='utf8').strip()
    root = TEMP / scratch
    assert root.resolve().parent == TEMP.resolve() and root.name.startswith('replay-')
    print('Edge file://: 144 comparisons, switch/reset, 11 rejected titles/IDs, 4 rejected imports, 390px, no page errors')
    rebuilt = root/'rebuilt'
    bake(rebuilt)
    for file in rebuilt.rglob('*'):
        if file.is_file():
            assert file.read_bytes()==(HERE/file.relative_to(rebuilt)).read_bytes(),file
    print('J26 + P35 + P51 pins checked; regenerated assets and sample identical')
    probe(HERE,1)
    collection = Image.open(rebuilt/'collection.png')
    for row,(actor,skin,_,ident,name,_) in enumerate(DESIGNS):
        art = collection.crop((0,64*row,1536,64*row+64))
        check_download(root,actor,skin,ident,name,art,sheets[skin])
    assert (root/'03B-idle.png').read_bytes()==sheets['03B']
    assert Image.open(root/'03B-art.png').tobytes()==collection.crop((0,0,1536,64)).tobytes()
    custom = Image.open(root/'03B-idle.png').convert('RGBA')
    custom.putpixel((29,18),(92,104,200,255))
    check_download(root,'granny','03B','blue-tea','蓝茶',custom,sheets['03B'])
    print('7 browser ZIPs: paths, CRC, manifests and decoded RGBA match 168 reference frames')
    probe(root,7)

    # Failure is confined to each damaged package. Put the original bytes back and reload.
    packs = root/'Mods/Residents'
    tail = packs/'blue-tea/f23.png'
    bad = packs/'rowan-guard/resident.json'
    wrong = packs/'tide-glass/f00.png'
    originals = {p:p.read_bytes() for p in [tail,bad,wrong]}
    tail.unlink()
    bad.write_text(bad.read_text('utf8').replace('"06B"','"06A"'), encoding='utf8')
    shutil.copyfile(packs/'ginkgo-tea/f00.png', wrong)
    probe(root,4,3)
    for p,raw in originals.items():
        p.write_bytes(raw)
    probe(root,7)
    print('Restored all 7. Artifacts:', root.name)


if __name__=='__main__':
    run()
