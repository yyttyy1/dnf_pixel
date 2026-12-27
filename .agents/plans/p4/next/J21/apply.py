"""Apply only J21 deltas to an isolated J23 staging project, with exact anchor checks."""
from pathlib import Path
import argparse
import hashlib
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
RUNTIME = Path('Assets/Campaign/Runtime')


def assemble(project):
    project = project.resolve()
    if not project.is_relative_to(ROOT / '.agents/tmp') or project.is_relative_to(ROOT / '.agents/tmp/p4-j16'):
        raise ValueError('Use a private staging project under .agents/tmp; the J16 baseline is read only.')
    changes = {}

    def edit(rel, *replacements):
        path = project / RUNTIME / rel
        old = path.read_bytes()
        text = old.decode('utf-8').replace('\r\n', '\n')
        for before, after in replacements:
            if text.count(before) != 1:
                raise ValueError(f'{rel}: expected one anchor: {before}')
            text = text.replace(before, after)
        changes[path] = (text.replace('\n', '\r\n') if b'\r\n' in old else text).encode('utf-8')

    edit('Combat/CombatActor.cs',
         ('public readonly bool BasicAttack,', 'public readonly SummonHold Held;\n        public readonly bool Ward;\n        public readonly bool BasicAttack,'),
         ('int? traverseY = null)', 'int? traverseY = null,\n            bool ward = false, SummonHold held = SummonHold.None)'),
         ('BasicAttack = basicAttack;', 'Ward = ward; Held = held;\n            BasicAttack = basicAttack;'))
    edit('Combat/BattleSimulation.cs',
         ('public void ClearPendingInput()\n        {', 'public void ClearPendingInput()\n        {\n            Summon?.CancelHolds();'),
         ('TickMobility();', 'TickMobility();\n            if (Summon != null && hasTargets) command = SummonInput(command);'),
         ('private void BeginRoom()\n        {', '''private void BeginRoom()
        {
            if (Summon != null)
            {
                DismissSummons();
                Summon = new SummonPact(summonGear);
            }'''),
         ('if (GuardActive && fromFront)', 'if (Summon != null && DefendSummon(enemy, attack, fromFront)) return;\n            if (GuardActive && fromFront)'),
         ('Hp = Math.Max(0, Hp - taken);', 'if (Summon != null && Summon.IsActive(2)) taken = Math.Max(1, taken - 8);\n            Hp = Math.Max(0, Hp - taken);'),
         ('Phase = BattlePhase.Defeated;', 'DismissSummons();\n                Phase = BattlePhase.Defeated;'),
         ('Phase = BattlePhase.RoomCleared;', 'DismissSummons();\n                Phase = BattlePhase.RoomCleared;'))
    edit('Adventure/M4Game.cs', ('if (focused) return;\n            world.Freeze();',
                               'if (focused) return;\n            game?.Battle?.SuspendSummons();\n            world.Freeze();'))
    edit('Adventure/CampaignControls.cs',
         ('traverseX = x == 0 && y == 0 ? game.Battle.Facing : x;',
          'traverseX = x == 0 && y == 0 && game.Battle.Summon == null ? game.Battle.Facing : x;'),
         ('if (game.ClockFight && keys.IsPressed(Interact)) game.First.UseBell();', '''bool interact = keys.IsPressed(Interact);
            bool rang = game.ClockFight && interact && game.First.UseBell();
            if (game.Battle?.Summon != null && game.Practice == null)
            {
                var first = SummonControls.Read(x, y, keys.IsPressed, keys.IsHeld, rang, traverseX, traverseY);
                var repeat = new CombatCommand(x, y, held: first.Held);
                traverseX = traverseY = null;
                keys.ClearUnconsumed();
                for (int i = 0; i < ticks && game.Running; ++i) game.Tick(i == 0 ? first : repeat);
                return;
            }'''))
    edit('Adventure/CombatSliceView.cs',
         ('private readonly BattleHeroArt motion', 'private SummonArt summoner;\n        private readonly BattleHeroArt motion'),
         ('if (motion.Available)', '''if (battle.Summon != null)
            {
                if (idle) idle.enabled = false;
                if (animator) animator.enabled = false;
                if (summoner == null) summoner = new SummonArt(root);
                sweep.enabled = guardAura.enabled = false;
                summoner.Draw(battle, heroRoot, hero, heroShadow);
                return;
            }
            summoner?.Hide();
            if (motion.Available)'''),
         ('monsterFx.Dispose(); motion.Dispose();', 'summoner?.Dispose(); monsterFx.Dispose(); motion.Dispose();'))
    edit('Adventure/CampaignHud.cs', ('DrawReport();\n            {\n                Panel(22,634,1236,36);',
         '''DrawReport();
            if (game.Battle.Summon != null) { SummonBar(game.Battle.Summon); return; }
            {
                Panel(22,634,1236,36);'''))
    edit('Features/mobility/MobilityHud.cs', ('Card(989,257,Key(Traverse)+"  折霞三渡"', '''if (b.Summon != null)
            {
                int wait = b.Summon.BlinkCooldown;
                Card(989,257,Key(Traverse)+"  星隙移",wait > 0 ? $"冷却 {wait/120f:0.0}s" : "方向 + 瞬移",
                    Gold,1-wait/(float)SummonPact.BlinkRest);
                return;
            }
            Card(989,257,Key(Traverse)+"  折霞三渡"'''))
    edit('Features/boss1/GateBellHud.cs',
         ('instruction = "回蓝 25，追斩就绪！', 'instruction = battle.Summon != null ? "回蓝 25，靠近手击或发令！" : "回蓝 25，追斩就绪！'),
         ('e.IsInterruptible ? "上下走出冲锋线，或贴身按 "', '''battle.Summon != null ? (e.IsInterruptible ? "上下走出冲锋线，或按 " + Key(Break) + " 截令" : "离开锤圈，或用星隙移避开") :
                        e.IsInterruptible ? "上下走出冲锋线，或贴身按 "'''))
    for key in ('ember', 'mist', 'stone'):
        name = Path(f'P4/familiar_motion/{key}.png')
        png = project / 'Assets/Resources' / name
        data = (HERE.parents[1] / 'prep/P03/Resources' / name).read_bytes()
        template = (project / f'Assets/Resources/P4/familiar/{key}.png.meta').read_bytes()
        guid = hashlib.sha256(('J21/' + name.as_posix()).encode()).hexdigest()[:32]
        meta = re.sub(rb'guid: [0-9a-f]{32}', ('guid: ' + guid).encode(), template, count=1)
        for dest, content in ((png, data), (png.with_suffix('.png.meta'), meta)):
            if dest.exists() and dest.read_bytes() != content:
                raise ValueError(f'Conflicting P03 file: {dest}')
            changes[dest] = content
    for src in (HERE / 'Assets').rglob('*'):
        if src.is_file():
            dest = project / src.relative_to(HERE)
            if dest.exists() and src.read_bytes() != dest.read_bytes():
                raise ValueError(f'Conflicting existing file: {dest}')
            changes[dest] = src.read_bytes()
    for path, data in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print('J21', len(changes), 'files assembled in', project)
    return changes


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    assemble(parser.parse_args().project)
