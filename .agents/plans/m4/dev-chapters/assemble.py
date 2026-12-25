"""Install after journey.assemble(tree). Only ever target disposable M4/<package>/run-* mirrors."""
import csv
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
PANEL = M4 / 'dev-panel'
SOURCE = Path('Assets/Scripts')
DEV = '#if DEVELOPMENT_BUILD && !UNITY_EDITOR\n'


def ledger(tree):
    lines = [DEV, 'using M4.ClaimPrototype;\nusing DnfPixel.World;\n',
             'namespace DnfPixel.Progression { internal static class DevLedger {\n']
    for field, filename, cls, columns in [
        ('All', 'ExperienceLedger', 'RewardRow', 'RewardId Trigger Kind XP Required RepeatPolicy'),
        ('C1', 'RouteC1', 'RouteRow', 'Route WorldRouteId Step Trigger RewardId GrantMode'),
        ('Regions', 'Region', 'RegionLink', 'Chapter AreaId EntryId EntryLevel ExitLevel'),
        ('Nodes', 'Node', 'NodeLink', 'NodeId AreaId EncounterKind Next Side RewardIds Name VisibleReturn RequiredLevel')
    ]:
        lines.append(f'internal static readonly {cls}[] {field} = {{\n')
        with (tree / 'Planning' / (filename + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
            for row in csv.DictReader(stream):
                def value(k):
                    if k in ('XP', 'Required', 'Step', 'EntryLevel', 'ExitLevel', 'RequiredLevel'):
                        return str(int(row[k]))
                    return json.dumps(row[k], ensure_ascii=False)
                parts = [k + '=' + value(k) for k in columns.split()]
                lines.append(f'new {cls} {{ ' + ', '.join(parts) + ' },\n')
        lines.append('};\n')
    return ''.join(lines) + '} }\n#endif\n'


def install(tree):
    join = runpy.run_path(str(M4 / 'profile-join/assemble.py'))
    tree = join['private'](tree)
    read, sub = join['read'], join['replace']
    src = tree / SOURCE
    for p in [src, *src.rglob('*')]:
        if p.resolve() != p or (p.is_file() and p.stat().st_nlink != 1):
            raise ValueError('Only unlinked private files: ' + str(p))
    if not (src / 'World/ChapterBattle.cs').is_file():
        raise ValueError('Assemble journey first')
    join['apply'](tree, 'dev-panel/integration.patch', include='Assets/Scripts/Adventure/**')
    prog, adv = src / 'Progression', src / 'Adventure'

    def save(file, text):
        file.write_text(text, encoding='utf-8', newline='\n')

    # No legacy layer bypass or floor simulation in the new panel.
    service = prog / 'ProgressionService.cs'
    save(service, sub(read(service), 'sealed class ProgressionService', 'sealed partial class ProgressionService'))
    sandbox = read(PANEL / 'DevSandbox.cs')
    sandbox = sub(sandbox, '        private int? devJumpLayer;\n', '')
    sandbox = sub(sandbox, 'sealed class DevSandbox', 'sealed partial class DevSandbox')
    sandbox = sub(sandbox, 'MaxSamples = 1000;', 'MaxSamples = 100;')
    sandbox = sandbox[:sandbox.index('            private bool ValidLayer')] + sandbox[sandbox.index('            private string Edit'):]
    sandbox = sandbox[:sandbox.index('            internal string Preview(')] + '        }\n    }\n}\n#endif\n'
    sandbox = sub(sandbox, 'InventoryCapacity - p.inventory.Count', 'p.inventoryCapacity - p.inventory.Count')
    sandbox = sub(sandbox, 'new[] { "weapon", "top", "boots", "accessory" }', 'EquipmentPreset.Slots')
    begin = sandbox.index('if (item != null && (Service.Catalog.Item(')
    sandbox = sandbox[:begin] + '''if (item != null && Service.Catalog.CheckEquipment(p, Service.Catalog.Item(item.itemId),
                                slot, out _) != ProgressionCode.Ok)
                                preset.Set(slot, null);
                        }
                    if (target < Service.Profile.level) p.skillLoadout = SkillLoadout.Empty;
                    ''' + sandbox[sandbox.index('return null;', begin):]
    sandbox = sub(sandbox, '超出等级的装备已卸下', '降级清空技能栏，超等级装备已卸下')
    save(prog / 'DevSandbox.cs', sandbox)
    save(prog / 'DevLedger.cs', ledger(tree))
    for name in ('ChapterPreview.cs', 'ChapterPractice.cs'):
        save(prog / name, read(HERE / name))

    # Stop practice before either chapter or legacy settlement, and release on normal exit.
    session = prog / 'AdventureSession.cs'
    text = read(session)
    for anchor, code in [
        ('            if (chapter != null) { TickChapter(command); return; }',
         '            if (DevPracticing) { TickDevPractice(command); return; }'),
        ('            Active = false;', '            DevPracticing = false;'),
        ('            LastMessage = $"只重练第 {Battle.Room + 1} 层；没有删除或改写角色进度";',
         '            if (DevPracticing) { LastMessage = "重练 " + Battle.EncounterId; return true; }')]:
        text = sub(text, anchor, DEV + code + '\n#endif\n' + anchor)
    save(session, text)
    game = adv / 'M3TownGame.cs'
    text = sub(read(game), 'JumpDevLayer(int layer,', 'JumpDevChapter(string id, string fork,')
    text = sub(text, 'Sandbox.Jump(layer,', 'Sandbox.JumpChapter(id, fork,')
    save(game, sub(text, 'ShowDungeon("");', 'ShowDungeon(session.WorldAreaId);'))
    hud = adv / 'M3TownHud.cs'
    anchor = '            Label(new Rect(414, 230, 452, 40), titleText, title);'
    save(hud, sub(read(hud), anchor, DEV + '''            if (Game.Session.DevPracticing && Game.Session.GateReached)
            {
                titleText = "节点练习完成";
                detail = Game.Session.LastMessage;
            }
#endif
''' + anchor))
    panel = read(PANEL / 'M3DevPanel.cs')
    panel = sub(panel, 'private bool repeat;', 'private bool repeat, routeB;')
    panel = sub(panel, 'ProgressionService.InventoryCapacity', 'Game.Service.Profile.inventoryCapacity')
    panel = panel[:panel.index('            var rooms = sandbox.Config.dungeons;')] + '''            var rooms = sandbox.Config.chapterRooms;
            if (rooms == null || rooms.Length == 0) { Label(new Rect(174, 174, 580, 38), "缺少章节房间配置", body); return true; }
            Choose(174, "节点", ref devRoom, rooms.Length);
            var room = rooms[devRoom];
            string id = room.nodeId;
            string fork = "";
            Label(new Rect(358, 180, 310, 35), id + " · " + room.name, body);
            if (ProgressionService.DevSandbox.ForkRequired(id))
            {
                if (GUI.Button(new Rect(704, 174, 188, 38), routeB ? "分支 B" : "分支 A", button)) routeB = !routeB;
                fork = id.Substring(0, 2) + (routeB ? "-B" : "-A");
            }
            if (GUI.Button(new Rect(920, 174, 186, 38), "练习 · 不结算", button) && Game.JumpDevChapter(id, fork, out feedback))
            { CloseDevPanel(); return true; }
''' + panel[panel.index('            Label(new Rect(174, 242,'):]
    panel = sub(panel, '每次从新角色开始，种子逐次加一', '独立模拟前置进度 · 种子逐次加一 · 最多 100 次')
    panel = sub(panel, '模拟第 {layer} 层', '模拟 {id}')
    panel = sub(panel, 'sandbox.Preview(layer,', 'sandbox.PreviewChapter(id, fork,')
    save(adv / 'M3DevPanel.cs', panel)
    return tree
