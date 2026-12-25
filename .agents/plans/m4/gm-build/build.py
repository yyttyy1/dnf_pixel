"""One-shot private Win64 development build. Do not launch before a separate Player IL check."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
WORK = ROOT / '.agents/tmp/m4-gm-build'
BASE = WORK.parent / 'm4-play-world-join'
PROJECT = WORK / 'Project'
PLAYER = WORK / 'Player'
UNITY = Path('D:/Unity/2022.3.62f3/Editor/Unity.exe')
BASE_ID = '9ffcec62c63d4760c8cbe1f2bcd139260a51f03655670e16ed7cfb7c0fc4ed9f'
RUNTIME_ID = 'c624d7764f3315ffee56455e586e73681bb115c93c387d983b234cfd7cfbe883'
CHECK = WORK.parent / 'm4-gm-release-check/run-a_6l5l51'


def require(ok, why):
    if not ok:
        raise RuntimeError(str(why))


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def checked(p):
    require(p.resolve() == p and p.is_relative_to(WORK), p)
    require(not p.is_file() or p.stat().st_nlink == 1, p)
    return p


def save(path, data):
    with checked(path).open('xb') as f:
        f.write(data)


def index(tree):
    return {p.relative_to(tree).as_posix(): digest(p) for p in sorted(tree.rglob('*')) if checked(p).is_file()}


def local_env():
    proxy = 'http://127.0.0.1:9'
    return dict(os.environ, TEMP=str(WORK), TMP=str(WORK), HTTP_PROXY=proxy, HTTPS_PROXY=proxy,
                NO_PROXY='127.0.0.1,localhost', DOTNET_PROCESSOR_COUNT='2', DOTNET_CLI_TELEMETRY_OPTOUT='1',
                M4_PRIVATE_OUTPUT=str(WORK))


def offline_boot():
    # The development runtime broadcasts by default even if PlayerConnection keys are absent.
    path = checked(PLAYER/'Campaign_Data/boot.config')
    require(not (PLAYER/'CampaignProfile').exists(), 'Not a fresh GM build')
    original = path.read_bytes().splitlines(keepends=True)
    drop = [line for line in original if line.startswith(b'player-connection-')]
    require(not drop or (b'player-connection-mode=Listen' in [line.strip() for line in drop] and
            b'player-connection-debug=0' in [line.strip() for line in drop]), 'Unexpected development defaults')
    offline = [line for line in original if line not in drop]
    require([line.strip() for line in offline[:-1]] == [b'wait-for-native-debugger=0', b'hdr-display-enabled=0',
            b'gc-max-time-slice=3'] and offline[-1].startswith(b'build-guid='), 'Unexpected bootstrap options')
    path.write_bytes(b'player-connection-multicast=false\nplayer-connection-listen-address=127.0.0.1\n'
                     b'player-connection-debug=0\n'+b''.join(offline))
    print('Unity PlayerConnection: multicast disabled, loopback only; no automatic debugger connection.')


def build():
    require(__debug__ and UNITY.is_file() and checked(PROJECT).is_dir(), 'Expected fresh private Project')
    for p in (PLAYER, PROJECT/'Library', PROJECT/'Temp', WORK/'build.log', WORK/'inputs.json'):
        require(not os.path.lexists(checked(p)), p)
    require(digest(BASE/'inputs.json') == BASE_ID and digest(CHECK/'sources.json') == RUNTIME_ID, 'Input drift')
    log = (CHECK/'results.log').read_text('utf8')
    require('PASS offline matrix and guarded rule replay' in log and 'disk attempts = 0' in log, 'Missing gate')
    baseline = json.loads((BASE/'inputs.json').read_bytes())['files']
    baseline['ProjectSettings/ProjectSettings.asset'] = '5600b228d31f920cd9ebe7643f9502e0ad0b0d964f1f623ac2db8173ef57f2fb'
    runtime = json.loads((CHECK/'sources.json').read_bytes())
    files = index(PROJECT)
    require(len(files) == 320 and len(runtime) == 70, 'Unrecognized project')
    expected = {**baseline, **runtime}
    require(all(files.get(k)==v for k,v in expected.items()), 'GM or M4 inputs changed')
    extras = files.keys()-expected.keys()
    require(len(extras)==44 and all(p.startswith('Assets/') and p.endswith('.meta') and
            digest(BASE/'Project'/p)==files[p] for p in extras), 'Unexpected imports')
    for name,version in json.loads((PROJECT/'Packages/manifest.json').read_bytes())['dependencies'].items():
        manifest = UNITY.parent/'Data/Resources/PackageManager/BuiltInPackages'/name/'package.json'
        require(json.loads(manifest.read_bytes())['version']==version, name)
    editor = PROJECT/'Assets/Editor/BuildCampaign.cs'
    source = editor.read_text('utf8')
    for old,new in [('m4-play-world-join','m4-gm-build'), ('isolated play-world-join','isolated gm-build'),
                    ('DuskTownWorldJoin','DuskTownGMPractice'), ('BuildOptions.None','BuildOptions.Development'),
                    ('M4 player ready:', 'GM development player ready:')]:
        require(source.count(old)==1, old)
        source = source.replace(old,new)
    editor.write_bytes(source.encode('utf8'))
    files['Assets/Editor/BuildCampaign.cs'] = digest(editor)
    require(index(PROJECT)==files, 'Changed before import')
    save(WORK/'inputs.json', json.dumps(dict(base=BASE_ID, runtime=RUNTIME_ID, files=files), indent=2).encode())
    print('PASS: 320 inputs, 70 checked runtime scripts, built-in packages only', flush=True)
    start = subprocess.STARTUPINFO()
    start.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    start.wShowWindow = subprocess.SW_HIDE
    output = WORK/'build.log'
    subprocess.run([UNITY,'-batchmode','-nographics','-noUpm','-job-worker-count','2','-projectPath',PROJECT,
                    '-logFile',output,'-executeMethod','BuildCampaign.Build','-quit'], cwd=PROJECT, env=local_env(),
                   startupinfo=start, timeout=450, check=True)
    require('GM development player ready:' in output.read_text('utf8',errors='replace') and
            checked(PLAYER/'Campaign.exe').is_file(), 'No GM build')
    require(all(digest(PROJECT/p)==v for p,v in files.items() if p.startswith('Assets/')), 'Source drift')
    offline_boot()
    print('PASS: development build. Await independent verification before launching.')


if __name__=='__main__':
    build()
