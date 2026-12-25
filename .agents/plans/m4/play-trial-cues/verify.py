"""Only copy code/data. No Unity, profile discovery or writes to the supplied project."""
import os
import subprocess
from pathlib import Path
from tempfile import mkdtemp

from apply import FILES, HERE, TMP, WORK, install


M4 = HERE.parent
SOURCE = TMP / 'm4-play-build-next/Project/Assets'
DATA = Path('D:/Unity/2022.3.62f3/Editor/Data')


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(old)
    return text.replace(old, new)


def read(path):
    return path.read_text(encoding='utf-8-sig')


def check_rejected(folder):
    try:
        install(folder)
    except ValueError:
        return
    raise RuntimeError('Unsafe install: ' + str(folder))


def prepare(run):
    scripts = run / 'Project/Assets/Scripts'
    for src in (SOURCE / 'Scripts').rglob('*.cs'):
        path = scripts / src.relative_to(SOURCE / 'Scripts')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(src.read_bytes())
    (run / 'config.json').write_bytes((SOURCE / 'Data/CombatConfig.json').read_bytes())
    check_rejected(run / 'Scripts')
    check_rejected(scripts / 'Adventure')
    collision = scripts / FILES[-1]
    collision.write_bytes(b'test fixture')
    check_rejected(scripts)
    assert not (scripts / FILES[0]).exists() and collision.read_bytes() == b'test fixture'
    collision.unlink()
    install(scripts)
    check_rejected(scripts)
    for src in (SOURCE / 'Scripts').rglob('*.cs'):
        assert (scripts / src.relative_to(SOURCE / 'Scripts')).read_bytes() == src.read_bytes(), src
    print('PASS preflight / exclusive outputs / original script bytes', flush=True)

    # Demonstrate the join in this throwaway copy only. The installer never writes CampaignHud.
    target = scripts / 'Adventure/CampaignHud.cs'
    hud = read(target)
    for method, injection in [('FightHud', 'if (game.InTrial) { TrialFightHud(); return; }'),
                              ('ResultMenu', 'if (game.InTrial && game.Defeated && !game.Pending) { TrialFailureMenu(); return; }')]:
        old = '        void ' + method + '()\n        {\n'
        hud = replace(hud, old, old + '            ' + injection + '\n')
    target.write_text(hud, encoding='utf-8')
    methods = hud[hud.index('        void ResultMenu()'):hud.index('\n    }\n}', hud.index('        void FightHud()'))]
    headless = replace(read(HERE / 'Headless.cs.in'), '// ACTIONS', methods)
    (run / 'Headless.cs').write_text(headless, encoding='utf-8')
    probe = read(M4 / 'unity-join/Probe.cs').split('        Prepare("ENDGAME_TRIAL");')[0]
    probe += '        Prepare("ENDGAME_TRIAL");\n        TrialCueProbe.Run(folder, config, game, router, controls);\n    }\n}\n'
    (run / 'Journey.cs').write_text(probe, encoding='utf-8')
    replay = read(M4 / 'solo-trial/TrialChecks.cs')
    body = replay[replay.index('        static CombatCommand X()'):replay.index('        static string Replay(')]
    inputs = replace(read(M4 / 'trial-gate/TrialInputs.cs.in'), '// INPUTS', body)
    (run / 'TrialInputs.cs').write_text(inputs, encoding='utf-8')
    return scripts


def main():
    WORK.mkdir(exist_ok=True)
    if WORK.resolve(strict=True) != WORK:
        raise ValueError('Expected an unlinked trial-cues workspace')
    run = Path(mkdtemp(dir=WORK, prefix='run-'))
    print(run, flush=True)
    scripts = prepare(run)
    refs = [DATA / 'NetStandard/ref/2.1.0/netstandard.dll', *(DATA / 'Managed/UnityEngine').glob('UnityEngine*.dll')]
    args = ['-nologo', '-nostdlib', '-langversion:9', '-target:library', '-out:Campaign.dll', '-nowarn:0649']
    args += ['-r:"' + str(p) + '"' for p in refs] + [str(p.relative_to(run)) for p in sorted(scripts.rglob('*.cs'))]
    (run / 'compile.rsp').write_text('\n'.join(args), encoding='utf-8')
    env = dict(os.environ, TMP=str(run), TEMP=str(run), DOTNET_CLI_HOME=str(run), DOTNET_CLI_TELEMETRY_OPTOUT='1')
    subprocess.run([DATA / 'NetCoreRuntime/dotnet.exe', DATA / 'DotNetSdkRoslyn/csc.dll', '@compile.rsp'],
                   cwd=run, env=env, check=True)
    print('PASS all runtime scripts + temporary HUD wiring (Unity Roslyn, no Editor)', flush=True)
    subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'verify.ps1', run], cwd=run, env=env, check=True)


if __name__ == '__main__':
    main()
