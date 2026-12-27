"""Build the isolated P106 sample in a fresh private copy; never modify --project."""
import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path
from hashlib import sha256

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[3] / 'tmp/p4-prep-p106'
J30 = WORK.parent / 'p4-j30'
RT = Path('Assets/Campaign/Runtime')
EXTRA = RT / 'Features/P106'
GUARD = 'DEVELOPMENT_BUILD && P106_STONE_SAMPLES'
EDITOR = Path('D:/Unity/2022.3.62f3/Editor/Data')
BASE = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
OPTIONS = '9107d45210eb2be25707585963ce767fc0bfe8dc340d5ffbe78173d238577261'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def patch(raw):
    edits = {
        '            Panel(363,107,554,506);': '            if (StonePauseHud()) return;',
        '                if (key==Pause) PausePick(0);': '                if (StonePauseKey(key,d)) return true;',
    }
    nl = b'\r\n' if b'\r\n' in raw else b'\n'
    for line, hook in edits.items():
        anchor = line.encode() + nl
        require(raw.count(anchor) == 1 and hook.encode() not in raw, 'SettingsHud conflict: ' + line)
        raw = raw.replace(anchor, nl.join([('#if ' + GUARD).encode(), hook.encode(), b'#endif', anchor]))
    return raw


def stage(source, folder, record):
    hashes = {}

    def take(path, name, pin=None):
        data = path.read_bytes()
        digest = sha256(data).hexdigest()
        require(not pin or pin == digest, 'Input drift: ' + name)
        hashes[name] = digest
        return data

    manifest = take(J30/'candidate.sha256', 'J30/candidate.sha256', BASE)
    opts = take(J30/'compile.rsp', 'J30/compile.rsp', OPTIONS).decode('utf-8-sig').splitlines()
    paths = {n:h for h,n in (r.split('  ', 1) for r in manifest.decode().splitlines())
             if n.startswith(RT.as_posix() + '/') and n.endswith('.cs')}
    require(set(paths) == {f.relative_to(source).as_posix() for f in (source/RT).rglob('*.cs')},
            'Unexpected runtime source list; use a clean J30 work copy')
    files = {Path(n):take(source/n, 'J30/'+n, h) for n,h in paths.items()}
    hud = RT/'Adventure/SettingsHud.cs'
    patched = patch(files[hud])
    for number in [54, 71, 102, 103, 104, 106]:
        root = HERE.parent / f'P{number}/Runtime'
        src = [root/'Conversion.cs'] if number == 54 else sorted(root.glob('*.cs'))
        require(src, root)
        for origin in src:
            name = origin.relative_to(HERE.parent).as_posix()
            data = take(origin, name).decode('utf-8-sig')
            dest = EXTRA / origin.name
            require(dest not in files, 'Conflicting type file: ' + name)
            files[dest] = f'#if {GUARD}\n{data}\n#endif\n'.encode()
    for name in ['Check.cs', 'run.py']:
        take(HERE/name, 'P106/'+name)
    fingerprint = ''.join(f'{hashes[k]}  {k}\n' for k in sorted(hashes)).encode()
    if not record:
        require((HERE/'inputs.sha256').read_bytes() == fingerprint, 'Unreviewed input drift')
    files[hud] = patched
    project = folder/'Project'
    for path,data in files.items():
        target = project/path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as out:
            out.write(data)
    # Prove that a second application cannot silently install a second menu entry.
    try:
        patch(patched)
    except ValueError:
        pass
    else:
        raise AssertionError('duplicate hook was accepted')
    return fingerprint, [s for s in opts if s.startswith('-') and s != '-define:DEVELOPMENT_BUILD']


def invoke(folder, *args):
    env = dict(os.environ, TMP=str(folder), TEMP=str(folder), APPDATA=str(folder), LOCALAPPDATA=str(folder),
               DOTNET_CLI_HOME=str(folder), DOTNET_NOLOGO='1', DOTNET_CLI_TELEMETRY_OPTOUT='1')
    subprocess.run(args, cwd=folder, env=env, check=True, timeout=50)


def build(folder, opts):
    src = sorted((folder/'Project'/RT).rglob('*.cs'))
    for flags in ['', 'DEVELOPMENT_BUILD', 'P106_STONE_SAMPLES', 'DEVELOPMENT_BUILD;P106_STONE_SAMPLES']:
        rsp = opts + ([f'-define:{flags}'] if flags else []) + [f'"{p}"' for p in src]
        (folder/'campaign.rsp').write_bytes('\n'.join(rsp).encode('utf-8-sig'))
        invoke(folder, EDITOR/'NetCoreRuntime/dotnet.exe', EDITOR/'DotNetSdkRoslyn/csc.dll', '-noconfig', '@campaign.rsp')
        lib = (folder/'DnfPixel.Campaign.dll').read_bytes()
        for token in [b'StonePauseHud', b'StoneWorkshop', b'StonePanel', b'StoneExchange', b'BattleLock', b'StoneDesk', b'StoneStore']:
            require((token in lib) == (';' in flags), (flags, token))
        print('C# 9 Windows64', len(src), flags or 'release', 'PASS', flush=True)


def replay(folder):
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    project = folder/'Project'
    files = [project/RT/path for path in ['Progression/SaveJson.cs','Input/InputActionCatalog.cs','Input/InputKey.cs']]
    files += sorted((project/EXTRA).glob('*.cs')) + [HERE/'Check.cs']
    args = ['/nologo', '/nostdlib+', '/langversion:9', '/warnaserror+', '/out:Check.dll',
            '/define:DEVELOPMENT_BUILD;P106_STONE_SAMPLES']
    args += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll'))] + [f'"{p}"' for p in files]
    (folder/'probe.rsp').write_bytes('\n'.join(args).encode('utf-8-sig'))
    cfg = {'runtimeOptions': {'tfm':'net8.0','framework':{'name':'Microsoft.NETCore.App','version':'8.0.0'}}}
    (folder/'Check.runtimeconfig.json').write_text(json.dumps(cfg), 'utf8')
    invoke(folder, 'dotnet', csc, '/noconfig', '@probe.rsp')
    invoke(folder, 'dotnet', 'Check.dll')


def render(folder):
    from PIL import Image, ImageDraw, ImageFont
    # These are measurements of recorded menu commands, not engine screenshots.
    fonts = {size:ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size) for size in (20,22,31)}
    for src in sorted(folder.glob('s*.tsv')):
        image = Image.new('RGB',(1280,720),'#12131f')
        draw = ImageDraw.Draw(image)
        draw.rectangle((38,20,1242,698),'#1d1c2b')
        draw.rectangle((38,20,1242,22),'#ffd67e')
        boxes = []
        for line in src.read_text('utf-8-sig').splitlines():
            xx, yy, ww, kk, value = line.split('\t')
            x,y,w,k = map(int, (xx, yy, ww, kk))
            require(38 <= x and x+w <= 1242 and 20 <= y and y+50 <= 698, value)
            require(all(x+w <= l or x >= r or y+50 <= t or y >= b for l,t,r,b in boxes), 'overlap: '+value)
            boxes.append((x,y,x+w,y+50))
            font = fonts[22 if k else 31 if y == 39 else 20]
            text = ('› ' if k == 3 else '') + value
            require(draw.textlength(text,font=font) <= w - (12 if k else 0), 'overflow: '+text)
            if k:
                draw.rounded_rectangle((x,y,x+w-1,y+49),5,'#745233' if k >= 2 else '#42405a')
                draw.text((x+w/2,y+24),text,'#fff5d8',font=font,anchor='mm')
            else:
                draw.text((x,y+24),text,'#ffd67e' if y == 39 else '#82f2ca',font=font,anchor='lm')
        image.save(src.with_suffix('.png'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=J30/'Project', help='read-only J30 source')
    parser.add_argument('--record', action='store_true',help='refresh evidence after reviewing upstream changes')
    args = parser.parse_args()
    require(WORK.resolve() == WORK and HERE.resolve() == HERE, 'private folder required')
    WORK.mkdir(exist_ok=True)
    case = Path(tempfile.mkdtemp(prefix='check-',dir=WORK))
    print(case, flush=True)
    fingerprint, opts = stage(args.project.resolve(), case, args.record)
    replay(case)
    render(case)
    build(case, opts)
    outputs = {'inputs.sha256':fingerprint, 'trace.tsv':(case/'trace.tsv').read_bytes()}
    for name in ['swordsman.png', 'swordsman-offer.png', 'summoner-room.png']:
        outputs[name] = (case/name).read_bytes()
    for name, data in outputs.items():
        if args.record:
            (HERE/name).write_bytes(data)
        if not name.endswith('.png'):
            require((HERE/name).read_bytes() == data, 'Evidence drift: '+name)
            print(name, sha256(data).hexdigest())
