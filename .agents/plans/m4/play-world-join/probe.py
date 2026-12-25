"""Extract the installed menu branches for tests only, outside the Unity project."""
from pathlib import Path
import sys
from run import M4, HERE, WORK, PROJECT, checked, write


def read(path):
    return path.read_text(encoding='utf-8')


def between(text, start, end):
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(start + ' ... ' + end)
    return text[text.index(start):text.index(end)]


def replace(text, anchor, value):
    if text.count(anchor) != 1:
        raise ValueError('Review probe adapter: ' + anchor)
    return text.replace(anchor, value)


suite, name = sys.argv[1:]
folder = checked(Path(name))
if folder.parent != WORK or not folder.name.startswith('probe-' + suite + '-'):
    raise ValueError(name)
runtime = PROJECT / 'Assets/Scripts/Adventure'
hud = read(runtime / 'CampaignHud.cs')
main = read(runtime / 'M4Game.cs')
prefix = hud.split('using UnityEngine;')[0]
workshop = between(hud, '        void Workshop()', '        void PauseMenu()')
parts = [read(M4 / ('play-' + group) / file) for group, file in
         [('journal','JournalHud.cs.inc'), ('gear','GearOverview.part'), ('craft','CraftGuide.part')]]
tail = '\n'.join(parts)
if not hud.endswith(tail):
    raise ValueError('Review installed HUD partials')
if suite == 'gear':
    code = prefix + 'namespace DnfPixel.Adventure { public sealed partial class M4Game {\n' + workshop + '} }\n' + parts[1]
elif suite == 'craft':
    code = prefix + parts[2]
elif suite in ('journal', 'tabs'):
    code = read(M4 / 'play-journal/Headless.cs.in')
    code = replace(code, 'using System;', 'using System.Linq;\nusing DnfPixel.Progression;\nusing System;')
    code = replace(code, '        void Skills() => throw new Exception("Skills");', '        readonly CombatConfig config;')
    code = replace(code, '        void Workshop() => throw new Exception("Workshop");', '')
    code = replace(code, 'InputRouter router)', 'InputRouter router, CombatConfig table = null)')
    code = replace(code, 'game = session;', 'config = table; game = session;')
    code = replace(code, '        void DrawStage() {}', '''        bool focused = true;
        internal WorldDriver world;
        void DrawStage() { world.Sync(); }
        void ChangeOutfit() => throw new Exception();
        void StreetMap() => throw new Exception();''')
    resource=(PROJECT/'Assets/Resources/TownV02').as_posix()
    code = replace(code, 'controls.ToggleSound = () => {};', f'''controls.ToggleSound = () => {{}};
            world=controls.OpenWorld(System.IO.File.ReadAllBytes("{resource}/broken.bytes"), System.IO.File.ReadAllBytes("{resource}/repaired.bytes"));''')
    code = replace(code, '// UPDATE', between(main, '        void Update()', '        void DrawStage()'))
    code = replace(code, '// TOWN', between(hud, '        static readonly (string id,string name', '        void PauseMenu()')) + '\n' + tail
    if suite == 'journal':
        probe = read(M4 / 'play-journal/JournalProbe.cs')
        probe = replace(probe, '        int index = game.Options.FindIndex', '''        if (game.Walking) ui.Press(ui.keys.Profile.GetKey(InputActionId.Interact));
        Check(game.SiteRoutes,"Expected south gate or repair review");
        int index = game.Options.FindIndex''')
        write(folder / 'Journal.cs',probe.encode())
    if suite == 'tabs':
        probe = read(M4 / 'play-rescue/RescueProbe.cs')
        probe = replace(probe, '    void Late()', read(HERE / 'Tabs.part') + '\n    void Late()')
        probe = replace(probe, '                Choose("舟册练习");', '                InspectTabs(true);\n                Choose("舟册练习");')
        probe = replace(probe, '        g.TurnTownPage(1);', '        InspectTabs(true);\n        g.TurnTownPage(1);')
        probe = replace(probe, '        Revisit();', '        Revisit();\n        InspectTabs(false);')
        begin = between(probe, '        foreach (var way in new[]', '        new RescueProbe(config, folder, "bridge", "late", operations).Late();')
        write(folder / 'Tabs.cs', replace(probe, begin, '').encode())
else:
    raise ValueError(suite)
write(folder / 'Hud.cs', code.encode())
