"""Add P39 to an isolated Campaign copy. Refuse stale or ambiguous anchors before writing."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
RT = 'Assets/Campaign/Runtime'
PACT, BATTLE, CORE, GEAR = ('Combat/SummonPact.cs', 'Combat/SummonBattle.cs',
                            'Combat/BattleSimulation.cs', 'Progression/SummonGear.cs')


def apply(project):
    root = Path(project).resolve() / RT
    if not root.resolve().is_relative_to(TMP) or root.resolve().is_relative_to(TMP / 'p4-j26'):
        raise ValueError('Pass an isolated project copy under .agents/tmp')
    staged = {}
    for rel in (PACT, BATTLE, CORE, GEAR):
        file = root / rel
        if not file.resolve().is_relative_to(root) or file.stat().st_nlink != 1:
            raise ValueError('Expected independent source copy: ' + rel)
        staged[rel] = file.read_bytes().decode('utf8').replace('\r\n', '\n')

    def change(rel, before, after, count=1):
        if staged[rel].count(before) != count:
            raise ValueError('P39 anchor mismatch: ' + rel + ': ' + before)
        staged[rel] = staged[rel].replace(before, after)

    for rel in (PACT, BATTLE):
        change(rel, 'using System;', 'using System;\nusing DnfPixel.SummonTactics;')
    anchor = '("summoner_shelter", "镇场", 44, 40, 1680,  0,  2)'
    change(PACT, anchor, anchor + ''',
            ("summoner_return_arc", "折返令", 15, 20, 600, OrderState.ArcPower, 0),
            ("summoner_step_wall", "踏垒令", 30, 24, 960, OrderState.WallPower, 2)''')
    change(PACT, '''internal SummonPact(Func<long, Func<SummonEvent, bool, SummonBonus>> factory)
        { Gear = factory?.Invoke(RunId); }''', '''internal readonly OrderState orders = new OrderState();
        public IOrderView Orders => orders;

        internal SummonPact(Func<long, Func<SummonEvent, bool, SummonBonus>> factory,
            Action<OrderLeg> resolve, Action<OrderLeg> close)
        {
            Gear = factory?.Invoke(RunId);
            orders.Resolve += resolve;
            orders.Closed += close;
        }''')
    change(PACT, 'Recall = Shelter = 0;', 'orders.Clear();\n            Recall = Shelter = 0;')
    for rel, count in ((BATTLE, 2), (CORE, 1)):
        change(rel, 'new SummonPact(summonGear)', 'new SummonPact(summonGear, ResolveOrder, CloseOrder)', count)
    change(BATTLE, 's.AgeOneTick();', '''s.AgeOneTick();
            s.orders.Tick(s.IsActive(0) ? s.Instance[0] : 0, s.IsActive(2) ? s.Instance[2] : 0);
            if (EnemiesRemaining() == 0) return default;''')
    cd = 'if (s.ChoiceTimers[choice] > 0) return SkillAvailability.Cooldown;'
    change(BATTLE, cd, '''if (id == OrderState.Arc && s.Orders.ReturnTicks > 0 && s.IsActive(0)) return SkillAvailability.Ready;
            ''' + cd + '''
            if (id == OrderState.Arc && s.Orders.ArcWindup > 0 ||
                id == OrderState.Wall && (s.Orders.WallWindup > 0 || s.Orders.WallTicks > 0)) return SkillAvailability.Busy;''')
    anchor = 's.ChoiceTimers[choice] = Math.Max(1, (int)Math.Round(SummonPact.ChoiceRest(choice) * build.cooldownScale));'
    change(BATTLE, anchor, '''if (id == OrderState.Arc || id == OrderState.Wall)
                {
                    CastOrder(choice, id, pet);
                    return;
                }
                ''' + anchor)
    change(BATTLE, 's.Recall = SummonPact.RecallTime;', 's.orders.CancelArc();\n                    s.Recall = SummonPact.RecallTime;')
    change(BATTLE, 'if (s.Phased) return true;', 'if (s.Phased || WallDefends(enemy, attack, front)) return true;')
    change(CORE, 'Summon?.CancelFeather();', 'Summon?.CancelFeather();\n            Summon?.orders.CancelArc();')
    change(GEAR, 'case "summon.command.drive":', '''case "summon.command.return_arc":
                    case "summon.command.step_wall":
                    case "summon.command.drive":''')

    additions = {root / 'Combat' / f.name: f.read_bytes() for f in sorted((HERE / 'Runtime').glob('*.cs*'))}
    if any(f.exists() or f.is_symlink() for f in additions):
        raise ValueError('P39 already installed or path collision')
    for rel, source in staged.items():
        (root / rel).write_bytes(source.encode('utf8'))
    for file, data in additions.items():
        file.write_bytes(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    apply(parser.parse_args().project)
