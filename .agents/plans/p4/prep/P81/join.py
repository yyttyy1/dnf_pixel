"""Install the V12 expedition delta on an unsigned P80 + P79 private copy."""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')


def need(ok, msg):
    if not ok:
        raise ValueError('P81: ' + str(msg))


def apply(project):
    project = Path(project).absolute()
    need(project.name == 'Project' and project.is_relative_to(TMP) and
         project.relative_to(TMP).parts[0].startswith('p4-prep-') and
         project.resolve(strict=True) == project and not (project.parent/'candidate.sha256').exists(),
         'expected unsigned private Project')
    root = project/RT
    old, pending = {}, {}

    def read(name):
        path = root/(name+'.cs')
        need(path.resolve(strict=True) == path and path.stat().st_nlink == 1, path)
        if path not in old:
            old[path] = path.read_bytes()
        return path, old[path].decode('utf8').replace('\r\n', '\n')

    def revise(name, changes):
        path, text = read(name)
        for anchor, replacement in changes:
            need(text.count(anchor) == 1, f'{name}: {anchor}')
            text = text.replace(anchor, replacement)
        pending[path] = (text.replace('\n', '\r\n') if b'\r\n' in old[path] else text).encode()

    for name, symbol in [('Combat/SummonPact', 'public IOrderView Orders'),
                         ('Combat/OrderBattle', 'event Action<OrderEvent> OrderSignal'),
                         ('Eraser/LockedSlots', 'FreezeSlots('),
                         ('Adventure/ExpeditionSession', 'new EraserRaid(catalog.Config, seed, jobs, builds, slots)')]:
        need(symbol in read(name)[1], 'prerequisite: ' + name)

    revise('Adventure/ExpeditionForms', [
        ('const string Version = "1.1-C2";', 'const string Version = "1.2-orders-1";'),
        ('job == CharacterClassCatalog.Swordsman && SwordForms.Includes(id);',
         '''job == CharacterClassCatalog.Swordsman ? SwordForms.Includes(id) :
            job == CharacterClassCatalog.Summoner && SummonPact.ChoiceSlot(id) >= 0;'''),
        ('if (member == null || member.Job != jobs[i]) return false;',
         'if (member == null || member.Job != jobs[i] || !ExpeditionOrders.Matches(member, i, locked[i])) return false;'),
        ('float cd = id == SwordForms.Lift ?', '''if (member.Orders != null) return label + member.Orders.Hint(i, member);
                float cd = id == SwordForms.Lift ?''')])
    revise('Eraser/EraserRaid', [('builds[i], lockedSlots[i]);', 'builds[i], lockedSlots[i], Pair ? i : -1);')])
    revise('Eraser/RaidFrame', [('public string FormId, FormSegment;', '''public ExpeditionOrders Orders;
        public string FormId, FormSegment;''')])
    revise('Eraser/RaidFighter', [
        ('Only the two locked sword forms can use optional slots, during open Core.',
         'Optional slots are limited to the open Core; summoner orders are for pairs only.'),
        ('readonly BattleSimulation caster;', '''readonly BattleSimulation caster;
        readonly int orderOwner;
        readonly ExpeditionOrders.Ledger orders;'''),
        ('CombatBuild build, string[] slots = null)', 'CombatBuild build, string[] slots = null, int owner = -1)'),
        ('caster = new BattleSimulation(data, false, build);', '''orderOwner = owner;
                caster = new BattleSimulation(data, false, build, owner >= 0 ? slots : null);
                if (owner >= 0)
                {
                    orders = new ExpeditionOrders.Ledger();
                    caster.OrderSignal += orders.Observe;
                }'''),
        ('FormId = sword?.FormId,', '''Orders = orders?.Read(orderOwner, caster),
                FormId = sword?.FormId,''')])
    revise('SoloTrial/TrialCaster', [
        ('Tick(new CombatCommand(input.Horizontal, input.Depth, input.BasicAttack, input.Chase,',
         '''// Forward only an edge in its original frozen slot, during an open Core.
            // A solo caster has no such slots. Never buffer a request from an earlier phase.
            string Edge(int i, string id) => phase == Mechanic.Core && open && id == SummonSlot(i) ? id : null;
            Tick(new CombatCommand(input.Horizontal, input.Depth, input.BasicAttack, input.Chase,'''),
        ('input.Break, input.Guard, input.Jump, updraft: input.Updraft,', '''input.Break, input.Guard, input.Jump,
                Edge(0, input.EquippedSkillId), Edge(1, input.SecondSkillId), Edge(2, input.ThirdSkillId),
                updraft: input.Updraft,''')])

    for name in ('ExpeditionOrders.cs', 'ExpeditionOrders.cs.meta'):
        pending[root/'Eraser'/name] = (HERE/'Runtime'/name).read_bytes()
    for path, content in old.items():
        need(path.resolve() == path and path.stat().st_nlink == 1 and path.read_bytes() == content, path)
    for path in pending.keys() - old.keys():
        need(path.resolve() == path and not path.exists() and not path.is_symlink(), path)
    for path, data in pending.items():
        with path.open('wb' if path in old else 'xb') as output:
            output.write(data)
    return list(pending)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    print('P81:', len(apply(parser.parse_args().project)), 'network changes')
