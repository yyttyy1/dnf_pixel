"""Apply the approved three looks to both EchoJoin entries. All business logic stays in its own entry."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(P4/'solo/Win15Ready'))
from ready import need, manifest, read, sha, once

TOWN = P4/'solo/TownJoin'
BASE = manifest(TOWN/'base.sha256','adf9383d5b8bf19abfad87efe508c37a637672a47a07a8c5512ec7a7b02b3228')
ART = {k.removeprefix('overlay/'):v for k,v in manifest(TOWN/'SHA256SUMS',
       '795a805ccebb4fd02402fce50e4b30187adea2e5ff831142d6186ad46b0c6b73').items()}
PINS = {'Walk':'d0f3c5619f6aa0e39d10aa84796bf20956319de7adc4d67c8d5f3041d95dd501',
        'Solo':'986ced499d90ae36a9f04369e3b904988d4051d0c9f243b342fc519e554cdbc4'}


def part(s, start, end):
    i = s.index(start)
    return s[i:s.index(end,i)]


def migrate(name, fname, src, hud):
    # Only these explicit spans may cross from the sword HUD into a diverged file.
    def graft(start, end):
        nonlocal src
        src = once(src,part(src,start,end),part(hud,start,end))

    if fname == 'CampaignHud.cs':
        graft('        GUIStyle Style(', '        void Label(')
        src = once(src, '        bool TownMenuSkin', '        const string TownStyleCaption = "城镇风格";\n        bool TownMenuSkin')
        src = once(src, '!world.AtQuay && world.Party == null && game.Practice == null;',
                   '!world.AtQuay && !world.FerryAway && !world.FerryMenu && world.Party == null &&\n            game.Practice == null && game.Range == null;')
        # Keep OpenTownMods and the pause control in their original hitboxes.
        graft('        void StreetMap()', '            if (Button(928,25,181,')
        graft('            canvas.Overview(world);','        static readonly (string id,string name,int x,int y)[] mapSites')
        src = once(src,'164,26,347,"map"','164,26,275,"map"')
        src = once(src, '517,29,390,42),"青点是你  ·  金线指向目标",font,20',
                   '453,29,252,42),"青点是你 · 金线指向目标",font,19')
        src = once(src,part(src,'                string near = world.Near;','            if (game.ActiveSite == "notice_board"'),
                   part(hud, '                switch (TownLook.Index)', '            if (tab == 5)'))
        graft('            if (tab == 5)', '            if (tab == 1 && Button(900,41,168,')
        if name == 'Walk': src = once(src, '暮铃镇  /  冒险手记', '暮铃镇  /  远征手记')
        src = once(src, 'Button(1080,41,145,', 'Button(1080,41,124,')
        src = once(src, 'Panel(841,126,386,474);', 'Panel(811,126,417,474);')
        graft('if (game.RumorPanel > 1) DrawRumorPanel();','            else\n            {\n                if (tab == 4) ShowJournal();')
        src = once(src, '技能  ·  装配', '技能学习与装配')
        graft('            if (tab == 1 && page == 0 && gearSlot == "weapon") return;', '        }\n')
    elif fname == 'M4Game.cs':
        src = once(src,'            world?.Ferries.Close();',
                   part(hud,'            TownFrames.Dispose();','            StopExpedition();')+'            world?.Ferries.Close();')
    elif fname == 'SettingsHud.cs':
        graft('        void PauseHud()', '        bool PreferencesFrame()')
    elif fname == 'TownAtlas.cs':
        src = once(src, '            Label(80,69,294,"暮铃镇   /   冒险册",title);\n',
                   part(hud, '            TownFrames.Plate(new Rect(62,64,1156,60)', '            if (atlas==AtlasPage.Lobby)'))
        if name == 'Walk':
            src = once(src,'Label(390,70,406,$"{RosterName}    Lv.{game.P.level}",small);',
                       'TownFrames.Text(new Rect(390,70,406,48),$"{RosterName}    Lv.{game.P.level}",font,21,Ivory);')
        src = once(src,'Label(390,70,590,$"{RosterName}    Lv.{game.P.level}    {BountyTitle}",small);',
                   'TownFrames.Text(new Rect(390,70,610,48),$"{RosterName}    Lv.{game.P.level}    {BountyTitle}",font,21,Ivory);')
        src = once(src,'Button(1022,66,178,','Button(1022,69,178,')
        src = once(once(src,'Label(318,595,892,','Label(330,590,870,'),'StoryLine,small,54);','StoryLine,small,60);')
    elif fname == 'GuideHud.cs':
        graft('        Texture2D guideMap;', '        void GuideRoutes()')
    elif fname == 'JournalBoard.cs':
        src = once(src,'journalGroups[g] + " " + n','journalGroups[g] + " · " + n')
        src = once(src,part(src,'                string label = (selected ?', '                if (Button(63,228+'),
            '''                string label = item != null ? marker + item.Title :
                    "一二三四"[entry.Chapter-1] + "章  ·  " + marker + "    " + entry.Title;
''')
        src = once(src,'550,220,650,journal.Chapters[row.Chapter-1].Summary,small,35',
                   '550,224,650,journal.Chapters[row.Chapter-1].Summary,small,32')
    elif fname == 'M4Game.Trade.cs':
        graft('        bool TradeButton(', '        void DrawTrade(')
    elif fname == 'TownHub.cs':
        # The two 116px footer cells must both remain usable: journal J and skills K.
        src = once(src,'        GUIStyle hubButton;\n','')
        src = once(src,'            hubButton ??= new GUIStyle(button) { fontSize = 19 };\n','')
        src = once(src,part(src,'                var previous = GUI.backgroundColor;', '                if (pressed && !active)'),
                   '                bool pressed = TownFrames.Button(new Rect(x,y,116,42),text,font,active,null,18);\n')
        src = once(src,'                if (active) TrialLine(x+4,y+7,4,28,Gold);\n','')
    elif fname == 'RosterHud.cs':
        src = once(src,'GUIStyle rosterAction, rosterText,','GUIStyle rosterText,')
        graft('        bool RosterButton(', '            RosterNavigate();')
    else:
        raise ValueError(fname)
    return src


def overlay(project, parent, name):
    need(len(ART)==29 and len(BASE)==17 and ART.keys() & parent.keys()==BASE.keys(),'scope')
    delta = {}
    merged = []
    for k, digest in ART.items():
        raw = read(TOWN/'overlay'/k,digest)
        if k in BASE and parent[k] != BASE[k]:
            src = read(project/k,parent[k]).decode()
            raw = migrate(name,Path(k).name,src,raw.decode()).encode()
            merged.append(k)
        elif k.endswith('TownStyleHud.cs'):
            raw = once(raw.decode(),'"城镇风格"','TownStyleCaption').encode()
        elif k.endswith('TownCrestHud.cs'):
            raw = once(raw.decode(), '"城镇风格  ·  更换街景和界面"','TownStyleCaption + "  ·  更换街景和界面"').encode()
        elif k.endswith('TownPaperHud.cs'):
            raw = once(raw.decode(),'"切换城镇风格"','"切换" + TownStyleCaption').encode()
        need(sha(raw)!=parent.get(k), k)
        delta[k] = raw
    need(len(merged)==9, merged)
    return delta
