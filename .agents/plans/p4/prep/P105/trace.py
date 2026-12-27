"""Optional P50 observer experiment for P95. Never patch a candidate directory."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[3] / 'tmp/p4-prep-p105'


def apply(folder):
    folder = Path(folder).absolute()
    combat = folder/'Assets/Campaign/Runtime/Combat'
    source = combat/'TraceRecorder.cs'
    companion = combat/'ChorusTrace.cs'
    if (not folder.is_relative_to(WORK) or folder.name != 'Project' or folder.parent == WORK or
            (folder.parent/'candidate.sha256').exists() or source.resolve(strict=True) != source or
            source.stat().st_nlink != 1 or companion.exists() or companion.is_symlink() or
            not all((combat/file).is_file() for file in ['Tidehart.cs','PetVariantBook.cs'])):
        raise ValueError('requires a fresh, private P105 test build')
    text = source.read_text('utf8')
    for old, new in [
        ('public sealed class TraceRecorder :', 'public sealed partial class TraceRecorder :'),
        ('e.RunId, e.CommandSequence, e.PetInstanceId);', 'e.RunId, e.CommandSequence, ReviewPet(e));'),
        ('if (source.Skill == "summoner_feather")', 'if (ObserveChorus(source)) return;\n                if (source.Skill == "summoner_feather")'),
        ('from.Skill != OrderState.Wall)', '(from.Skill != OrderState.Wall || GapHit(e, from)))'),
        ('foreach (var hit in contacts)', 'ObservePulse(e, from);\n                foreach (var hit in contacts)'),
        ('if (time == null) EndSword(null);', 'FinishChorusFrame();\n            if (time == null) EndSword(null);')]:
        if text.count(old) != 1:
            raise ValueError('observer anchor mismatch: '+old)
        text = text.replace(old,new)
    with companion.open('xb') as f:
        f.write((HERE/'Runtime/ChorusTrace.cs').read_bytes())
    source.write_bytes(text.encode())
