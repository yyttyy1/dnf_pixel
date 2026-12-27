"""Install P50 in an independent V15 integration copy, after the battle and mirror packages."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3] / 'tmp'
RUNTIME = Path('Assets/Campaign/Runtime')


def apply(project):
    root = Path(project).absolute()
    rt = root / RUNTIME
    if (not root.is_relative_to(TEMP) or root.is_relative_to(TEMP / 'p4-j26') or
            rt.resolve(strict=True) != rt or (root.parent / 'candidate.sha256').exists()):
        raise ValueError('Need an unfrozen temporary project copy')
    core = rt / 'Combat/BattleSimulation.cs'
    if core.resolve() != core or core.stat().st_nlink != 1:
        raise ValueError(core)
    for file in ['SwordForms.cs', 'OrderBattle.cs']:
        if not (core.parent / file).is_file():
            raise ValueError('Missing prerequisite: ' + file)
    if not any(rt.rglob('MirrorFrame.cs')):
        raise ValueError('Install P48 first')
    additions = {core.parent / f.name: f.read_bytes() for f in sorted((HERE / 'Runtime').glob('*.cs*'))}
    if any(f.exists() or f.is_symlink() for f in additions):
        raise ValueError('P50 collision')
    source = core.read_text(encoding='utf8')

    def replace(anchor, replacement):
        nonlocal source
        if source.count(anchor) != 1:
            raise ValueError('P50 stale anchor: ' + anchor)
        source = source.replace(anchor, replacement)

    replace('if (Finished) return;\n            ElapsedMs += TickMs;', '''if (Finished) return;
            Review?.BeginTick();
            StepReviewedRoom(command);
            Review?.EndTick(ActiveTimeline);
        }

        private void StepReviewedRoom(CombatCommand command)
        {
            ElapsedMs += TickMs;''')
    replace('Walking = hasTargets && canMove &&', '''Review?.Movement(hasTargets && canMove && activeMs > 0);
            Walking = hasTargets && canMove &&''')
    replace('private bool ResolvePlayerHit(SkillEvent hit)\n        {', '''private bool ResolvePlayerHit(SkillEvent hit)
        {
            Review?.Swing(ActiveTimeline);''')
    replace('enemy.Damage = damage;', '''Review?.Damage(enemy.InstanceId, damage, detail);
            enemy.Damage = damage;''')
    replace('events.Enqueue(new CombatEvent(type, source, target, damage, x, y, detail));', '''events.Enqueue(new CombatEvent(type, source, target, damage, x, y, detail));
            Review?.Signal(type, target, detail, ActiveTimeline);''')
    replace('private void BeginRoom()\n        {', '''private void BeginRoom()
        {
            Review?.Dispose();''')
    for file, data in additions.items():
        with file.open('xb') as out:
            out.write(data)
    core.write_bytes(source.encode())


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    apply(parser.parse_args().project)
