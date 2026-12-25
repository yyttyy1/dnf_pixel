"""Add read-only trial cues to a private M4 Scripts copy. The HUD owner wires both calls."""
import argparse
import os
from pathlib import Path


HERE = Path(__file__).resolve().parent
TMP = HERE.parents[2] / 'tmp'
WORK = TMP / 'm4-play-trial-cues'
JOIN = TMP / 'm4-play-world-join' / 'Project/Assets/Scripts'
FILES = ('SoloTrial/TrialCueSignals.cs', 'Adventure/TrialCues.cs', 'Adventure/TrialCueHud.cs')


def install(scripts):
    root = Path(scripts).absolute()
    private = root.is_relative_to(WORK) and root.parts[-3:] == ('Project', 'Assets', 'Scripts')
    if '..' in root.parts or (root != JOIN and not private) or root.resolve(strict=True) != root:
        raise ValueError('Expected private trial-cues or world-join Project/Assets/Scripts')
    files = {
        'SoloTrial/TrialGate.cs': ('public sealed partial class TrialGate', 'private bool Active =>',
                                   'private readonly TrialRoom room;', 'public string Failure => Active ?'),
        'SoloTrial/SoloTrial.cs': ('public int Marks { get;', 'public int NextPulseIn =>', 'public int OpensIn =>',
                                    'public int TicksLeft =>'),
        'Adventure/CampaignHud.cs': ('void FightHud()', 'void ResultMenu()'),
        'Adventure/CampaignTables.cs': ('internal static readonly Cue[] Cues',),
    }
    for name, anchors in files.items():
        src = root / name
        if src.resolve(strict=True) != src or src.stat().st_nlink != 1:
            raise ValueError('Linked source: ' + name)
        body = src.read_text(encoding='utf-8-sig')
        if any(body.count(anchor) != 1 for anchor in anchors):
            raise ValueError('Review trial contract: ' + name)
    pending = []
    for name in FILES:
        dest = root / name
        if dest.parent.resolve(strict=True) != dest.parent or os.path.lexists(dest):
            raise ValueError('Linked or occupied output: ' + name)
        pending.append((dest, (HERE / dest.name).read_bytes()))
    for dest, body in pending:
        with dest.open('xb') as out:
            out.write(body)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scripts', type=Path)
    install(parser.parse_args().scripts)
