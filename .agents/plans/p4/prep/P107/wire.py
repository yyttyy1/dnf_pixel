"""P80 modes -> P94 (full) -> P107. Install on a private unsigned copy only."""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')


def need(ok, why):
    if not ok:
        raise ValueError('P107: ' + str(why))


def apply(project, *, undo=False):
    project = Path(project).absolute()
    root = project/RT
    need(project.name == 'Project' and project.is_relative_to(TMP) and
         project.relative_to(TMP).parts[0].startswith('p4-prep-p') and root.resolve(strict=True) == root and
         not any((p/'candidate.sha256').exists() for p in (project, *project.parents) if p.is_relative_to(TMP)),
         'expected private unfrozen Project')
    before, pending = {}, {}

    def read(rel):
        path = root/(rel+'.cs')
        need(path.resolve(strict=True) == path and path.is_file() and path.stat().st_nlink == 1, path)
        before[path] = path.read_bytes()
        return path, before[path]

    def edit(rel, *pairs):
        path, data = read(rel)
        nl = b'\r\n' if b'\r\n' in data else b'\n'
        for old, new in pairs:
            if undo:
                old, new = new, old
            left, right = (s.encode().replace(b'\n', nl) for s in (old, new))
            need(data.count(left) == 1, f'missing or ambiguous {rel}: {old}')
            data = data.replace(left, right)
        pending[path] = data

    for rel, anchor in [('Combat/ManaRules', 'int RecallBoostCost'), ('Combat/SummonPact','ManaRules.ChoiceCost'),
                        ('Combat/SummonBattle','ManaRules.PetCost(i, summon, renew,'),
                        ('Combat/BattleSimulation','ManaRules.IdlePerSecond'),
                        ('SoloTrial/TrialPlayer','ManaRules.Price(id, form.MpCost)'),
                        ('Progression/SummonGrowth','ManaRules.PetCost(1,false,false,25)'),
                        ('Adventure/SoloAbilities','ManaRules.Price(id,game.Service.Catalog.Config.Skill(id).mp)'),
                        ('Eraser/ExpeditionOrders','int cost = SummonPact.ChoiceCost(choice);')]:
        need(anchor.encode() in read(rel)[1], 'missing P80 modes + full P94: ' + rel)

    edit('Adventure/ExpeditionForms',
         ('internal const string Version = "1.2-orders-1";', 'internal const string Version = ExpeditionMana.Version;'),
         ('member.Mp < skill.mp ? "缺蓝" : skill.mp + "蓝"',
          'member.Mp < ManaRules.Price(id, skill.mp) ? "缺蓝" : ManaRules.Price(id, skill.mp) + "蓝"'))
    edit('Features/j28/ExpeditionSeat', ('writer.Write(ExpeditionForms.Version);',
         'writer.Write(ExpeditionForms.Version);\n            ExpeditionMana.Write(writer);'))
    edit('SoloTrial/TrialPlayer', ('internal float TrialBreakCooldown =>',
         'internal float TrialBreakCost => costs[CombatAction.Break];\n        internal float TrialBreakCooldown =>'))
    edit('Eraser/RaidFighter', ('cost = config.Skill("swordsman_break").mp;', 'cost = sword.TrialBreakCost;'))
    edit('Features/finale/HomecomingHud', ('"额外技能槽停用。倒流前留好铃鸮截令，打断需 25 蓝。"',
         '$"额外技能槽停用。倒流前留好铃鸮截令，打断需 {DnfPixel.Combat.ManaRules.PetCost(1,true,false,25)} 蓝。"'))
    edit('Adventure/SoloForms', ('trial.Mp < skill.mp ? "蓝量不足" : $"{skill.mp:0} 蓝"',
         'trial.Mp < ManaRules.Price(id,skill.mp) ? "蓝量不足" : $"{ManaRules.Price(id,skill.mp):0} 蓝"'))
    edit('Adventure/TrialCueHud', ('Key(Chase)+" 追斩"', 'Key(Chase)+(ManaRules.Light ? $" 追斩{ManaRules.Price(\"swordsman_chase\",20)}蓝" : " 追斩")'),
         ('Key(Break)+" 破势"', 'Key(Break)+(ManaRules.Light ? $" 破势{ManaRules.BreakCost}蓝" : " 破势")'))
    edit('Features/sword/SwordPage', ('{skill.mp} 蓝', '{ManaRules.Price(skill.id, skill.mp)} 蓝'))
    edit('Features/mobility/MobilityHud', ('b.Mp < 12 ? "需要 12 蓝"', 'b.Mp < ManaRules.CrossingCost ? $"需要 {ManaRules.CrossingCost} 蓝"'))
    edit('Features/boss2/ForemanHud', ('b.Mp >= 25 &&', 'b.Mp >= (b.Summon == null ? ManaRules.BreakCost : ManaRules.PetCost(1,false,false,25)) &&'))
    edit('Adventure/RangeDrill', ('Spent += config.Skill("swordsman_chase").mp;', 'Spent += ManaRules.Price("swordsman_chase",config.Skill("swordsman_chase").mp);'),
         ('Spent += 25;', 'Spent += ManaRules.BreakCost;'), ('Spent += 12;', 'Spent += ManaRules.CrossingCost;'),
         ('Spent += config.Skill(id).mp;', 'Spent += ManaRules.Price(id,config.Skill(id).mp);'))
    edit('Adventure/CampaignHud', ('status == SkillAvailability.LowMp ? "   蓝量不足" : "");',
         'status == SkillAvailability.LowMp ? "   蓝量不足" : ManaRules.Light ? $"   {ManaRules.Price(id,config.Skill(id).mp)} 蓝" : "");'))
    edit('Eraser/RaidHudPanels',
         ('string cd = me.Cooldown > 0 ? Life(me.Cooldown) : "";',
          'string cd = me.Cooldown > 0 ? Life(me.Cooldown) : Combat.ManaRules.Light ? " " + Count(me.Cost) + "蓝" : "";'),
         ('me.Summoner ? "火狐"+Life(me.FoxLife) : "追斩",Dim',
          '''Combat.ManaRules.Light ?
                    (me.Summoner ? "火狐"+Life(me.FoxLife)+" "+Combat.ManaRules.PetCost(0,me.FoxLife == 0,false,me.FoxLife == 0 ? 32 : 20) :
                        "追斩 "+Combat.ManaRules.Price("swordsman_chase",20))+"蓝" :
                    me.Summoner ? "火狐"+Life(me.FoxLife) : "追斩",Dim'''),
         ('me.Summoner ? "矿甲犰"+Life(me.StoneLife) : "回风守",Dim',
          '''me.Summoner ? "矿甲犰"+(Combat.ManaRules.Light && me.StoneLife == 0 ?
                    " "+Combat.ManaRules.PetCost(2,true,false,22)+"蓝" : Life(me.StoneLife)) : "回风守",Dim'''))

    for src in (HERE/'Runtime').glob('*.cs*'):
        target = root/'Eraser'/src.name
        need(target.resolve() == target and not target.is_symlink(), target)
        before[target] = src.read_bytes() if undo else None
        pending[target] = None if undo else src.read_bytes()
    for f, data in before.items():
        need(f.resolve() == f and not f.is_symlink() and (not f.exists() if data is None else
             f.is_file() and f.stat().st_nlink == 1 and f.read_bytes() == data), 'conflict: '+str(f))
    written = []
    try:
        for f, data in pending.items():
            if data is None:
                f.unlink()
                written.append(f)
            else:
                with f.open('xb' if before[f] is None else 'wb') as out:
                    written.append(f)
                    out.write(data)
    except OSError:
        for f in reversed(written):
            if before[f] is None:
                f.unlink()
            else:
                f.write_bytes(before[f])
        raise
    return written


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('--undo', action='store_true')
    args = parser.parse_args()
    print('P107 files:', len(apply(args.project, undo=args.undo)))
