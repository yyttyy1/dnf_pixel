"""Install the optional chorus page on an unfrozen P40 + P95 + P99 campaign copy."""
from pathlib import Path
from hashlib import sha256
import argparse

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')


def apply(project):
    project = Path(project).absolute()
    root = project / RT
    if (root.resolve(strict=True) != root or not project.is_relative_to(TMP) or project == TMP or
            not project.relative_to(TMP).parts[0].startswith('p4-prep-') or
            any((path/'candidate.sha256').exists() for path in (project, *project.parents) if path.is_relative_to(TMP))):
        raise ValueError('P98 needs an isolated unfrozen work copy under .agents/tmp/p4-prep-*/')
    changes = {}

    def edit(file, before, after):
        f = root / (file + '.cs')
        if f.resolve() != f or f.stat().st_nlink != 1:
            raise ValueError('Unexpected link: ' + file)
        text = changes[f].decode() if f in changes else f.read_text('utf8')
        if text.count(before) != 1:
            raise ValueError(f'P98 anchor mismatch: {file} : {before[:64]}')
        changes[f] = text.replace(before, after).encode()

    def append(file, before, line):
        edit(file, before, before + '\n' + line)

    source = '\n'.join(f.read_text('utf8') for f in (root/'Combat').rglob('*.cs'))
    for name in ('EnablePetVariants(', 'EnableTidehart(', 'PressTidehart(', 'class PetVariantBook'):
        if name not in source:
            raise ValueError('P98 needs P95 and P99 first: ' + name)
    actions = 'Input/InputActionCatalog'
    edit(actions, 'Updraft = 15, Traverse = 16,', 'Updraft = 15, Traverse = 16, Tidehart = 17,')
    edit(actions, '            new InputActionDefinition(InputActionId.QuickSlot1,',
         '''            new InputActionDefinition(InputActionId.Tidehart, "summoner_tidehart", "引潮鹿 · 合奏", InputKey.None, true, "战斗"),
            new InputActionDefinition(InputActionId.QuickSlot1,''')

    # Old versions reject unknown rows but tolerate extension fields on the root object.
    # Keep exactly the original row set and reject forged dual representations.
    codec = 'Input/InputSettingsCodec'
    edit(codec, '                rows.Add(', '''                if (definition.Id == InputActionId.Tidehart) continue;
                rows.Add(''')
    edit(codec, r'+ ",\"bindings\":["',r'''+ ",\"summoner_tidehart\":" + Json.Quote(profile.GetKey(InputActionId.Tidehart).ToString())
                + ",\"bindings\":["''')
    edit(codec,'            if (values.Count != InputActionCatalog.All.Count())', '''            InputKey hart = InputKey.None;
            if (root.ContainsKey("summoner_tidehart"))
            {
                string name = RequiredString(root, "summoner_tidehart");
                if (name != InputKey.None.ToString() && !InputKeyCatalog.TryParse(name, out hart))
                    throw new ArgumentException("Unknown chorus key");
            }
            values.Add(InputActionId.Tidehart, hart);
            if (values.Count != InputActionCatalog.All.Count())''')
    overlay = 'Input/KeyBindingOverlay'
    edit(overlay, '        public void CloseSettings()', '''        internal void BindTidehart()
        {
            if (IsOpen || Router == null) return;
            OpenSettings();
            selection = Array.FindIndex(rows, action => action.Id == InputActionId.Tidehart);
            BeginCapture(InputActionId.Tidehart);
        }

        public void CloseSettings()''')
    edit(overlay, ' / Esc 默认键位', ' / Esc 默认键位，引潮鹿未绑定')
    edit(overlay, 'Mark(rows.Length+1,"返回设置")', 'Mark(rows.Length+1,"返回")')
    append('Adventure/M4Game', 'bindings.Initialize(keys);', '''                game.Chorus.Bind = () => { bindings.BindTidehart(); openKeys = true; Fence(); };''')
    append('Adventure/CampaignSignals', 'stepSounds.Clear(); nextPulse=0; won=false;',
           '            if (Summoner) Chorus.Begin();')
    append('Adventure/CampaignControls','var first = game.Command(x, y, keys.IsPressed, keys.IsHeld, rang, traverseX, traverseY);',
           '''                if (!rang && keys.IsPressed(InputActionId.Tidehart) && game.Chorus.Chapter)
                    game.Battle.PressTidehart();''')
    edit('Adventure/Campaign','            if (expected!=next) Sound("Loadout");',
         '''            if (expected!=next && Summoner && expected!=null) Chorus.Unequipped(expected);
            if (expected!=next) Sound("Loadout");''')
    edit('Adventure/SkillBook', 'Cancel(); Slot = Cursor = 0;', 'game.Chorus.Close(); Cancel(); Slot = Cursor = 0;')
    edit('Adventure/SkillBook', '        internal void Turn(int delta)', '''        internal void Locate(string id)
        {
            var choices = game.SkillChoices;
            for (int i = 0; i < choices.Length; ++i)
                if (choices[i].skill.id == id) { Cursor = i; return; }
        }

        internal void Turn(int delta)''')
    edit('Adventure/SkillBook', '            if (pressed(Pause))', '''            if (game.Summoner && game.Chorus.Handle(pressed)) return false;
            if (pressed(Pause))''')
    book = 'Adventure/SkillBookHud'
    append(book,'Panel(48,120,1180,480);','            if (game.Chorus.Open) { ChorusBook(); return; }')
    edit(book, 'Label(532,135,668,$"{(game.Summoner ? "召唤师" : "剑士")} Lv.{game.P.level}    到级自动学会，六选三。装配后在地面按槽键施放。",small,46);',
         '''if (game.Summoner)
            {
                Label(532,135,404,game.P.level >= DnfPixel.Combat.Tidehart.Level ?
                    $"引潮鹿  /  {HartStatus}" : $"Lv.{game.P.level}    到级自动学会 · 六选三",small,46);
                if (Button(946,133,254,Key(BasicAttack)+"   契灵合奏")) { game.Chorus.Show(); return; }
            }
            else Label(532,135,668,$"剑士 Lv.{game.P.level}    到级自动学会，六选三。装配后在地面按槽键施放。",small,46);''')
    edit(book, 'Label(90,y+32,871,SkillNote(skill.id),small,31);',
         'Label(90,y+32,871,ChapterNote(skill.id),small,31);')
    bar = 'Adventure/SummonBar'
    if (root/'Adventure/CampaignRange.cs').exists():
        edit('Adventure/CampaignSignals', 'if (Summoner) Chorus.Begin();', 'if (Summoner && Range == null) Chorus.Begin();')
    edit(bar,'Panel(22,624,1236,89);','''Panel(22,595,1236,118);
            ChorusBar(s);''')
    edit(bar,'text = SummonPact.ChoiceName(k) + "  " + (prompt ?? (cd > 0 ?',
         'text = VariantLabel(id,SummonPact.ChoiceName(k),prompt ?? (cd > 0 ?')

    for src in sorted((HERE/'Runtime').glob('*.cs')):
        dest = root / 'Adventure' / src.name
        meta = dest.with_suffix('.cs.meta')
        if any(f.exists() or f.resolve() != f for f in (dest,meta)):
            raise ValueError('P98 path collision: ' + str(dest))
        changes[dest] = src.read_bytes()
        guid = sha256(('P98/'+src.name).encode()).hexdigest()[:32]
        changes[meta] = f'fileFormatVersion: 2\nguid: {guid}\n'.encode()
    for f,data in changes.items():
        f.write_bytes(data)
    return list(changes)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    print('P98 changed',len(apply(cli.parse_args().project)))
