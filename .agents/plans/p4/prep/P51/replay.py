"""Run P51 sidecar, sprite and interaction probes on an isolated checked copy."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from PIL import Image
sys.dont_write_bytecode = True
from verify_packs import (HERE, BASE, TMP, RT, RES, P33, PREP, IDLE, SLOTS, MONO, UNITY,
                          sha, manifest, trusted, compile_probe)
import apply

WORK = TMP / 'p4-prep-p51'
P62 = PREP / 'P62/atlas/06A.png'
GUARD = 'fab6093fbebdfdb57e44e2b034139333352d95fc0f0e03b9c56b975173dbc9fb'
SAMPLE = PREP / 'P65/Mods/Residents/ginkgo-tea'
LIB = Path('Mods/Residents')


def build(work):
    locks = manifest()
    project = work / 'Project'
    rsp = (BASE / 'compile.rsp').read_text('utf-8-sig').splitlines()
    files = [Path(line.strip('"')).relative_to(BASE / 'Project') for line in rsp if line.endswith('.cs"')]
    assert len(files) == 182
    required = list(files)
    # P34 bakes cloth tables from these exact pages. No other J26 content is staged.
    for rel in json.loads((PREP / 'P34/j26.json').read_text('utf-8')):
        name = Path(rel)
        required.append(name)
        for page in (BASE / 'Project' / name.parent).glob('page*.png*'):
            required.append(page.relative_to(BASE / 'Project'))
    required.extend(IDLE / (skin + '.png') for skin in SLOTS.values())
    for name in sorted(set(required)):
        src = trusted(BASE / 'Project', locks, name)
        (project / name.parent).mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, project / name)
    print('J26 verified inputs', len(set(required)), flush=True)
    shutil.copytree(P33, project / RT / 'Features/wardrobe', dirs_exist_ok=True)
    subprocess.run([sys.executable, '-X', 'utf8', '-B', PREP / 'P34/apply.py', project], cwd=work, check=True)
    apply.apply(project)
    sources = sorted((project / RT).rglob('*.cs'))
    opts = [line for line in rsp if line.startswith('-')]
    (work / 'compile.rsp').write_text('\n'.join(opts + ['"' + str(file) + '"' for file in sources]), 'utf-8-sig')
    subprocess.run([UNITY / 'NetCoreRuntime/dotnet.exe', UNITY / 'DotNetSdkRoslyn/csc.dll', '@compile.rsp'],
                   cwd=work, check=True)
    print('Compiled J26 + P33/34 + P51', len(sources), 'C#9 files', flush=True)
    assert sha(P62) == GUARD
    shutil.copyfile(P62, project / IDLE / '06A.png')
    return project


def stage():
    WORK.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix='run-', dir=WORK))
    print(run, flush=True)
    return run, build(run)


def fixtures(work, project, festival):
    work.mkdir()
    mods = work / 'data' / LIB
    mods.mkdir(parents=True)
    frames = [f'f{i:02d}.png' for i in range(24)]
    slots = list(SLOTS.items()) + ([('guard', '06A')] if festival else [])
    for npc, skin in slots:
        native = project / IDLE / (skin + '.png')
        id_ = 'trial-' + skin.lower()
        folder = mods / id_
        if npc == 'granny':
            folder = mods / SAMPLE.name
            shutil.copytree(SAMPLE, folder)
        else:
            folder.mkdir()
            manifest = dict(schema=1, id=id_, name='试装', resident=npc, skin=skin, action='idle', basis=sha(native), frames=frames)
            (folder / 'resident.json').write_text(json.dumps(manifest), 'utf-8')
            with Image.open(native) as image:
                # Synthetic color change; comparing every row against a Pillow composite detects flips and reordering.
                r, g, b, a = image.split()
                edited = Image.merge('RGBA', (b, g, r, a))
                for i, name in enumerate(frames):
                    edited.crop((i * 64, 0, i * 64 + 64, 64)).save(folder / name)
        target = Image.new('RGBA', (1536, 64))
        for i, name in enumerate(frames):
            with Image.open(folder / name) as image:
                target.paste(image, (i * 64, 0))
        with Image.open(native) as image:
            assert target.getchannel('A').tobytes() == image.getchannel('A').tobytes()
            assert target.tobytes() != image.tobytes()
        (work / (skin + '.raw')).write_bytes(target.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes())

    invalid = work / 'invalid' / LIB
    shutil.copytree(SAMPLE, invalid / SAMPLE.name)

    def bad(tag, **fields):
        place = invalid / tag
        shutil.copytree(SAMPLE, place)
        spec = place / 'resident.json'
        obj = json.loads(spec.read_bytes())
        obj.update(id=tag)
        obj.update(fields)
        spec.write_text(json.dumps(obj), 'utf-8')
        return place

    for i, fields in enumerate([
            dict(schema=True), dict(schema=1.0), dict(schema=2), dict(id='elsewhere'), dict(resident='guard'),
            dict(resident='Granny'), dict(skin='03A'), dict(action='walk'), dict(basis='0' * 64),
            dict(rewards=5), dict(name='<tag>'), dict(name='\u202etest'), dict(frames=frames[:-1]),
            dict(frames=frames[::-1]), dict(frames=['../f00.png'] + frames[1:]), dict(frames=frames[:23] + ['f22.png'])]):
        bad(f'case-{i:02d}', **fields)
    f = bad('duplicate') / 'resident.json'
    f.write_text('{"schema":1,' + f.read_text('utf-8')[1:], 'utf-8')
    (bad('missing') / frames[-1]).unlink()
    (bad('script') / 'extra.cs').write_text('never executed')
    (bad('extra') / 'unused').mkdir()
    (bad('bad-crc') / frames[-1]).write_bytes((SAMPLE / frames[-1]).read_bytes()[:-1])
    (bad('huge') / frames[0]).write_bytes(bytes(65537))
    Image.new('RGBA', (128, 32)).save(bad('size') / frames[-1])
    Image.new('RGBA', (64, 64)).save(bad('blank') / frames[-1])
    with Image.open(SAMPLE / frames[11]) as image:
        image.putpixel((0, 0), (0, 0, 0, 1))
        image.save(bad('alpha') / frames[11])
    (work / 'linked.png').hardlink_to(bad('linked') / frames[4])
    (invalid / 'redirect').symlink_to(mods / SAMPLE.name, target_is_directory=True)
    (work / 'invalid/count.txt').write_text(str(len(list(invalid.iterdir())) - 1), 'ascii')
    for i in range(33):
        (work / 'overflow' / LIB / str(i)).mkdir(parents=True)
    for name in ('profiles/save.json', 'profiles/save.json.bak', 'settings/skins.json'):
        file = work / 'data' / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text('synthetic ' + name)


def test(run, project, festival):
    path = run / ('with-06A' if festival else 'default')
    fixtures(path, project, festival)
    compile_probe(path, 'Probe.cs', GUARD if festival else None, project)
    def snapshot():
        return {f.relative_to(path): sha(f) for f in (path / 'data').rglob('*') if f.is_file() and 'settings/residents/' not in f.as_posix()}
    before = snapshot()
    subprocess.run([MONO, 'probe.exe', *(['festival'] if festival else [])], cwd=path, check=True)
    assert before == snapshot()
    print('PASS samples and synthetic profiles/skins unchanged:', len(before), flush=True)


def contact(run, project):
    preview = Image.new('RGB', (64 * 7, 64 * 2), '#29273b')
    for i, skin in enumerate([*SLOTS.values(), '06A']):
        original = Image.open(project / IDLE / (skin + '.png'))
        loaded = Image.frombytes('RGBA', (1536, 64), (run / 'with-06A' / (skin + '.display')).read_bytes())
        for row, strip in enumerate((original, loaded.transpose(Image.Transpose.FLIP_TOP_BOTTOM))):
            sprite = strip.crop((0, 0, 64, 64))
            preview.paste(sprite, (64 * i, 64 * row), sprite)
        original.close()
    preview.resize((1344, 384), Image.Resampling.NEAREST).save(run / 'comparison.png')


if __name__ == '__main__':
    if sys.flags.optimize:
        raise ValueError('Assertions required')
    folder, project = stage()
    for festival in (False, True):
        test(folder, project, festival)
    contact(folder, project)
