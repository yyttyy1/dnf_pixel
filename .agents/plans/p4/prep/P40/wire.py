"""Install the P40 book on a fresh private P38 + P39 Campaign copy."""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')


def apply(project):
    project = Path(project).absolute()
    root = project / RT
    if (root.resolve(strict=True) != root or not project.is_relative_to(TMP) or
            project.is_relative_to(TMP / 'p4-j26') or (project.parent/'candidate.sha256').exists()):
        raise ValueError('P40 needs an isolated, unfrozen Campaign copy')
    for path, symbol in [('Combat/SummonPact.cs', 'public IOrderView Orders'),
                         ('Progression/SkillLoadout.cs', 'SwordForms.Lift, SwordForms.Arc'),
                         ('Adventure/Campaign.cs', 'Trial.FormSlot(i)')]:
        if symbol not in (root/path).read_text('utf8'):
            raise ValueError('Missing P38/P39 prerequisite: ' + symbol)

    pending = {}

    def change(name, before, after):
        f = root / (name + '.cs')
        if f.resolve() != f or f.stat().st_nlink != 1:
            raise ValueError('Unexpected link: ' + name)
        text = pending[f] if f in pending else f.read_text('utf8')
        if text.count(before) != 1:
            raise ValueError(f'P40 anchor mismatch: {name} : {before[:64]}')
        pending[f] = text.replace(before, after)

    def remove(name, start, end, replace=''):
        text = (root / (name + '.cs')).read_text('utf8')
        a = text.index(start)
        change(name, text[a:text.index(end, a)], replace)

    # A regular equip request never grants a skill. Recheck the explicit study offer on
    # the service's transaction clone, then let SkillLoadout validate the expected old ID.
    service = 'Progression/ProgressionService'
    signature = 'public bool TrySetSkill(DnfPixel.Input.InputActionId action, string expected, string next, out string message)'
    change(service, signature, signature + '''
            => TrySetSkill(action, expected, next, false, out message);

        internal bool TrySetSkill(DnfPixel.Input.InputActionId action, string expected, string next, bool study, out string message)''')
    change(service, 'if (SwordForms.CanStudy(candidate, catalog.Config, next)) candidate.unlockedSkills.Add(next);', '''if (study)
                {
                    if (!SkillBook.CanStudy(candidate, catalog.Config, next)) return "补学条件已变化，请重新选择";
                    candidate.unlockedSkills.Add(next);
                }''')
    campaign = 'Adventure/Campaign'
    change(campaign, 'internal bool SetSkill(InputActionId slot, string expected, string next)',
           'internal bool SetSkill(InputActionId slot, string expected, string next, bool study = false)')
    change(campaign, 'Service.TrySetSkill(slot, expected, next, out Message)',
           'Service.TrySetSkill(slot, expected, next, study, out Message)')
    change(campaign, '"已装配 · " + config.Skill(next).name;',
           '(study ? "已补学并装配 · " : "已装配 · ") + config.Skill(next).name;')

    world = 'Adventure/WorldDriver'
    change(world, 'if (shortcut != 0) shortcut = 0;', '''if (Panel == 3) game.Book.Reset();
            if (shortcut != 0) shortcut = 0;''')
    change(world, 'if (blocked) { Freeze(); return; }', '''if (blocked) { Freeze(); return; }
            if (Panel == 3 && !game.InRoom && !game.Pending && !controls.Paused && !game.Trail.Active)
            {
                keys.Poll();
                if (keys.IsPressed(Mute)) controls.ToggleSound?.Invoke();
                if (game.Book.Read(keys.IsPressed)) Close();
                keys.ClearUnconsumed();
                return;
            }''')
    remove('Adventure/CampaignHud', '        void Skills()', '        void Workshop()')
    change('Adventure/CampaignHud', '"技能  ·  装配"', '"技能学习与装配"')
    change('Adventure/CampaignTown', '"技能装配", journal ?', '"技能学习与装配", journal ?')
    change('Adventure/CampaignTown', '"查看和装配已学技能"', '"了解招式、补学和装配章节技能"')
    remove('Features/guide/GuideHud', '            Label(24,244,401,"道场', '            Label(470,65,401,tips.Summoner',
           '            var tips = Tactics;\n            GuideSkills(tips);\n')
    tips = 'Features/guide/JourneyTips'
    change(tips, '                    SwordForms.Lift =>', '''                    DnfPixel.SummonTactics.OrderState.Arc => Use(Chase,"召火狐") + "，换位再按收回",
                    DnfPixel.SummonTactics.OrderState.Wall => Use(Guard,"召矿甲犰") + "，到垒后挡一次飞弹",
                    SwordForms.Lift =>''')
    bar = 'Adventure/SummonBar'
    change(bar, 'k == 0 ? "需火狐" : k == 2 ? "需铃鸮" : k == 3 ? "需矿甲犰" : "需伙伴"',
           'SummonPact.ChoicePet(k) switch { 0 => "需火狐", 1 => "需铃鸮", 2 => "需矿甲犰", _ => "需伙伴" }')
    change(bar, 'text = SummonPact.ChoiceName(k) + "  " + (cd > 0 ?', '''string prompt = DnfPixel.Progression.SkillBook.Prompt(id,s.Orders);
                    text = SummonPact.ChoiceName(k) + "  " + (prompt ?? (cd > 0 ?''')
    change(bar, '蓝  {hint}");', '蓝  {hint}"));')
    additions = {}
    for src in sorted((HERE/'Runtime').glob('*.cs*')):
        dest = root/'Adventure'/src.name
        if dest.exists() or dest.resolve() != dest:
            raise ValueError('P40 path collision: ' + str(dest))
        additions[dest] = src.read_bytes()
    for dest, content in pending.items():
        dest.write_bytes(content.encode('utf8'))
    for dest, data in additions.items():
        dest.write_bytes(data)
    return [*pending, *additions]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    apply(parser.parse_args().project)
