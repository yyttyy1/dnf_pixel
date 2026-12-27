"""Install solo slot feedback on a private unfrozen P80 working copy."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')


def require(ok, why):
    if not ok:
        raise ValueError('P82: ' + str(why))


def apply(project):
    project = Path(project).absolute()
    require(project.name == 'Project' and project.is_relative_to(TMP) and
            project.relative_to(TMP).parts[0].startswith('p4-prep-') and
            project.resolve(strict=True) == project and not (project.parent/'candidate.sha256').exists(),
            'expected a private, unsigned working copy')
    base = project/RT
    before, pending = {}, {}

    def read(name):
        file = base/(name + '.cs')
        require(file.resolve(strict=True) == file and file.stat().st_nlink == 1, file)
        if file not in before:
            before[file] = file.read_bytes()
        return file, pending.get(file, before[file]).decode().replace('\r\n','\n')

    def change(name, old, new):
        file, text = read(name)
        require(text.count(old) == 1, 'missing or ambiguous anchor: '+name+' '+old[:60])
        result = text.replace(old, new)
        pending[file] = (result.replace('\n','\r\n') if b'\r\n' in before[file] else result).encode()

    for name, mark in [('Adventure/Campaign','Trial.FormSlot(i)'), ('Adventure/SkillBook','SkillBook'),
                       ('Combat/SummonPact','public IOrderView Orders'), ('SoloTrial/TrialGate','SwordForms.Includes(skills[index])'),
                       ('Adventure/EchoEncounter','Slots = p.skillLoadout.Snapshot(build);'),
                       ('Eraser/RaidFighter','SwordForms.Reaches('), ('Adventure/SoloForms','void SoloFormStatus()')]:
        require(mark in read(name)[1], 'missing prerequisite: '+name)
    change('Adventure/QuayHud', '''            Panel(276,194,728,320);
            Label(315,221,658,name,title);
            Label(315,275,658,note,body,90);''', '''            if (world.Party == null && !south && !home) SoloDoor(summit,name,note);
            else
            {
                Panel(276,194,728,320);
                Label(315,221,658,name,title);
                Label(315,275,658,note,body,90);
            }''')
    change('Features/finale/HomecomingHud', '留痕时攻核心。只可用普攻、追斩、破势、回风守与跳跃。',
           '普攻、追斩、破势、回风守与跳跃可用。留痕开核再攻。')
    change('Features/finale/HomecomingHud', '额外技能槽在试炼中停用，回镇后保留原装配。',
           '开核时可用已装备的挑星、远岫。其他额外招式停用。')
    # Draw once below the cue strip, keeping the actor, beat count, movement
    # markers and base controls visible. The two-seat HUD uses a separate path.
    change('Adventure/CampaignHud', 'SoloFormStatus();','SoloTrialBar(181);')
    change('Adventure/TrialCueHud', '''            if (t.Caster != null) { TrialSummonBar(t.Caster); return; }
            for (int i = 0; i < Campaign.Slots.Length; i++)
            {
                string id = t.FormSlot(i);
                if (id == null) continue;
                var skill = config.Skill(id);
                float cd = t.FormCooldown(id);
                string status = cd > 0 ? $"{cd/1000:0.0} 秒" : t.Mp < skill.mp ? "蓝量不足" : $"{skill.mp:0} 蓝";
                Panel(22+i*412,592,410,36);
                Label(44+i*412,593,374,Key(Campaign.Slots[i])+"    "+skill.name+"    "+status,small,34);
            }''', '''            SoloTrialBar(191);
            if (t.Caster != null) { TrialSummonBar(t.Caster); return; }''')
    for name, anchor, label in [
        ('Adventure/CampaignHud', '                    var slot = Campaign.Slots[i];\n                    var id = game.P.skillLoadout.Resolve(slot,game.Battle.Build);',
         '                    if (game.Echo != null) { Label(46+i*396,635,390,EchoSlot(i),small,34); continue; }'),
        ('Adventure/SummonBar','                var id = game.Battle.SummonSlot(i);',
         '                if (game.Echo != null) { Label(42+i*398,654,394,EchoSlot(i),small,28); continue; }')]:
        change(name, anchor, label+'\n'+anchor)

    for source in sorted((HERE/'Runtime').glob('*.cs*')):
        target = base/'Adventure'/source.name
        require(target.resolve() == target and not target.exists() and not target.is_symlink(), target)
        pending[target] = source.read_bytes()
    for file, content in before.items():
        require(file.read_bytes() == content and file.stat().st_nlink == 1, 'source changed: '+str(file))
    for file, content in pending.items():
        with file.open('wb' if file in before else 'xb') as out:
            out.write(content)
    return list(pending)


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('project', type=Path)
    print('P82 changes:', len(apply(args.parse_args().project)))
