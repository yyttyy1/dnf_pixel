"""V15 isolated join. Never patch the scene project, a candidate or a previous release."""
from hashlib import sha256
from pathlib import Path
import argparse, ast, csv, re, runpy, tempfile

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
TMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')
ADV = RT / 'Adventure'
TEX = Path('Assets/Resources/P4/beast4/court-verdict.png.meta')
ART = TEX.parent.parent / 'mirror'
SOUNDS = Path('Assets/Resources/CampaignSounds')


def private(project):
    root = Path(project).absolute()
    owners = ('p4-prep-p85', 'p4-prep-p86', 'p4-prep-p87', 'p4-prep-p88', 'p4-v15-join')
    if (root.name != 'Project' or root.resolve(strict=True) != root or
            not any(root.is_relative_to(TMP / name) for name in owners) or
            (root / ADV).resolve(strict=True) != root / ADV or
            any((p / 'candidate.sha256').exists() for p in [root, *root.parents] if p.is_relative_to(TMP))):
        raise ValueError('Requires an independent, unfrozen V15 working Project')
    return root


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError('Input changed: ' + str(path))
    return data


def inspect(path):
    if path.resolve() != path or path.is_symlink() or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1)):
        raise ValueError('Shared or invalid destination: ' + str(path))


def meta(name, template, package='P48'):
    guid = sha256(('dnf_pixel:' + package + ':' + name).encode()).hexdigest()[:32]
    if len(re.findall(rb'guid: [a-f0-9]{32}', template)) < 1:
        raise ValueError('Missing importer guid')
    return re.sub(rb'guid: [a-f0-9]{32}', ('guid: ' + guid).encode(), template, count=1)


def install_mirror(project):
    """Standalone P48/P64 layer, after P88.common(project, 15)."""
    from PIL import Image
    from io import BytesIO
    root = private(project)
    pins = checked(PREP / 'P48/inputs.sha256', '03dd4083bd0e34f6cba6d078f1818f392a6d8f54c6e866530c888fea6094ac03')
    for name, anchor in [('FerryHud', 'partial void RegisterMirror();'), ('Campaign', 'SideStore Sides')]:
        if (root / ADV / (name + '.cs')).read_text('utf8').count(anchor) != 1:
            raise ValueError('Requires P56 and P57, anchor: ' + anchor)
    template = (root / TEX).read_bytes()
    for flag in (b'enableMipMap: 0', b'filterMode: 0', b'nPOTScale: 0', b'textureCompression: 0'):
        if flag not in template:
            raise ValueError('Bad P4 texture template')
    dims = {'Artisan.png': (640, 88), 'MirrorHall.png': (640, 360), 'MirrorLayers.png': (768, 192)}
    if (root / ART).exists():
        raise FileExistsError(root / ART)
    stub = b'fileFormatVersion: 2\nguid: ' + b'0' * 32 + b'\n'
    batch = {root / ART.with_suffix('.meta'): meta(ART.name, stub + b'folderAsset: yes\n')}
    for row in pins.decode().splitlines():
        pin, name = row.split('  ', 1)
        if not name.startswith(('P48/Runtime/', 'P48/Join/', 'P48/Art/', 'P64/Art/')):
            continue
        data = checked(PREP / name, pin)
        file = Path(name).name
        art = file in dims
        if art:
            with Image.open(BytesIO(data)) as im:
                if im.format != 'PNG' or im.size != dims[file] or (file != 'MirrorHall.png' and
                        im.convert('RGBA').getchannel('A').getextrema() != (0, 255)):
                    raise ValueError('Invalid mirror art: ' + file)
        dest = root / (ART if art else ADV) / file
        batch[dest] = data
        batch[dest.with_name(file + '.meta')] = meta(file, template if art else stub)
    for path in batch:
        inspect(path)
        if path.exists():
            raise FileExistsError(path)
    (root / ART).mkdir()
    for path, data in batch.items():
        with path.open('xb') as out:
            out.write(data)
    return list(batch)


def transact(project, operation, keys):
    """Run dependent layers against a detached subset. Refuse *all* changes on any conflict."""
    root = private(project)
    originals, batch = {}, {}
    with tempfile.TemporaryDirectory(prefix='mir-', dir=root.parent) as work:
        stage = Path(work) / 'Project'
        for key in sorted(set(keys)):
            src = root / key
            inspect(src)
            originals[key] = src.read_bytes()
            (stage / key).parent.mkdir(parents=True, exist_ok=True)
            (stage / key).write_bytes(originals[key])
        operation(stage)
        for file in sorted(stage.rglob('*')):
            if file.is_dir():
                continue
            inspect(file)
            key = file.relative_to(stage)
            data = file.read_bytes()
            if originals.get(key) != data:
                batch[key] = data
        for key in originals.keys() | batch.keys():
            target = root / key
            inspect(target)
            if not (stage / key).is_file() or (target.read_bytes() if target.exists() else None) != originals.get(key):
                raise ValueError('Collision or concurrent edit: ' + str(key))
    for key, data in batch.items():
        target = root / key
        target.parent.mkdir(exist_ok=True, parents=True)
        with target.open('wb' if key in originals else 'xb') as out:
            out.write(data)
    return [root / k for k in batch]


def edits(root, name, pairs):
    file = root / ADV / (name + '.cs')
    data = file.read_bytes()
    nl = b'\r\n' if b'\r\n' in data else b'\n'
    def encode(text): return text.encode().replace(b'\n', nl)
    for old, new in pairs:
        if data.count(encode(old)) != 1:
            raise ValueError('Stale anchor in ' + name + ': ' + old)
        data = data.replace(encode(old), encode(new))
    file.write_bytes(data)


def review(stage):
    for pack, pin in [('P50', 'f493c2df67d237c61f2535b77f559bd8ff3d74779c81e1347bf9a4f1c219f1d9'),
                      ('P69', '9d444615cca3ed9953283d98acb246e4bfad7b58a2ad7e46e25a2ae03b1bd51b')]:
        rows = checked(PREP / pack / 'evidence.sha256', pin)
        for row in rows.decode().splitlines():
            digest, name = row.split('  ', 1)
            if name.startswith(('Runtime/', 'Wav/', 'wire.py', 'bank.csv')):
                checked(PREP / pack / name, digest)
    runpy.run_path(str(PREP / 'P50/wire.py'))['apply'](stage)
    # P69's installer has a different ownership scope. Read only the pinned, literal
    # MirrorVisit hunks as data; bind the shared mixer here so other banks survive.
    audio = PREP / 'P69'
    syntax = ast.parse((audio / 'wire.py').read_bytes())
    hunks = [tuple(ast.literal_eval(a) for a in call.args[1:]) for call in ast.walk(syntax)
             if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == 'edit'
             and isinstance(call.args[0], ast.Constant) and call.args[0].value == 'MirrorVisit']
    if len(hunks) != 9:
        raise ValueError('Incomplete P69 view hunks')
    edits(stage, 'MirrorVisit', hunks)
    listener = stage / ADV / 'MirrorSounds.cs'
    listener.write_bytes((audio / 'Runtime' / listener.name).read_bytes())
    listener.with_suffix('.cs.meta').write_bytes(meta(listener.name, b'fileFormatVersion: 2\nguid: ' + b'0'*32 + b'\n', 'P69'))
    template = (stage / SOUNDS / 'UiConfirm.wav.meta').read_bytes()
    bank = (stage / ADV / 'SoundBank.cs').read_text('utf8')
    ranks = ''
    for row in csv.DictReader((audio / 'bank.csv').read_text('utf8').splitlines()):
        cue = row['id']
        if '"' + cue + '"' in bank or not re.fullmatch('(?:Ui)?Mirror[A-Za-z]+', cue):
            raise ValueError('Invalid or duplicate sound: ' + cue)
        dest = stage / SOUNDS / (cue + '.wav')
        with dest.open('xb') as out:
            out.write(checked(audio / 'Wav' / dest.name, row['sha256']))
        dest.with_suffix('.wav.meta').write_bytes(meta(dest.name, template, 'P69'))
        ranks += f'            "{cue}" => ({int(row["rank"])}, {int(row["ms"])}),\n'
    anchor = '            _ => (4,0)'
    edits(stage, 'SoundBank', [(anchor, ranks + anchor)])
    anchor = 'else if (item.id=="StopPreview")'
    edits(stage, 'CampaignSounds', [(anchor, 'else if (item.id=="StopMirror") MirrorSounds.Stop(mixer);\n                    ' + anchor)])
    anchor = 'if (ms==0) return false;'
    edits(stage, 'CampaignMixer', [(anchor, anchor + '\n            if (!MirrorSounds.TakeVoice(this,id)) return false;')])


def install_review(project):
    keys = [ADV / (n + '.cs') for n in ('MirrorVisit', 'MirrorFrame', 'CampaignSounds', 'CampaignMixer', 'SoundBank')]
    keys.extend(RT / 'Combat' / (n + '.cs') for n in ('SwordForms', 'OrderBattle', 'BattleSimulation'))
    return transact(project, review, keys + [SOUNDS / 'UiConfirm.wav.meta'])


def dojo(stage):
    for src in sorted((HERE / 'Runtime').glob('*.cs')):
        dest = stage / ADV / src.name
        with dest.open('xb') as out:
            out.write(src.read_bytes())
        with dest.with_suffix('.cs.meta').open('xb') as out:
            out.write(meta(dest.name, b'fileFormatVersion: 2\nguid: ' + b'0'*32 + b'\n', 'P85'))
    edits(stage, 'CampaignTown', [
        ('if (!journal) OfferRange();', 'if (!journal) { OfferRange(); OfferMirrorLesson(); }'),
        ('if (ActiveSite == "dojo" && PickRange(item.option)) return;',
         'if (ActiveSite == "dojo" && (PickRange(item.option) || PickMirrorLesson(item.option))) return;')])
    edits(stage, 'FerryHud', [('world.PreferKite = () =>', 'game.TryLesson = world.TryMirrorLesson;\n            world.PreferKite = () =>')])
    edits(stage, 'FerryDriver', [('Ferries.Close();', 'Ferries.Close();\n            if (Quay == null) { ReturnFromLesson(failed); return; }')])
    edits(stage, 'WorldDriver', [('internal void Freeze()\n        {',
           'internal void Freeze()\n        {\n            (Ferries.Visit as IMirrorFence)?.ClearEdges();')])
    edits(stage, 'MirrorVisit', [
        ('if (keys.IsPressed(Interact)) payment=store.Pending', 'if (RetryWrite()) payment=store.Pending'),
        ('if (keys.IsPressed(Pause)) return FerryExit.Quay;', 'if (backClick || keys.IsPressed(Pause)) return FerryExit.Quay;'),
        ('if (payment!=SideResult.Retry && store?.Pending!=true)',
         'DrawExitHelp(payment==SideResult.Retry || store?.Pending==true);\n                if (payment!=SideResult.Retry && store?.Pending!=true)'),
        ('hud.Key(Pause)+" 返埠"', 'hud.Key(Pause)+(hud.world.Quay==null ? " 返回道场" : " 返埠")'),
        ('hud.Key(Interact)+" 回镇"', 'hud.Key(Interact)+(hud.world.Quay==null ? " 返回道场" : " 回镇")')])


def combined(stage):
    install_mirror(stage)
    review(stage)
    runpy.run_path(str(PREP / 'P86/join.py'))['apply'](stage)
    runpy.run_path(str(PREP / 'P87/wire.py'))['apply'](stage)
    dojo(stage)


def apply(project):
    root = private(project)
    if (root / ART).exists() or (root / ADV / 'MirrorVisit.cs').exists():
        raise ValueError('Use a fresh copy; P48/P64 are part of P85')
    for file, anchor in [(ADV / 'M4Game.cs', 'SideStore(game.Service, RosterId, 15)'),
                         (RT / 'Features/roster/RosterHud.cs', 'DrawKeepsakeName();')]:
        if (root / file).read_text('utf8').count(anchor) != 1:
            raise ValueError('Requires P88.common for v15: ' + anchor)
    keys = [p.relative_to(root) for p in (root / RT).rglob('*.cs')]
    return transact(project, combined, keys + [TEX, SOUNDS / 'UiConfirm.wav.meta'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    print('P85 changed paths:', len(apply(parser.parse_args().project)))
