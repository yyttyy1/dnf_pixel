"""Local solo-only adaptation of P81/P94/P107/P109 on V15. No upstream installs."""
from join import HERE, BASE, PREP, RT, read, need, once


def layers(parent):
    delta={}
    def update(name,*pairs):
        k=RT+name+'.cs'
        raw=read(BASE/'Project'/k,parent[k])
        src=raw.decode().replace('\r\n','\n')
        for a,b in pairs: src=once(src,a,b)
        delta[k]=(src.replace('\n','\r\n') if b'\r\n' in raw else src).encode()

    def enabled(s): return '#if P109_SOLO_ORDERS\n'+s+'\n#endif'
    def switch(a,b): return (a,enabled(b+'\n#else\n'+a))
    def template(f): return read(f).decode().replace('\r\n','\n')

    # P94 is already present in V12+ but the global light switch also changes
    # swords, echo, story rooms and peers. Extract its two existing price tables.
    update('Combat/ManaRules',
        ('public static int RecallBoostCost => Light ? 4 : 0;', '''internal const int LightBoost = 4, LightIdle = 2;
        public static int RecallBoostCost => Light ? LightBoost : 0;'''),
        ('int IdlePerSecond => Light ? 2 : 0;', 'int IdlePerSecond => Light ? LightIdle : 0;'),
        ('if (!Light) return original;\n            return id switch', '''return Light ? LightSkill(id, original) : original;
        }
        internal static int LightSkill(string id, int original)
        {
            return id switch'''),
        ('if (!Light) return original;\n            if (renew)', '''return Light ? LightPet(i, summon, renew, original) : original;
        }
        internal static int LightPet(int i, bool summon, bool renew, int original)
        {
            if (renew)'''),
        ('\n    }\n}', '\n    }\n\n'+template(HERE/'Tariff.cs').rstrip()+'\n}'))
    update('Combat/BattleSimulation',
        ('int manaTick;', 'int manaTick;\n        internal SummonTariff Tariff { get; private set; }'),
        ('hasTargets && ManaRules.Light &&', 'hasTargets && Tariff.Light &&'),
        ('Mp + ManaRules.IdlePerSecond','Mp + Tariff.Idle'))
    update('Combat/SummonBattle',
        ('hit ? ManaRules.RecallBoostCost', 'hit ? Tariff.RecallBoostCost'),
        ('Mp < SummonPact.ChoiceCost(choice)', 'Mp < Tariff.ChoiceCost(choice)'),
        ('"cast", SummonPact.ChoiceCost(choice)', '"cast", Tariff.ChoiceCost(choice)'),
        ('(ManaRules.Light ? "回哨', '(Tariff.Light ? "回哨'),
        ('int cost = ManaRules.PetCost', 'int cost = Tariff.PetCost'),
        ('Mp >= cost + ManaRules.RecallBoostCost', 'Mp >= cost + Tariff.RecallBoostCost'),
        ('boost && ManaRules.Light', 'boost && Tariff.Light'))
    update('Combat/OrderBattle',
        ('int cost = SummonPact.ChoiceCost(choice);', 'int cost = Tariff.ChoiceCost(choice);'),
        (': "踏垒令 · 站在垒后挡一次飞石"',':\n                Tariff.Summit ? "踏垒令 · 不挡首领脉冲" : "踏垒令 · 站在垒后挡一次飞石"'))

    # P107: admission, seat, input, HUD and the interruption itself all use the
    # caster’s current cost. Do not opt a one-seat EraserRaid into campaign rules.
    update('SoloTrial/SoloTrial',
        switch('                rules.MaxMp < SummonGrowth.Project(config,profile.classId).Skill("summoner_mist").mp)) return false;',
               '                rules.MaxMp < SummonTariff.Solo.Intercept)) return false;'),
        ('            Caster = raid.Solo.Caster;', '            Caster = raid.Solo.Caster;\n'+enabled('            Caster?.BeginSoloTrial();')))
    update('Eraser/RaidFighter',
        ('readonly float cost;', 'readonly float cost;\n        float CurrentCost => caster?.Tariff.Summit == true ? caster.TrialInterceptCost : cost;'),
        ('caster.Mp < cost', 'caster.Mp < CurrentCost'),
        ('InterruptCost = cost,', 'InterruptCost = CurrentCost,'))
    call='            Tick(new CombatCommand(input.Horizontal, input.Depth, input.BasicAttack, input.Chase,'
    args='                input.Break, input.Guard, input.Jump, updraft: input.Updraft, traverse: input.Traverse,'
    update('SoloTrial/TrialCaster',
        ('internal float TrialInterceptCost => config.Skill("summoner_mist").mp;',
         'internal float TrialInterceptCost => Tariff.Summit ? Tariff.Intercept : config.Skill("summoner_mist").mp;'),
        (call,enabled('''            // P81 edge filter with a local gate. A raid seat never enters this tariff.
            string Edge(int i, string id) => Tariff.Summit && phase == Mechanic.Core && open && id == SummonSlot(i) ? id : null;''')+'\n'+call),
        (args,'                input.Break, input.Guard, input.Jump,\n'+enabled('                Edge(0, input.EquippedSkillId), Edge(1, input.SecondSkillId), Edge(2, input.ThirdSkillId),')+'\n                updraft: input.Updraft, traverse: input.Traverse,'))

    # P109's binding still happens AFTER the opening tick. The next input edge
    # can use an ID from its original slot. No P79/P81 network schema needed.
    order=template(PREP/'P109/Runtime/SoloOrders.cs')
    order=once(order,'        internal void BindSoloOrders', '''        internal void BeginSoloTrial() => Tariff = SummonTariff.Solo;

        internal void BindSoloOrders''')
    order=once(order,'if (Summon == null || !RoomActive', 'if (!Tariff.Summit || Summon == null || !RoomActive')
    order=order.replace('SummonPact.ChoiceCost(choice)','SummonTariff.Solo.ChoiceCost(choice)').replace('SummonPact.ChoiceCost(k)','caster.Tariff.ChoiceCost(k)').replace('ManaRules.RecallBoostCost','caster.Tariff.RecallBoostCost')
    delta[RT+'SoloTrial/SoloOrders.cs']=order.encode()
    delta[RT+'SoloTrial/SoloOrders.cs.meta']=read(PREP/'P109/Runtime/SoloOrders.cs.meta')
    need(all(k not in parent for k in delta if '/SoloOrders.' in k),'SoloOrders already installed')
    head='        internal string FormSlot(int index) => Active && Caster == null && room.State == TrialState.Fighting &&'
    edge='                Accept(0,input.EquippedSkillId), Accept(1,input.SecondSkillId), Accept(2,input.ThirdSkillId)));'
    update('SoloTrial/TrialGate',
        (head,'        internal string FormSlot(int index) =>\n'+enabled('            Caster != null ? SoloOrderSlot(index) :')+'\n            Active && Caster == null && room.State == TrialState.Fighting &&'),
        (edge,edge+'\n'+enabled('            OpenSoloOrders();')))
    preview='            if (summit)\n                return !game.Summoner && SwordForms.Includes(id)'
    live='                if (row.Use != SoloUse.Core || trial.FormSlot(i) != id) continue;'
    update('Adventure/SoloAbilities',
        (preview,enabled('''            if (summit && game.Summoner && SummonPact.ChoiceSlot(id) >= 0)
                return new SoloAbility(id, skill.name, SoloUse.Core, SoloOrderHint.Preview(SummonPact.ChoiceSlot(id)));''')+'\n'+preview),
        (live,enabled('''                if (row.Use == SoloUse.Core && trial.Caster != null)
                {
                    result[i] = new SoloAbility(id, row.Name, SoloUse.Core, SoloOrderHint.Live(trial, i, id));
                    continue;
                }''')+'\n'+live))
    guide='                "三契与护阵可用 · 手令、合奏与变招停用，保留装配" : "基础招式可用 · 留痕开核后可用挑星与远岫";'
    update('Adventure/SoloAbilityHud', switch(guide,guide.replace('三契与护阵可用 · 手令、合奏与变招停用，保留装配','本人留印、截令 · 开核可发手令，合奏与变招停用')))
    update('Features/finale/HomecomingHud',
        switch('                Label(110,516,680,"额外技能槽停用。倒流前留好铃鸮截令，打断需 25 蓝。",small);',
               '                Label(110,516,680,$"留痕开核后可发手令。倒流按 {Key(Break)} 截令，需 {DnfPixel.Combat.SummonTariff.Solo.Intercept} 蓝。",small);'))
    update('Adventure/TrialCueHud',
        ('// The summit owns its simulation. Regional battle slots are deliberately unavailable here.',
         '// Use the room tariff for summons, ordinary commands and renewals.'),
        ('            Panel(22,620,1236,94);','            var fee = caster.Tariff;\n            Panel(22,620,1236,94);'),
        ('"召唤32蓝","追令20蓝",32', '\n                $"召唤{fee.PetCost(0,true,false,32)}蓝",$"追令{fee.PetCost(0,false,false,20)}蓝",fee.PetCost(0,false,true,32)'),
        ('"召唤并截令25蓝","截令25蓝",28', '\n                $"召唤并截令{fee.Intercept}蓝",$"截令{fee.Intercept}蓝",fee.PetCost(1,false,true,28)'),
        ('"召唤22蓝","冲撞",22', '\n                $"召唤{fee.PetCost(2,true,false,22)}蓝","冲撞",fee.PetCost(2,false,true,22)'))
    return delta
