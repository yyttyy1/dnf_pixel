"""Offline replay: stage pinned sources, check patch in both directions, compile, replay. No player."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p22'
RT = Path('Assets/Campaign/Runtime')
BASE = '0be224868f9b5e1cc01b43d387eac1a17fbbc4b3b742fae3b4d0f970fde77d22'
J22 = HERE.parents[1] / 'next/J22/J22.patch'
J22_PIN = '25aea88b8dfb726b38c8afca854a66013999e742e90b7bf9dcf28b111f930bd7'
DATA = Path('D:/Unity/2022.3.62f3/Editor/Data')
CSC = [DATA / 'NetCoreRuntime/dotnet.exe', DATA / 'DotNetSdkRoslyn/csc.dll', '-noconfig']
MONO = DATA / 'MonoBleedingEdge'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(folder, *args):
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(WORK), TEMP=str(folder), TMP=str(folder),
               DOTNET_CLI_HOME=str(folder), DOTNET_NOLOGO='1')
    result = subprocess.run(args, cwd=folder, env=env, capture_output=True, timeout=60)
    for binary in (result.stdout, result.stderr):
        if binary:
            try:
                text = binary.decode('utf-8-sig')
            except UnicodeDecodeError:
                text = binary.decode('gb18030', errors='replace')
            print(text, end='', flush=True)
            with (folder / 'replay.log').open('ab') as log:
                log.write(binary)
    result.check_returncode()


def apply(folder, patch):
    for extra in (['--check'], [], ['--reverse', '--check']):
        run(folder, 'git', 'apply', '--no-index', '--whitespace=error', *extra, patch)


def stage(folder, stage_name, pin):
    root = TMP / ('p4-' + stage_name)
    data = (root / 'candidate.sha256').read_bytes()
    if sha(data) != pin:
        raise ValueError('candidate drift: ' + sha(data))
    expected = {path: key for key, path in (s.split('  ', 1) for s in data.decode().splitlines())
                if path.startswith(RT.as_posix() + '/') and path.endswith('.cs')}
    if len(expected) < 150:
        raise ValueError('incomplete candidate')
    for name, key in expected.items():
        content = (root / 'Project' / name).read_bytes()
        if sha(content) != key:
            raise ValueError('snapshot drift: ' + name)
        dst = folder / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(content)
    if stage_name == 'j23':
        # The J22 base predates the J23 summoner lock. Preserve it on replay as in J43.
        raw = J22.read_bytes()
        if sha(raw) != J22_PIN:
            raise ValueError('J22 drift')
        patch = folder / 'J22.patch'
        patch.write_bytes(raw.replace(b'if (next == atlas ||', b'if (TestSeatLocked(next) || next == atlas ||'))
        apply(folder, patch)
        atlas = folder / RT / 'Adventure/TownAtlas.cs'
        atlas.write_text(atlas.read_text(encoding='utf-8').replace('var hallKey = AtlasShortcut(InputKey.F3);',
                        'var hallKey = TestSeatLocked(AtlasPage.Lobby) ? InputKey.None : AtlasShortcut(InputKey.F3);')
                        .replace('else if (UnityKeyboardAdapter.IsDown(AtlasShortcut(InputKey.F3)))',
                        'else if (!TestSeatLocked(AtlasPage.Lobby) && UnityKeyboardAdapter.IsDown(AtlasShortcut(InputKey.F3)))'),
                        encoding='utf-8', newline='\n')
    print('Base:', stage_name, pin, 'J22 replayed' if stage_name == 'j23' else '', flush=True)


def snapshot(folder):
    return {p.relative_to(folder).as_posix(): sha(p.read_bytes()) for p in sorted((folder / RT).rglob('*.cs'))}


def compile_all(folder):
    rsp = (TMP / 'p4-j23/compile.rsp').read_text(encoding='utf-8-sig').splitlines()
    options = [x for x in rsp if x.startswith(('-define:', '-r:'))]
    sources = sorted((folder / RT).rglob('*.cs'))
    params = ['-nologo', '-utf8output', '-nostdlib+', '-target:library', '-langversion:9.0',
              '-nowarn:0649,0414', '-out:DnfPixel.Campaign.dll', *options, *(f'"{p}"' for p in sources)]
    (folder / 'compile.rsp').write_text('\n'.join(params), encoding='utf-8-sig')
    run(folder, *CSC, '@compile.rsp')
    print('C# 9 Campaign:', len(sources), 'sources compiled', flush=True)


def replay(folder):
    rt = folder / RT
    files = [f for f in sorted((rt / 'Input').glob('*.cs')) if f.stem != 'UnityKeyboardAdapter']
    files += [rt / (s + '.cs') for s in '''Adventure/CampaignPreferences Adventure/SettingsSession Adventure/SettingsHud
        Adventure/CampaignMixer Adventure/SoundBank Adventure/CampaignSounds Adventure/TownAtlas Progression/SaveJson
        Features/lan/LanPeer Features/lobby/LobbySession Features/lobby/LobbyPage Features/duel/CoopDuel
        Features/duel/BellLink Features/duel/BellRaid'''.split()]
    refs = [MONO / 'lib/mono/4.5' / (x + '.dll') for x in ('mscorlib', 'System', 'System.Core')]
    run(folder, *CSC, '-nologo', '-utf8output', '-nostdlib+', '-langversion:9.0', '-nowarn:0649,0414',
        '-out:Events.exe', *('-r:' + str(p) for p in refs), *files, HERE / 'Offline.cs', HERE / 'Events.cs')
    run(folder, MONO / 'bin/mono.exe', 'Events.exe')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=['j23', 'j43', 'j26', 'j33'], default='j23')
    parser.add_argument('--pin', help='required for later snapshots; requires J22 included')
    args = parser.parse_args()
    if args.stage != 'j23' and not args.pin:
        parser.error('--pin required')
    WORK.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='events-', dir=WORK))
    print(folder, flush=True)
    stage(folder, args.stage, BASE if args.stage == 'j23' else args.pin)
    before = snapshot(folder)
    patch = HERE / 'P22.patch'
    apply(folder, patch)
    after = snapshot(folder)
    changes = {p: h for p, h in after.items() if h != before.get(p)}
    print('Patch:', sha(patch.read_bytes()), 'files:', len(changes))
    (folder / 'delta.tsv').write_bytes(''.join(f'{p}\t{before[p]}\t{h}\n' for p,h in changes.items()).encode())
    compile_all(folder)
    replay(folder)
    run(folder, 'git', 'apply', '--no-index', '--reverse', patch)
    if snapshot(folder) != before:
        raise ValueError('reverse mismatch')
    print('PASS byte-for-byte source rollback')


if __name__ == '__main__':
    main()
