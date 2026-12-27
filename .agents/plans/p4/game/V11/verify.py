"""Run one archived campaign driver against the J34 V11 sources per process."""
import sys
sys.dont_write_bytecode = True
from build import P4, V11, WORK, RT, checked, digest, need, manifest, tree, replace_once
import argparse
import shutil
import tempfile
from pathlib import Path

sys.path.insert(0, str(P4/'prep/P78'))
import importlib.util


def map_replay(mod, project, files):
    # J32's cut-down lobby predates J34's F1 handler. Adapt only the test
    # shell using the P74 loopback boundary and the actual V11 LobbyPage.
    folder = Path(tempfile.mkdtemp(dir=project.parent, prefix='map-'))
    print(folder, flush=True)
    probe = mod.load(P4/'next/J32/verify.py')
    base, check = probe.BASE, probe.check
    names = check(base, base/'compiled.sha256', probe.COMPILED, 149)
    helper = folder/'driver'
    for k in names:
        if k.startswith('Project/') or k == 'LobbyLogic.cs':
            continue
        (helper/k).parent.mkdir(exist_ok=True, parents=True)
        (helper/k).write_bytes(checked(base/k, names[k]))
    shutil.copyfile(probe.BASE/'Probe.runtimeconfig.json', helper/'Probe.runtimeconfig.json')
    k = RT + 'Features/lobby/LobbyPage.cs'
    text = checked(project/k, files[k]).decode().replace('\r\n', '\n')
    logic = text[:text.index('        bool LobbyButton(')]
    logic = replace_once(logic, 'GUIStyle lobbyField, lobbyHead, lobbyText, lobbyHint, lobbyAction;', '')
    logic = replace_once(logic, 'lobbyAddress, lobbyPort);', 'lobbyAddress, lobbyPort,"127.0.0.1");')
    logic = replace_once(logic, 'LanPeer.LocalAddresses()', 'new[]{"127.0.0.1"}')
    (helper/'LobbyLogic.cs').write_bytes((logic + '''        void OpenPreferences() { settingsOpen=true; Fence(); }
    }
}
''').encode())
    # Bind only J32's non-game input directory to the new shell. Retain the
    # upstream manifest check and verify all copies, including the replacement.
    shell_hash = digest((helper/'LobbyLogic.cs').read_bytes())
    def checked_shell(root, listing, pin, count):
        need(root == helper and listing == helper/'compiled.sha256', listing)
        rows = check(base, base/listing.name, pin, count)
        rows['LobbyLogic.cs'] = shell_hash
        for name, h in rows.items():
            if not name.startswith('Project/'):
                checked(helper/name, h)
        return rows
    probe.BASE = helper
    probe.check = checked_shell
    mod.load = lambda _: probe
    mod.map_replay(project, folder)


def run(home, key):
    need(home.is_relative_to(WORK) and home.resolve() == home, home)
    expected = manifest(home, V11)
    spec = importlib.util.spec_from_file_location('campaign_probe', P4/'prep/P78/verify.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.WORK = home
    mod.NONDEV = mod.EXPECTED = V11
    # No development symbols or debug wardrobe in this J34 tree.
    if key == 'nondev':
        need(tree(home/'Project') == expected, 'Source drift before compile')
    if key == 'map':
        map_replay(mod, home/'Project', expected)
    elif key == 'poses':
        # P78's campaign pilot is shared; its original development-only
        # gallery assertions have no corresponding assets in J34.
        sys.modules.pop('build')  # P32's replay owns its own local build module
        load = mod.load
        def release_probe(path):
            replay = load(path)
            probe = replay.probe
            replay.probe = lambda project, _: probe(project, 'release')
            return replay
        mod.load = release_probe
        need(tree(home/'Project') == expected, 'Source drift before poses')
        mod.poses(home/'Project', Path(tempfile.mkdtemp(dir=home, prefix='poses-')))
    else:
        mod.run(home/'Project', key)
    print('PASS V11', V11, key, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('suite', choices='nondev sword hunts cross cut solo dual routes journal map poses'.split())
    parser.add_argument('--home', type=Path, default=WORK)
    args = parser.parse_args()
    run(args.home.absolute(), args.suite)
