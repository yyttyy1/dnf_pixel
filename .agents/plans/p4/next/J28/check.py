"""J26 immutable source verification, J28 E2 runtime, J30 contract and isolated input replay."""
import json
import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from apply import (HERE, BASE, PIN, SEAT, E2, PREP, RT, DATA, TABLES, LAN, WORK, DEST,
                   require, digest, manifest, fresh, copy, patch, overlay, install)

EDITOR = Path('D:/Unity/2022.3.62f3/Editor/Data')
CHAR = Path('Assets/Scripts/Characters')
RSP = '165a746700c33dafc340152aa37941c80c7605ec8430e55ee465b40a193fbafc'
DELTAS = {
    'J29/P19.patch': 'c418d7d106d9f45279706aadbbb82f107e485521ce54cda72fb6ae84cacd8d0d',
    'J29/Runtime/ExpeditionSettlement.cs': 'e50ac9ce53a49af807aadb0b50aef02654124b4e0ed9fd7944b21ed5e422048e',
    'G10/P16.patch': 'a1bd63c47503564e503bf9bf85ca254f23cca0f6cb0ed9754c7cb351848f74fc',
    'G10/P19.patch': '114e586370b910b4f7d4c3001fb0db2a8b05364659de7edafd84ddf1869db4af',
    'G10/Runtime/GuestBuildGate.cs': 'ca37b2c0c8f60b525d8e0e10eaea17d6204951a66e715fc7bd0711fe43b40faf',
    'G10/Runtime/RaidBuildGate.cs': 'bafbecfaff9d9e4470aadf5171cfbf91c088af5c087e371fbb5e3ca6879a0643',
}


def run(folder, *args):
    env = dict(os.environ, TMP=str(folder), TEMP=str(folder), LOCALAPPDATA=str(folder),
               APPDATA=str(folder), DOTNET_CLI_HOME=str(folder), DOTNET_CLI_TELEMETRY_OPTOUT='1',
               DOTNET_NOLOGO='1', GIT_CEILING_DIRECTORIES=str(WORK))
    output = subprocess.run(args, cwd=folder, env=env, timeout=50,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if output.stdout:
        # Redirected Roslyn and dotnet console output can use the Windows system code page.
        try:
            text = output.stdout.decode('utf8')
        except UnicodeDecodeError:
            text = output.stdout.decode('mbcs')
        print(text.replace('\r\n', '\n').rstrip(), flush=True)
    output.check_returncode()


def store(file, rows):
    file.write_bytes(''.join(f'{rows[n]}  {n}\n' for n in sorted(rows)).encode('utf8'))
    print(file.name, len(rows), digest(file), flush=True)


def compile_runtime(folder, files):
    flags = [line for line in (folder.parent/'base.rsp').read_text(encoding='utf-8-sig').splitlines()
             if line.startswith('-')]
    require('-out:DnfPixel.Campaign.dll' in flags and '-define:DEVELOPMENT_BUILD' in flags, 'compile options')
    (folder/'runtime.rsp').write_text('\n'.join(flags + [f'"{p}"' for p in files]), encoding='utf-8-sig')
    run(folder, EDITOR/'NetCoreRuntime/dotnet.exe', EDITOR/'DotNetSdkRoslyn/csc.dll', '-noconfig', '@runtime.rsp')
    print('PASS Campaign Win64 C#9', folder.name, len(files), flush=True)


def replay(folder, target, files):
    sdk = Path(os.environ['ProgramFiles'])/'dotnet'
    csc = max((sdk/'sdk').glob('8.*/Roslyn/bincore/csc.dll'))
    refs = max((sdk/'packs/Microsoft.NETCore.App.Ref').glob('8.*/ref/net8.0'))
    opts = ['/nologo', '/nostdlib+', '/nowarn:0649,0414', '/langversion:9', '/target:exe', '/out:'+target+'.dll']
    opts += [f'/r:"{p}"' for p in sorted(refs.glob('*.dll')) + sorted((EDITOR/'Managed/UnityEngine').glob('*.dll'))]
    (folder/(target+'.rsp')).write_text('\n'.join(opts+[f'"{p}"' for p in files]), encoding='utf-8-sig')
    cfg = {'runtimeOptions': {'tfm': 'net8.0', 'framework': {'name': 'Microsoft.NETCore.App', 'version': '8.0.0'}}}
    (folder/(target+'.runtimeconfig.json')).write_text(json.dumps(cfg), encoding='utf8')
    run(folder, 'dotnet', csc, '/noconfig', '@'+target+'.rsp')
    print('PASS .NET 8', target, len(files), flush=True)
    run(folder, 'dotnet', target+'.dll')


def main():
    folder = fresh()
    print(folder.name, flush=True)
    seats = folder/'Seats'
    overlay(seats)
    locked = manifest(BASE/'candidate.sha256', PIN)
    require(len(locked) == 2165, 'candidate size')
    for name, sha in locked.items():
        require(digest(BASE/'Project'/name) == sha, name)
    print('PASS J26', len(locked), PIN, flush=True)
    copy(BASE/'compile.rsp', folder/'base.rsp', RSP)
    post = manifest(SEAT/'evidence/inputs.sha256', E2)
    copy(PREP/'P13/TrialHooks.patch', seats/'TrialHooks.patch', post['patches/TrialHooks.patch'])
    for name, pin in DELTAS.items():
        copy(HERE.parent/name, seats/name, pin)
        if name.endswith('.patch'):
            patch(seats, seats/name)
    print('PASS J29 P19 -> G10 P16/P19', flush=True)
    needed = [Path(n) for n in locked if n == DATA.as_posix() or n.endswith('.cs') and
              (Path(n).is_relative_to(RT) or Path(n).is_relative_to(CHAR))]
    inputs = {n.as_posix(): locked[n.as_posix()] for n in needed}
    inputs.update({'Seats/'+p.relative_to(seats).as_posix(): digest(p) for p in seats.rglob('*') if p.is_file()})
    inputs['base.rsp'] = RSP
    store(folder/'inputs.sha256', inputs)
    require(locked[TABLES.as_posix()] in (HERE/'Adapters/ExpeditionSeat.cs').read_text('utf8'), 'tables revision')
    for combined in [False, True]:
        parent = folder/('contract' if combined else 'standalone')
        project = parent/'Project'
        for n in needed:
            copy(BASE/'Project'/n, project/n, locked[n.as_posix()])
        if combined:
            patch(project, seats/'TrialHooks.patch')
        additions = install(project, seats, combined)
        rows = {n.as_posix(): digest(project/n) for n in additions}
        store(folder/('changes.sha256' if combined else 'standalone.sha256'), rows)
        runtime = sorted((project/RT).rglob('*.cs'))
        if not combined:
            compile_runtime(parent, runtime)
            source = PREP/'P14/Validation/Replay.cs'
            require(digest(source) == 'a22aaf2b3a05bfdfcd32df669ad3f50d5f0cc5fc5f415ecac20571758426a2fa', source)
            # The P14 decoder probes must use a real 11-field E2 HELLO; the E1 frame is rejected earlier.
            replay_text = source.read_text(encoding='utf8')
            old = 'Pack(gear), Pack(RoomId), session, Pack(run));'
            require(replay_text.count(old) == 1, 'E2 test seam')
            replay_text = replay_text.replace(old, old[:-2]+', Number(HostSeat));')
            # Simulated ticks do not give the .NET TCP completion thread real scheduling time.
            # Yield during short reconnect windows and before checking a drained farewell.
            replay_text = replay_text.replace('Loop.Tick(h, g, false, muted);',
                '{ Loop.Tick(h, g, false, muted); if ((i & 7) == 0) System.Threading.Thread.Sleep(1); }')
            replay_text = replay_text.replace('(hostLeaves ? p.Host : p.Guest).Leave();',
                'p.Frames(3); (hostLeaves ? p.Host : p.Guest).Leave();')
            (parent/'Replay.cs').write_text(replay_text, encoding='utf8')
            replay(parent, 'Protocol', [project/LAN, project/DEST/'ExpeditionLink.cs', project/DEST/'ExpeditionWire.cs',
                                       seats/'P14/Validation/ExpeditionLoop.cs', parent/'Replay.cs'])
        else:
            for src in sorted(seats.rglob('*.cs')):
                if src.is_relative_to(seats/'P14'):
                    continue
                if 'Runtime' in src.parts or 'Adapters' in src.parts:
                    runtime.append(src)
            compile_runtime(parent, runtime)
            keyboard = project/RT/'Input/UnityKeyboardAdapter.cs'
            data = keyboard.read_text(encoding='utf8')
            for function, collection in [('GetKeyDown', 'Down'), ('GetKey', 'Held')]:
                lookup = f'UnityEngine.Input.{function}(ToKeyCode(key))'
                require(data.count(lookup) == 1, lookup)
                data = data.replace(lookup, 'Keyboard.'+collection+'.Contains(key)')
            (parent/'Keyboard.cs').write_text(data, encoding='utf8')
            tests = [p for p in runtime if p != keyboard] + sorted((project/CHAR).rglob('*.cs'))
            tests += [parent/'Keyboard.cs', HERE/'Validation/Controls.cs', seats/'P15/Verify/ExpeditionFixture.cs',
                      seats/'P16/Checks/RaidProfiles.cs']
            replay(parent, 'Controls', tests)
        for n in additions:
            require(digest(project/n) == rows[n.as_posix()], n)
    generated = {p.relative_to(folder).as_posix(): digest(p)
                 for p in (folder/'standalone/Replay.cs', folder/'contract/Keyboard.cs')}
    for n in needed:
        if digest(project/n) != locked[n.as_posix()]:
            generated['contract/Project/'+n.as_posix()] = digest(project/n)
    store(folder/'generated.sha256', generated)
    for name, sha in locked.items():
        require(digest(BASE/'Project'/name) == sha, name)
    print('PASS J26 unchanged after replay', len(locked), flush=True)
    print('PASS isolation: runtime does not include test drivers or patched keyboard', flush=True)


if __name__ == '__main__':
    main()
