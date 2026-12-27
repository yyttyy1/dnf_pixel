"""Install G08 into the isolated integration copy after G50, J20 and J21."""
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3] / 'tmp'
RUNTIME = Path('Assets/Campaign/Runtime')


def apply(project):
    project = project.resolve(strict=True)
    if not any(project.is_relative_to(TEMP / owner) for owner in ('p4-g08', 'p4-j23')):
        raise ValueError('G08 requires a G08/J23 staging copy')
    changes = {}

    def edit(rel, *pairs):
        path = project / RUNTIME / rel
        raw = path.read_bytes()
        text = raw.decode('utf8').replace('\r\n', '\n')
        for old, new in pairs:
            if text.count(old) != 1:
                raise ValueError(f'expected a unique {old!r} anchor in {path}')
            text = text.replace(old, new)
        changes[path] = (text.replace('\n', '\r\n') if b'\r\n' in raw else text).encode('utf8')

    for rel in ['Progression/CharacterClassCatalog.cs', 'Combat/SummonBattle.cs', 'Combat/SummonPact.cs']:
        if not (project / RUNTIME / rel).is_file():
            raise ValueError('missing dependency ' + rel)
    if 'SummonGrowth.Project(' not in (project / RUNTIME / 'Progression/ProgressionService.cs').read_text('utf8'):
        raise ValueError('J20 must project the config before creating the progression catalog')
    for src in (HERE / RUNTIME / 'Progression').glob('Summon*.cs*'):
        dst = project / src.relative_to(HERE)
        if dst.exists() and dst.read_bytes() != src.read_bytes():
            raise ValueError('conflicting ' + str(dst))
        changes[dst] = src.read_bytes()

    edit('Progression/FixedOutfits.cs',
         ('if (p.classId != "swordsman" || target == null)',
          'if ((p.classId != "swordsman" && p.classId != "summoner") || target == null)'),
         ('当前角色没有这份剑士预设', '当前角色没有这份预设'),
         ('foreach (string id in items)\n            {',
          'foreach (string source in items)\n            {\n                string id = CharacterClassCatalog.ForClass(p.classId, source);'))
    edit('Adventure/OutfitBook.cs',
         ('"搭配册  /  剑士"', '"搭配册  /  " + CharacterClassCatalog.Name(game.P.classId)'),
         ('plan.Tip,small', 'SummonGrowth.Caption(game.P,plan.Tip),small'),
         ('255,stats[i],body', '255,SummonGrowth.Caption(game.P,stats[i]),body'),
         ('"溢出：" + excess', '"溢出：" + SummonGrowth.Caption(game.P,excess)'),
         ('633,"上限：冷却', '633,SummonGrowth.Caption(game.P,"上限：冷却'),
         ('时再加至多 12。",small', '时再加至多 12。"),small'))
    edit('Features/forge/ForgeBook.cs',
         ('name + delta.ToString', 'SummonGrowth.Caption(Profile,name) + delta.ToString'),
         ('if (id == "worn_sword") lines.Add("剑士启程时获得");',
          'if (id == CharacterClassCatalog.WeaponItemId(Profile.classId)) lines.Add(CharacterClassCatalog.Name(Profile.classId) + "启程时获得");'))
    edit('Features/forge/ForgeTrailHud.cs',
         ('trailSource == "worn_sword"', '(trailSource == "worn_sword" || trailSource == "worn_staff")'))
    edit('Features/codex/CodexPage.cs', ('CodexBook codexBook;', 'CodexBook codexBook;\n        string codexClass;'),
         ('if (codexBook == null)', 'if (codexBook == null || codexClass != game.P.classId)'),
         ('codexBook = new CodexBook(config);',
          'codexClass = game.P.classId;\n                codexBook = new CodexBook(game.Service.Catalog.Config);'))
    edit('Adventure/CampaignHud.cs',
         ('var recipe = ascent ? null : config.recipes[i];', 'var recipe = ascent ? null : service.Catalog.Config.recipes[i];'),
         ('var recipe = index < config.recipes.Length ? config.recipes[index] : null;',
          'var recipe = index < config.recipes.Length ? catalog.Config.recipes[index] : null;'),
         ('var r = config.recipes[i];', 'var r = game.Service.Catalog.Config.recipes[i];'),
         ('static string GearEffect(ModifierDefinition m)',
          'string GearEffect(ModifierDefinition m) => SummonGrowth.Caption(game.P,GearLabel(m));\n\n        static string GearLabel(ModifierDefinition m)'),
         ('line.Add(label + " " + GearSigned(delta)', 'line.Add(SummonGrowth.Caption(p,label) + " " + GearSigned(delta)'),
         ('"\\n溢出：" + report.Overflow;', '"\\n溢出：" + SummonGrowth.Caption(p,report.Overflow);'))

    for path, data in changes.items():
        if path.resolve() != path or not path.is_relative_to(project):
            raise ValueError('redirected target: ' + str(path))
    for path, data in changes.items():
        path.write_bytes(data)
    print('G08 assembled', len(changes), 'files in', project)
    return changes


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    apply(parser.parse_args().project)
