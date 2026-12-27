"""Run in the D:/dnf workspace. Never starts a Unity Editor or Player."""
import hashlib, json, os, shutil, struct, subprocess, tempfile, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
BASE = TMP / 'p4-j26'
WORK = TMP / 'p4-prep-p33'
UNITY = Path('D:/Unity/2022.3.62f3/Editor/Data')
MONO = UNITY / 'MonoBleedingEdge/bin/mono.exe'
CSC = UNITY / 'MonoBleedingEdge/lib/mono/4.5/csc.exe'
SHA = 'e5583e7667c51c6ab0ac8c1e48c299563eec8e5d59d4dab7da293f0b5167f00e'
RELEASE = '951819aa3da2fcd8b80f8c0e5279ad5de135cb62fddb27dca48c2ba01bfdb4b6'
MOD = 'Assets/Campaign/Runtime/Features/wardrobe'
PACKS = 'Mods/Skins'


def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def run(args, cwd):
    result = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = result.stdout.decode('utf-8-sig', errors='replace').strip().lstrip('\ufeff').replace('\r','')
    if log:
        print(log, flush=True)
    result.check_returncode()


def stage(work, base):
    manifest = {s[66:]: s[:64] for s in (base/'candidate.sha256').read_text().splitlines()}
    rsp = (base/'compile.rsp').read_text('utf-8-sig').splitlines()
    files = [Path(s.strip('"')).relative_to(base/'Project') for s in rsp if s.endswith('.cs"')]
    assert len(files) == 182
    for name in files:
        src = base/'Project'/name
        assert sha(src) == manifest[name.as_posix()], name
        (work/name).parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, work/name)
    for file in sorted((HERE/'Runtime/Features/wardrobe').glob('SkinMod*.cs*')):
        assert not (work/MOD/file.name).exists()
        shutil.copyfile(file, work/MOD/file.name)
        if file.suffix == '.cs':
            files.append(Path(MOD)/file.name)
    opts = [s for s in rsp if s.startswith('-')]
    (work/'check.rsp').write_text('\n'.join(opts + ['"' + f.as_posix() + '"' for f in files]), 'utf-8-sig')
    run([UNITY/'NetCoreRuntime/dotnet.exe', UNITY/'DotNetSdkRoslyn/csc.dll', '@check.rsp'], work)
    print(work.name, 'Unity 2022.3.62f3 campaign', len(files), 'sources compiled')


def chunk(name, content):
    return struct.pack('>I', len(content)) + name + content + struct.pack('>I', zlib.crc32(name + content))


def png(w=2, h=1, kind=6, extra=b'', raw=None, corrupt=False, interlace=0):
    hdr = struct.pack('>IIBBBBB', w, h, 8, kind, 0, 0, interlace)
    z = zlib.compress(raw if raw is not None else bytes((w*4 + 1)*h))
    if corrupt:
        z = z[:-1] + bytes([z[-1] ^ 1])
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', hdr) + extra + chunk(b'IDAT', z[:4]) + chunk(b'IDAT', z[4:]) + chunk(b'IEND', b'')


def pack(root, name, **fields):
    folder = root/PACKS/name
    folder.mkdir(parents=True)
    obj = dict(schema=1, id=name, name='暮色', actor='swordsman', colors=[{'from':'AABBCC','to':'00ff00'}])
    obj.update(fields)
    (folder/'skin.json').write_text(json.dumps(obj), 'utf-8')
    return folder


def patch(**fields):
    return dict(dict(atlas='idle', basis='1'*64, file='brush.png', cell=1), **fields)


def cases(root):
    folder = root/'mixed'
    pack(folder, 'good')
    for i, fields in enumerate([
        dict(schema=2),dict(schema=True),dict(schema=1.0),dict(id='good'),dict(actor='warrior'),
        dict(colors=[]),dict(colors=None),dict(colors=[{'from':'#ffffff','to':'808080'}]),
        dict(colors=[{'from':'ffffff','to':'008080'},{'from':'FFFFFF','to':'FF0000'}]),
        dict(colors=[{'from':f'{i:06x}','to':'000000'} for i in range(65)]),dict(script='no'),
        dict(colors=[{'from':'000000','to':'000000','level':9}]),dict(patches=None),
        dict(patches=[patch(),patch()]),dict(patches=[patch(cell=i+1) for i in range(33)])
    ]):
        p = pack(folder, 'fields'+str(i), **fields)
        if fields.get('patches'):
            (p/'brush.png').write_bytes(png())
    for i, changes in enumerate([
        dict(cell=0),dict(cell=8193),dict(cell=1.0),dict(atlas='weapon'),dict(atlas='action'),
        dict(script='a'),dict(basis='A'*64),dict(basis=''),dict(file='../brush.png'),dict(file='..\\brush.png'),
        dict(file='C:/brush.png'),dict(file='brush.png:ads'),dict(file='NUL.png'),dict(file='brush.jpg')
    ]):
        p = pack(folder, 'patch'+str(i), patches=[patch(**changes)])
        if 'file' not in changes:
            (p/'brush.png').write_bytes(png())
    for i, bad in enumerate([
        b'\xff',b'{',b'{}',b' '*32769,b'['*60+b']'*60,
        b'{"schema":1,"id":"text5","name":"a","actor":"summoner","colors":[],"schema":1}',
    ]):
        (pack(folder, 'text'+str(i))/'skin.json').write_bytes(bad)
    for i, data in enumerate([
        b'not a png', png() + b'tail', png()[:-1], png()[:-1]+b'\0', png(kind=2), png(interlace=1),
        png(257),png(2,193),png(0),png(raw=b'\x05'+bytes(8)),png(raw=bytes(4000000)),png(raw=b'\x01'),
        png(corrupt=True),png(extra=chunk(b'acTL',bytes(8))),png(extra=chunk(b'tEXt',b'script')),bytes(1048577)
    ]):
        (pack(folder, 'png'+str(i), patches=[patch()])/'brush.png').write_bytes(data)
    (pack(folder,'scripts')/'evil.cs').write_bytes(b'')
    (pack(folder,'unlisted')/'unused.png').write_bytes(png())
    (pack(folder,'subdirectory')/'data').mkdir()
    for i, special in enumerate(['\u00a0{', '\x0c{', '\u200b{']):
        f = pack(folder, f'whitespace{i}')/'skin.json'
        f.write_text(special+f.read_text()[1:], 'utf-8')
    for i, bad_name in enumerate(['<color=green>A', '\u202ereverse', 'n'*33]):
        f = pack(folder, f'name{i}')/'skin.json'
        fields = json.loads(f.read_text())
        fields['name'] = bad_name
        f.write_text(json.dumps(fields),'utf-8')
    p = pack(folder, 'hardlink')/'skin.json'
    os.link(p, root/'hardlink-copy')
    target = pack(root/'outside', 'junction')
    os.symlink(target, folder/PACKS/'junction', target_is_directory=True)
    (pack(folder,'linkedfile',patches=[patch()])/'brush.png').symlink_to(root/'outside.png')
    (root/'outside.png').write_bytes(png())
    (root/'linkroot').mkdir()
    os.symlink(root/'outside/Mods', root/'linkroot/Mods', target_is_directory=True)
    for i in range(65): pack(root/'many','item'+str(i))
    for i in range(9):
        patches = [patch(cell=j+1,file=f'p{j}.png') for j in range(32)]
        p = pack(root/'manyimages',f'pack{i}',patches=patches)
        for info in patches: (p/info['file']).write_bytes(png())
    assert len(list((folder/PACKS).iterdir())) == 64
    (folder/'expected.txt').write_text('63')
    # Five differently filtered copies of a known RGBA scanline. Sub has 4-byte stride.
    row = bytes([255,0,51,127, 9,217,13,46])
    sub = row[:4]+bytes((a-b)%256 for a,b in zip(row[4:],row[:4]))
    avg = bytes((a-(a+b)//2)%256 for a,b in zip(row,bytes(4)+row[:4]))
    raw = b'\0'+row+b'\1'+sub+b'\2'+bytes(8)+b'\3'+avg+b'\4'+bytes(8)
    (root/'expected.rgba').write_bytes(row*5)
    p = pack(root/'pixels','brush',colors=[],patches=[patch(),patch(cell=8192)])
    (p/'brush.png').write_bytes(png(2,5,raw=raw,extra=chunk(b'sRGB',b'\0')))
    f = p/'skin.json'
    f.write_bytes(b'\xef\xbb\xbf' + f.read_bytes())


def replay():
    assert sha(BASE/'candidate.sha256') == SHA and sha(BASE/'release/candidate.sha256') == RELEASE
    WORK.mkdir(exist_ok=True, parents=True)
    run_dir = Path(tempfile.mkdtemp(prefix='run-',dir=WORK))
    print(run_dir.name, SHA, RELEASE)
    for tag,base in [('development',BASE),('release',BASE/'release')]:
        stage(run_dir/tag,base)
    cases(run_dir)
    sample = HERE.parent/'P35'/PACKS
    demo = run_dir/'demo'
    shutil.copytree(sample,demo/PACKS)
    (demo/'profiles').mkdir()
    for name in ['save.json','save.json.bak','save.json.wardrobe']:
        (demo/'profiles'/name).write_bytes(b'synthetic campaign sentinel '+name.encode())
    def snapshot():
        return {f.relative_to(demo): sha(f) for base in (demo/'profiles',demo/PACKS) for f in base.rglob('*') if f.is_file()}
    before = snapshot()
    source = run_dir/'development/Assets/Campaign/Runtime'
    run([MONO,CSC,'-nologo','-out:Verify.exe', HERE/'Verify.cs',source/'Progression/SaveJson.cs',
         *sorted((source/'Features/wardrobe').glob('SkinMod*.cs'))],run_dir)
    run([MONO,'Verify.exe'],run_dir)
    assert snapshot() == before
    print('Unchanged SHA-256 of sample + synthetic save, backup, wardrobe:',len(before),'files')


if __name__ == '__main__':
    replay()
