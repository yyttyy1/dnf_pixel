"""Apply optional familiar variants to an isolated Campaign copy after P39."""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')


def apply(project):
    project = Path(project).absolute()
    combat = project / RT / 'Combat'
    if (combat.resolve(strict=True) != combat or project == TMP or not project.is_relative_to(TMP) or
            not project.relative_to(TMP).parts[0].startswith('p4-prep-p') or
            any((p / 'candidate.sha256').exists() for p in [project, *project.parents] if p.is_relative_to(TMP))):
        raise ValueError('Use an independent unfrozen .agents/tmp/p4-prep-p*/.../Project copy')
    changes = {}

    def patch(name, replacements):
        path = combat / name
        if path.resolve(strict=True) != path or path.stat().st_nlink != 1:
            raise ValueError('Unexpected link: ' + name)
        data = path.read_bytes()
        nl = b'\r\n' if b'\r\n' in data else b'\n'
        for anchor, new in replacements:
            old = anchor.encode().replace(b'\n', nl)
            if data.count(old) != 1:
                raise ValueError(f'P99 incompatible {name}: {anchor}')
            data = data.replace(old, new.encode().replace(b'\n', nl))
        changes[path] = data

    for src in sorted((HERE / 'Runtime').glob('*.cs*')):
        dest = combat / src.name
        if dest.exists() or dest.is_symlink() or dest.resolve() != dest:
            raise ValueError('P99 collision: ' + dest.name)
        changes[dest] = src.read_bytes()

    patch('SummonPact.cs', [
        ('public IOrderView Orders => orders;', '''public IOrderView Orders => orders;
        internal readonly PetVariantCue[] Variants = new PetVariantCue[3];
        internal void CancelVariants() => Array.Clear(Variants, 0, Variants.Length);'''),
        ('orders.Clear();', 'orders.Clear();\n            CancelVariants();')])
    step = 's.orders.Tick(s.IsActive(0) ? s.Instance[0] : 0, s.IsActive(2) ? s.Instance[2] : 0);'
    cooldown = 'if (s.ChoiceTimers[choice] > 0) return SkillAvailability.Cooldown;'
    skip = 'if (id == OrderState.Arc || id == OrderState.Wall)'
    patch('SummonBattle.cs', [
        (step, step + '\n            if (PetVariants != 0 && EnemiesRemaining() > 0) TickVariants(s);'),
        (cooldown, '''int variant = SummonPact.ChoicePet(choice);
            if (UsesVariant(variant, id) && s.Variants[variant].Active)
            {
                if (variant == 1 && !s.Variants[1].Locked && s.IsActive(1))
                    return FeatherTarget() == null ? SkillAvailability.NeedsTarget : SkillAvailability.Ready;
                return SkillAvailability.Cooldown;
            }
            ''' + cooldown),
        (skip, '''if (UsesVariant(pet, id))
                {
                    CastVariant(choice, id, pet);
                    return;
                }
                ''' + skip),
        ('s.orders.CancelArc();', 's.orders.CancelArc();\n                    s.CancelVariants();')])
    patch('BattleSimulation.cs', [('Summon?.orders.CancelArc();',
        'Summon?.orders.CancelArc();\n            Summon?.CancelVariants();')])
    for path, data in changes.items():
        path.write_bytes(data)
    return list(changes)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    print('P99:', len(apply(parser.parse_args().project)), 'files')
