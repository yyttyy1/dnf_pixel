"""Exact insertion points for a disposable integration build. Reject changed or repeated anchors."""
from pathlib import Path


def wire(case):
    runtime = case / 'Assets/Campaign/Runtime'
    files = {}

    def patch(name, *pairs):
        file = runtime / (name+'.cs')
        source = file.read_text(encoding='utf-8')
        for old, new in pairs:
            if source.count(old) != 1:
                raise ValueError(f'{name}: verify changed anchor {old!r}')
            source = source.replace(old, new)
        files[file] = source.encode()

    patch('Features/j09/TownRumors',
          ('"cracked_wall", "东街尽头', '"cracked_wall", lamp ? "东街尽头 · 回访点灯人旧址" : "东街尽头'),
          ('!(chapter > 1 && rumor.Done)', '!rumor.Done'),
          ('return chapter == 1 ? !rumor.Done : rumor.Known;', 'return chapter == 1 || rumor.Known;'),
          ('"回看 · " + item.Name', '"回访与挑战 · " + item.Name'),
          ('2 => "七面铜牌', '1 => "裂墙旁亮着一盏新灯。点灯人回来后，每晚都来这里换灯芯。",\n                    2 => "七面铜牌'),
          ('2 => "引锤砸断', '1 => "点灯人已平安回来，东街的灯一直亮着。",\n                    2 => "引锤砸断'),
          ('dialog.Add(("返回街上", lesson, -1, 0));', 'dialog.Add(("返回街上", lesson, -1, 0));\n                OfferHunt(chapter);'))
    patch('Features/j09/LandmarkHud',
          ('(!rumor.Done || chapter == 1)', '!rumor.Done'),
          ('(chapter == 3 ? "灯下重看两岸"', '(chapter == 1 ? "带路 · 回访点灯人旧址" : chapter == 3 ? "灯下重看两岸"'))
    patch('Adventure/CampaignTown',
          ('ActiveSite = null;', 'HuntOffer = null;\n            ActiveSite = null;'),
          ('if (chapter > 1)', 'if (chapter > 1 || chapter == 1 && Rumors.Chapter(1).Done)'),
          ('if (RumorPanel > 1)', 'if (index == 1 && HuntOffer != null) { EnterHunt(); return; }\n            if (RumorPanel > 1)'))
    # J43 routes ordinary exits through AfterRoom (including the quay's five doors).
    # Look at the previous frame before replacing huntReturn: LeaveHunt already cleared Hunt.
    exit_action = 'AfterRoom();' if (runtime/'Adventure/QuayTravel.cs').is_file() else 'Nav.Reset();'
    patch('Adventure/WorldDriver',
          ('Nav.Nearby(Visual.ClueHidden)', 'Nav.Nearby(Visual.ClueHidden && !game.Rumors.Chapter(1).Done)'),
          ('bool room;', 'bool room, huntReturn;'),
          (f'if (room && !away) {exit_action}',
           f'if (room && !away && !huntReturn) {exit_action}\n            huntReturn = game.Hunt != null;'))
    patch('Adventure/Campaign',
          ('bool Pending => EndingRetry', 'bool Pending => HuntPending || EndingRetry'),
          ('bool Cleared => Echo != null', 'bool Cleared => Hunt != null ? Hunt.State == SideHunts.HuntState.Won && !HuntPending :\n            Echo != null'),
          ('internal void Confirm()\n        {', 'internal void Confirm()\n        {\n            if (Hunt != null) { if (HuntPending) RecordSeal(); else if (!Running) LeaveHunt(); return; }'),
          ('internal void Leave()\n        {', 'internal void Leave()\n        {\n            if (Hunt != null) { if (!HuntPending) LeaveHunt(); return; }'),
          ('internal void Retry()\n        {', 'internal void Retry()\n        {\n            if (Hunt != null) { RetryHunt(); return; }'),
          ('if (Echo != null) { TickEcho(command); return; }', 'if (Hunt != null) { TickHunt(command); return; }\n            if (Echo != null) { TickEcho(command); return; }'))
    patch('Adventure/CombatSliceView',
          ('sealed class CombatSliceView', 'sealed partial class CombatSliceView'),
          ('string path = BattleScenery.PathFor(campaign.Battle.EncounterId,', 'hunt = campaign.Hunt;\n            string path = BattleScenery.PathFor(hunt == null ? campaign.Battle.EncounterId : "C" + hunt.Elite.Chapter + "-01",'),
          ('view.Warning.enabled = alive && enemy.IsWarning', 'view.Warning.enabled = hunt == null && alive && enemy.IsWarning'),
          ('view.Pose.Read(enemy, elapsedMs);\n            var sprite = monsters.Frame(view.Pose);',
           'if (hunt == null) view.Pose.Read(enemy, elapsedMs);\n            var sprite = hunt == null ? monsters.Frame(view.Pose) : HuntPose();'),
          ('mine.Dispose();', 'ReleaseHuntArt();\n            mine.Dispose();'))
    patch('Adventure/CampaignHud',
          ('if (game.RumorPanel > 1) DrawRumorPanel();',
           'if (game.HuntOffer != null && (game.SiteIndex == 1 || game.RumorPanel == 1)) DrawHuntGuide();\n                else if (game.RumorPanel > 1) DrawRumorPanel();'),
          ('void ResultMenu()\n        {', 'void ResultMenu()\n        {\n            if (game.Hunt != null) { HuntResult(); return; }'),
          ('Panel(22,18,1236,124);', 'if (game.Hunt != null) HuntHud();\n            else\n            {\n            Panel(22,18,1236,124);'),
          ('DrawReport();\n            if (game.Battle.Summon', 'DrawReport();\n            }\n            if (game.Battle.Summon'))

    for path, data in files.items():
        path.write_bytes(data)
    return list(files)
