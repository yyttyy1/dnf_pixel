"""Install in an isolated, unfrozen P workspace. No compilation symbol = J30 behavior."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')


def apply(project, *, with_hud=True):
    project = Path(project).absolute()
    root = project / RT
    if (not project.is_relative_to(TMP) or project == TMP or root.resolve(strict=True) != root or
            not project.relative_to(TMP).parts[0].startswith('p4-prep-p') or
            any((p/'candidate.sha256').exists() for p in (project, *project.parents) if p.is_relative_to(TMP))):
        raise ValueError('P94 requires a private, unfrozen .agents/tmp/p4-prep-p*/ copy')
    edits = {}

    def edit(rel, pairs):
        p = root / rel
        if p.resolve(strict=True) != p or p.stat().st_nlink != 1:
            raise ValueError(f'linked input: {p}')
        data = edits[p] if p in edits else p.read_bytes()
        nl = b'\r\n' if b'\r\n' in data else b'\n'
        for before, after in pairs:
            old, new = [s.encode().replace(b'\n', nl) for s in (before, after)]
            if data.count(old) != 1:
                raise ValueError(f'P94 mismatch: {rel}: {before}')
            data = data.replace(old, new)
        edits[p] = data

    for src in sorted((HERE/'Runtime').glob('*.cs*')):
        target = root / 'Combat' / src.name
        if target.exists() or target.is_symlink() or target.resolve() != target:
            raise ValueError(f'P94 collision: {target}')
        edits[target] = src.read_bytes()

    edit('Combat/BattleSimulation.cs', [
        ('public float Mp { get; private set; }', '''public float Mp { get; private set; }
        int manaTick;
        float PursuitCost => ManaRules.Price("swordsman_chase", chase.MpCost);'''),
        ('Mp >= chase.MpCost', 'Mp >= PursuitCost'),
        ('StartAction(CombatAction.Chase, chase.MpCost);', 'StartAction(CombatAction.Chase, PursuitCost);'),
        ('Mp >= 25 &&', 'Mp >= ManaRules.BreakCost &&'),
        ('StartAction(CombatAction.Break, 25);', 'StartAction(CombatAction.Break, ManaRules.BreakCost);'),
        ('Mp + 25);\n                        @break.ClearCooldown();', 'Mp + ManaRules.BreakCost);\n                        @break.ClearCooldown();'),
        ('Mp < slot.Definition.mp', 'Mp < ManaRules.Price(slot.Definition.id, slot.Definition.mp)'),
        ('StartAction(CombatAction.EquippedSkill, slot.Definition.mp);', 'StartAction(CombatAction.EquippedSkill, ManaRules.Price(slot.Definition.id, slot.Definition.mp));'),
        ('Mp < 12)', 'Mp < ManaRules.CrossingCost)'), ('Mp -= 12;', 'Mp -= ManaRules.CrossingCost;'),
        ('private void BeginRoom()\n        {', 'private void BeginRoom()\n        {\n            manaTick = 0;'),
        ('bool hasTargets = EnemiesRemaining() > 0;', '''bool hasTargets = EnemiesRemaining() > 0;
            // No income in menus, while clearing, or from repeated retry/focus changes.
            if (hasTargets && ManaRules.Light && ++manaTick == 120)
            {
                manaTick = 0;
                Mp = Math.Min(MaxMp, Mp + ManaRules.IdlePerSecond);
            }''')])

    edit('Combat/SummonPact.cs', [('int ChoiceCost(int i) => choices[i].cost;',
        'int ChoiceCost(int i) => ManaRules.ChoiceCost(choices[i].id, choices[i].cost);')])
    edit('Combat/SummonBattle.cs', [
        ('int cost = pursuit ? 20 : intercept ? 25 : bash ? 0 : pactCosts[i];',
         'int cost = ManaRules.PetCost(i, summon, renew, pursuit ? 20 : intercept ? 25 : bash ? 0 : pactCosts[i]);'),
        ('"回哨 · 下一次指令增伤"', '(ManaRules.Light ? "回哨 · 追截撞命中有4蓝则增伤" : "回哨 · 下一次指令增伤")'),
        ('int ReportSummon(string kind, string outcome, float amount, long command, int slot = -1, bool hit = false)',
         '''// A successful paid boost belongs to its original command, not a synthetic extra action.
        SummonEvent? pendingBoost;
        void PublishBoost(bool hit)
        {
            if (!(pendingBoost is SummonEvent e)) return;
            pendingBoost = null;
            int surcharge = hit ? ManaRules.RecallBoostCost : 0;
            Mp -= surcharge;
            SummonSignal?.Invoke(new SummonEvent(e.RunId, e.CommandSequence, e.PetInstanceId,
                e.AttackSequence, e.Kind, e.Outcome, e.Amount + surcharge));
        }

        int ReportSummon(string kind, string outcome, float amount, long command, int slot = -1, bool hit = false, bool defer = false)'''),
        ('SummonSignal?.Invoke(e);', 'if (defer) pendingBoost = e;\n            else SummonSignal?.Invoke(e);'),
        ('int Order(string key, string outcome, int cost = 0, int slot = -1)',
         'int Order(string key, string outcome, int cost = 0, int slot = -1, bool defer = false)'),
        ('ReportSummon(kind, outcome, cost, ++Summon.Sequence, slot);',
         'ReportSummon(kind, outcome, cost, ++Summon.Sequence, slot, defer: defer);'),
        ('int bonus = Order(familiarKeys[i], outcome, cost, i);', '''bool boost = s.Recall > 0 && (pursuit || intercept || bash) && Mp >= cost + ManaRules.RecallBoostCost;
            int bonus = Order(familiarKeys[i], outcome, cost, i, boost && ManaRules.Light);'''),
        ('if (s.Recall > 0) power *= 1.5f;\n            if (PetStrike(i, outcome, power, intercept) > 0) s.Recall = 0;',
         '''if (boost) power *= 1.5f;
            if (PetStrike(i, outcome, power, intercept) > 0 && boost) s.Recall = 0;
            PublishBoost(false); // no target, or shielded: base charge only'''),
        ('ReportSummon(kind, outcome, damage, s.Sequence, i, true);',
         'PublishBoost(true);\n            ReportSummon(kind, outcome, damage, s.Sequence, i, true);')])

    if with_hud:
        edit('Adventure/SummonBar.cs', [
            ('"追令 20蓝","32蓝"', '$"追令 {ManaRules.PetCost(0,false,false,20)}蓝",$"{ManaRules.PetCost(0,true,false,32)}蓝"'),
            ('"截令 25蓝","并截令 25蓝"', '$"截令 {ManaRules.PetCost(1,false,false,25)}蓝",$"并截令 {ManaRules.PetCost(1,true,false,25)}蓝"'),
            ('"冲撞","22蓝"', '"冲撞",$"{ManaRules.PetCost(2,true,false,22)}蓝"')])
        if (root/'Adventure/SkillBookHud.cs').exists():
            edit('Adventure/SkillBookHud.cs', [
                ('{skill.mp:0}', '{ManaRules.Price(skill.id, skill.mp):0}'),
                ('"有伙伴时召回，强化三秒内的下一令。会取消待收的折返令。"',
                 'ManaRules.Light ? "召回取消折返。3秒内追截撞命中有4蓝才扣费增伤。" : "有伙伴时召回，强化三秒内的下一令。会取消待收的折返令。"')])
        else:
            edit('Adventure/CampaignHud.cs', [
                ('{skill.mp:0}', '{ManaRules.Price(skill.id, skill.mp):0}'),
                ('"    召回伙伴，强化下一令"', 'ManaRules.Light ? "    追截撞命中有4蓝则增伤" : "    召回伙伴，强化下一令"')])
    if with_hud and with_hud!='book':
        edit('Progression/SummonGrowth.cs', [
            ('"火狐·追令", 20, 480', '"火狐·追令", ManaRules.PetCost(0,false,false,20), 480'),
            ('"铃鸮·截令", 25, 960', '"铃鸮·截令", ManaRules.PetCost(1,false,false,25), 960')])
        edit('Adventure/Campaign.cs', [('cost = config.Skill(Skill).mp;', 'cost = ManaRules.Price(Skill, config.Skill(Skill).mp);')])
        trial = [
            ('costs.Add(action, config.Skill(id).mp);', 'costs.Add(action, ManaRules.Price(id, config.Skill(id).mp));'),
            ('float chaseWindow, jump, hurt, breakScale;', 'int manaTick;\n        float chaseWindow, jump, hurt, breakScale;'),
        ]
        face = 'if (input.Horizontal != 0) Facing = input.Horizontal;'
        if (root/'Adventure/SoloForms.cs').exists():
            face = 'if (FormId == null && input.Horizontal != 0) Facing = input.Horizontal;'
            trial += [('Mp < form.MpCost', 'Mp < ManaRules.Price(id, form.MpCost)'),
                      ('Mp -= form.MpCost;', 'Mp -= ManaRules.Price(id, form.MpCost);')]
            if (root/'Adventure/SoloAbilities.cs').exists():
                edit('Adventure/SoloAbilities.cs', [
                    ('{skill.mp:0}', '{ManaRules.Price(skill.id,skill.mp):0}'),
                    ('mp = game.Service.Catalog.Config.Skill(id).mp;', 'mp = ManaRules.Price(id,game.Service.Catalog.Config.Skill(id).mp);'),
                    ('{game.Service.Catalog.Config.Skill(id).mp:0}', '{ManaRules.Price(id,game.Service.Catalog.Config.Skill(id).mp):0}')])
            else:
                for hud in ('Adventure/SoloForms.cs','Adventure/TrialCueHud.cs'):
                    old = 'Mp < skill.mp ? "蓝量不足" : $"{skill.mp:0} 蓝"'
                    edit(hud, [(old, old.replace('skill.mp','ManaRules.Price(skill.id, skill.mp)'))])
        trial.append((face, '''if (ManaRules.Light && ++manaTick == 120)
            {
                manaTick = 0;
                Mp = Math.Min(build.maxMp, Mp + ManaRules.IdlePerSecond);
            }
            ''' + face))
        edit('SoloTrial/TrialPlayer.cs', trial)
        for rel in ('Adventure/TrialCues.cs','SoloTrial/SoloTrial.cs'):
            edit(rel,[('config.Skill("swordsman_break").mp','ManaRules.Price("swordsman_break", config.Skill("swordsman_break").mp)')])
        edit('Adventure/TrialCueHud.cs', [
            ('"召唤32蓝","追令20蓝",32', '$"召唤{ManaRules.PetCost(0,true,false,32)}蓝",$"追令{ManaRules.PetCost(0,false,false,20)}蓝",ManaRules.PetCost(0,false,true,32)'),
            ('"召唤并截令25蓝","截令25蓝",28', '$"召唤并截令{ManaRules.PetCost(1,true,false,25)}蓝",$"截令{ManaRules.PetCost(1,false,false,25)}蓝",ManaRules.PetCost(1,false,true,28)'),
            ('"召唤22蓝","冲撞",22', '$"召唤{ManaRules.PetCost(2,true,false,22)}蓝","冲撞",ManaRules.PetCost(2,false,true,22)')])
    for p, data in edits.items():
        p.write_bytes(data)
    return list(edits)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('--core-only', action='store_true')
    args = parser.parse_args()
    print('P94 files:', len(apply(args.project, with_hud=not args.core_only)))
