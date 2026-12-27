"""Install the optional P95 contract on an independent Campaign copy with P39."""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')


def apply(project):
    project = Path(project).absolute()
    root = project / RT
    if (root.resolve(strict=True) != root or not project.is_relative_to(TMP) or project == TMP or
            not project.relative_to(TMP).parts[0].startswith('p4-prep-p') or
            any((p/'candidate.sha256').exists() for p in (project, *project.parents) if p.is_relative_to(TMP))):
        raise ValueError('P95 needs an independent, unfrozen .agents/tmp/p4-prep-p*/ copy')
    changes = {}

    def edit(rel, specs):
        path = root / rel
        if path.resolve(strict=True) != path or path.stat().st_nlink != 1:
            raise ValueError('Linked path: ' + rel)
        data = path.read_bytes()
        nl = b'\r\n' if b'\r\n' in data else b'\n'
        for anchor, new in specs:
            before = anchor.encode().replace(b'\n', nl)
            if data.count(before) != 1:
                raise ValueError(f'P95 incompatible {rel}: {anchor}')
            data = data.replace(before, new.encode().replace(b'\n', nl))
        changes[path] = data

    for source in sorted((HERE/'Runtime').glob('*.cs*')):
        dest = root / 'Combat' / source.name
        if dest.exists() or dest.is_symlink() or dest.resolve() != dest:
            raise ValueError('P95 collision: ' + dest.name)
        changes[dest] = source.read_bytes()

    policy = root/'Combat/ManaRules.cs'
    if policy.exists():
        if policy.resolve() != policy or 'int SkillCost(string id, int original)' not in policy.read_text('utf8'):
            raise ValueError('Unexpected P94 API')
        hart = root/'Combat/Tidehart.cs'
        changes[hart] = changes[hart].replace(b'EffectiveCost => Cost;', b'EffectiveCost => ManaRules.SkillCost(Id, Cost);')

    report = 'long command, int slot = -1, bool hit = false'
    if policy.exists() and report + ', bool defer = false)' in (root/'Combat/SummonBattle.cs').read_text('utf8'):
        report += ', bool defer = false'
    edit('Combat/SummonBattle.cs', [
        (report + ')', report + ', long temporaryPet = 0, long pulse = 0)'),
        ('slot < 0 ? 0 : s.Instance[slot],', 'slot < 0 ? temporaryPet : s.Instance[slot],'),
        ('!hit || slot < 0 ? 0 : ++s.Strike[slot]', '!hit || slot < 0 ? pulse : ++s.Strike[slot]'),
        ('public void DismissSummons() => Summon?.Dismiss();',
         'public void DismissSummons() { Tide.ResetRoom(); Summon?.Dismiss(); }'),
        ('old.Dismiss();', 'Tide.Cancel("合奏中止");\n            old.Dismiss();'),
        ('s.AgeOneTick();', '''s.AgeOneTick();
            long beforeTide = s.Sequence;
            bool tidePress = Tide.Enabled && Tide.Tick(s);'''),
        ('if (EnemiesRemaining() > 0) IssueChoice(c);', '''if (EnemiesRemaining() > 0) IssueChoice(c);
                if (tidePress) TideInput(c, beforeTide);'''),
        ('s.orders.CancelArc();', 'Tide.Cancel("回哨 · 水印已收回");\n                    s.orders.CancelArc();')])
    edit('Combat/BattleSimulation.cs', [
        ('Summon?.CancelHolds();', 'Tide.Queued = false;\n            Summon?.CancelHolds();'),
        ('Summon?.orders.CancelArc();', 'Tide.Cancel("受击 · 合奏中止");\n            Summon?.orders.CancelArc();'),
        ('if (Summon != null && hasTargets) command = SummonInput(command);', '''if (Summon != null && hasTargets)
            {
                command = SummonInput(command);
                ResolveTideEcho();
            }''')])
    edit('Progression/SummonGear.cs', [('case "summon.command.recall":',
        'case "summon.command.tidehart":\n                    case "summon.command.recall":')])
    for path, data in changes.items():
        path.write_bytes(data)
    return list(changes)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('project', type=Path)
    print('P95:', len(apply(p.parse_args().project)), 'files')
