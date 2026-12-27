"""Install or remove the opt-in solo adapter on a private P80 modes + P94 full copy."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')
FLAG = '#if P109_SOLO_ORDERS'


def need(condition, message):
    if not condition:
        raise ValueError('P109: ' + str(message))


def apply(project, *, undo=False):
    project = Path(project).absolute()
    root = project / RT
    need(project.name == 'Project' and project.is_relative_to(TMP) and
         project.relative_to(TMP).parts[0].startswith('p4-prep-p') and root.resolve(strict=True) == root and
         all(not (p/'candidate.sha256').exists() for p in [project, *project.parents] if p.is_relative_to(TMP)),
         'expected a private unfrozen Project')
    initial, pending = {}, {}

    def read(name):
        f = root / (name + '.cs')
        if f not in initial:
            need(f.resolve(strict=True) == f and f.is_file() and f.stat().st_nlink == 1, f)
            initial[f] = f.read_bytes()
        return f, pending.get(f, initial[f]).decode().replace('\r\n', '\n')

    def edit(name, old, new):
        f, text = read(name)
        if undo:
            old, new = new, old
        need(text.count(old) == 1, 'missing or ambiguous anchor in ' + name)
        data = text.replace(old, new)
        pending[f] = (data.replace('\n', '\r\n') if b'\r\n' in initial[f] else data).encode()

    def choose(normal, enabled):
        return f'{FLAG}\n{enabled}\n#else\n{normal}\n#endif'

    for name, token in [('SoloTrial/TrialCaster', 'phase == Mechanic.Core && open && id == SummonSlot(i)'),
                        ('Eraser/RaidFighter', 'owner >= 0 ? slots : null'),
                        ('Adventure/Campaign', 'Trial.FormSlot(i)'),
                        ('Combat/SummonPact', 'ManaRules.ChoiceCost(choices[i].id, choices[i].cost)'),
                        ('Combat/ManaRules', 'int RecallBoostCost'),
                        ('Adventure/SoloAbilities', 'ManaRules.Price(id,game.Service.Catalog.Config.Skill(id).mp)')]:
        need(token in read(name)[1], 'prerequisite ' + name)

    gate, rows, hud, home = ('SoloTrial/TrialGate', 'Adventure/SoloAbilities',
                             'Adventure/SoloAbilityHud', 'Features/finale/HomecomingHud')
    for name in (gate, rows, hud, home):
        need((FLAG in read(name)[1]) == undo, 'already installed or incomplete: ' + name)
    head = '        internal string FormSlot(int index) => Active && Caster == null && room.State == TrialState.Fighting &&'
    edit(gate, head, '''        internal string FormSlot(int index) =>
#if P109_SOLO_ORDERS
            Caster != null ? SoloOrderSlot(index) :
#endif
            Active && Caster == null && room.State == TrialState.Fighting &&''')
    edge = '                Accept(0,input.EquippedSkillId), Accept(1,input.SecondSkillId), Accept(2,input.ThirdSkillId)));'
    edit(gate, edge, edge + '\n' + FLAG + '\n            OpenSoloOrders();\n#endif')
    preview = '            if (summit)\n                return !game.Summoner && SwordForms.Includes(id)'
    edit(rows, preview, '''#if P109_SOLO_ORDERS
            if (summit && game.Summoner && SummonPact.ChoiceSlot(id) >= 0)
                return new SoloAbility(id, skill.name, SoloUse.Core, SoloOrderHint.Preview(SummonPact.ChoiceSlot(id)));
#endif
''' + preview)
    live = '                if (row.Use != SoloUse.Core || trial.FormSlot(i) != id) continue;'
    edit(rows, live, '''#if P109_SOLO_ORDERS
                if (row.Use == SoloUse.Core && trial.Caster != null)
                {
                    result[i] = new SoloAbility(id, row.Name, SoloUse.Core, SoloOrderHint.Live(trial, i, id));
                    continue;
                }
#endif
''' + live)
    guide = '                "三契与护阵可用 · 额外手令停用，回镇保留装配" : "基础招式可用 · 留痕开核后可用挑星与远岫";'
    edit(hud, guide, choose(guide, guide.replace('三契与护阵可用 · 额外手令停用，回镇保留装配',
                                                 '本人留印与截令 · 留痕开核后可发已装手令')))
    lines = [s for s in read(home)[1].splitlines() if '额外技能槽停用。倒流前留好铃鸮截令，打断需' in s]
    need(len(lines) == 1 and lines[0].startswith('                Label(110,516,680,'), 'summoner home guide')
    edit(home, lines[0], choose(lines[0], '''                Label(110,516,680,$"留痕开核后可发手令。倒流打断需 {DnfPixel.Combat.ManaRules.PetCost(1,true,false,25)} 蓝。",small);'''))

    for name in ('SoloOrders.cs', 'SoloOrders.cs.meta'):
        src, dest = HERE/'Runtime'/name, root/'SoloTrial'/name
        need(dest.resolve() == dest and not dest.is_symlink(), dest)
        initial[dest] = src.read_bytes() if undo else None
        pending[dest] = None if undo else src.read_bytes()
    for f, content in initial.items():
        need(f.resolve() == f and not f.is_symlink() and (not f.exists() if content is None else
             f.is_file() and f.stat().st_nlink == 1 and f.read_bytes() == content), 'source conflict: ' + str(f))

    written = []
    try:
        for f, content in pending.items():
            if content is None:
                f.unlink()
                written.append(f)
            else:
                with f.open('xb' if initial[f] is None else 'wb') as output:
                    written.append(f)
                    output.write(content)
    except OSError:
        for f in reversed(written):
            if initial[f] is None:
                f.unlink()
            else:
                f.write_bytes(initial[f])
        raise
    return written


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('--undo', action='store_true')
    args = parser.parse_args()
    print('P109 files:', len(apply(args.project, undo=args.undo)))
