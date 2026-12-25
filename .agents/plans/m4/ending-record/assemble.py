"""Install the review-only ending candidate onto an isolated, already assembled trial-gate tree."""
from pathlib import Path


HERE = Path(__file__).resolve().parent
M4 = HERE.parent


def private_file(tree, name):
    tree = Path(tree).resolve(strict=True)
    if tree.parent.parent != M4 or not tree.name.startswith('run-'):
        raise ValueError('Expected a private .agents/plans/m4/<package>/run-* tree')
    path = tree / name
    if path.resolve(strict=True) != path or path.stat().st_nlink != 1:
        raise ValueError(path)
    return path


def replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Review upstream anchor: ' + old)
    return text.replace(old, new)


def install(tree):
    gate = private_file(tree, 'Assets/Scripts/SoloTrial/TrialGate.cs')
    source = gate.read_text(encoding='utf-8-sig')
    source = replace(source, 'public sealed class TrialGate', 'public sealed partial class TrialGate')
    # Bind to the original full profile, before the gate filters unavailable skills for combat.
    source = replace(source, 'snapshot.unlockedSkills.RemoveAll(',
                     'string payload = ProfileCodec.Encode(snapshot);\n            snapshot.unlockedSkills.RemoveAll(')
    source = replace(source, 'visit = route.Current;', '''visit = route.Current;
            sourceProfile = source;
            sourcePayload = payload;''')
    source = replace(source, 'return Active && room.TryDrain(out signal);', '''if (!Active || !room.TryDrain(out signal)) return false;
            ObserveEnding(signal);
            return true;''')
    source = replace(source, 'visit = null;', '''visit = null;
            sourceProfile = null;
            sourcePayload = pendingEnding = null;''')
    with gate.with_name('TrialEnding.cs').open('xb') as stream:
        stream.write((HERE / 'TrialEnding.cs').read_bytes())
    gate.write_bytes(source.encode('utf-8'))
