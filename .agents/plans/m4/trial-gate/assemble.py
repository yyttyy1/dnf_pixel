"""Layer the original single-player trial on a private M4 profile + battle tree."""
from pathlib import Path


HERE = Path(__file__).resolve().parent
M4 = HERE.parent
SOLO = M4 / 'solo-trial'


def _tree(path):
    tree = Path(path).resolve(strict=True)
    if tree.parent.parent != M4 or not tree.name.startswith('run-'):
        raise ValueError('Expected a private .agents/plans/m4/<package>/run-* tree')
    return tree


def _add(tree, relative, data):
    dest = tree / relative
    if not dest.resolve().is_relative_to(tree):
        raise ValueError(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open('xb') as stream:
        stream.write(data)


def install(tree):
    """Call after profile-join.install and battle-join.install. No replay helpers."""
    tree = _tree(tree)
    route = tree / 'Assets/Scripts/World/ChapterRoute.cs'
    if route.resolve(strict=True) != route or route.stat().st_nlink != 1:
        raise ValueError(route)
    source = route.read_text(encoding='utf-8')
    anchor = '        public ChapterOptions Options => graph.Read(world.Profile);'
    if source.count(anchor) != 1 or 'TrialProgression' in source:
        raise ValueError('Review the ChapterRoute profile projection before assembly')
    # Ensure the route lock and the trial's build always use the very same service.
    source = source.replace(anchor, anchor + '\n        internal ProgressionService TrialProgression => world.Progression;')
    for item in (SOLO / 'SoloTrial.cs', SOLO / 'TrialPlayer.cs', HERE / 'TrialGate.cs'):
        _add(tree, 'Assets/Scripts/SoloTrial/' + item.name, item.read_bytes())
    for name in ('Trial.csv', 'Cue.csv'):
        _add(tree, 'Planning/' + name, (SOLO / name).read_bytes())
    route.write_bytes(source.encode('utf-8'))
    return tree


def install_tests(tree):
    """Optional: export only the original command sequence to Tests/, never Assets/."""
    tree = _tree(tree)
    checks = (SOLO / 'TrialChecks.cs').read_text(encoding='utf-8')
    body = checks[checks.index('        static CombatCommand X()'):checks.index('        static string Replay(')]
    if 'static CombatCommand Script(' not in body or 'TrialRoom' in body or 'GameProfile' in body:
        raise ValueError('Review upstream trial input helper')
    wrapper = (HERE / 'TrialInputs.cs.in').read_text(encoding='utf-8')
    _add(tree, 'Tests/TrialInputs.cs', wrapper.replace('// INPUTS', body.rstrip()).encode('utf-8'))
    return tree / 'Tests/TrialInputs.cs'
