"""J42: apply to a disposable candidate under .agents/tmp. Fail on drift or duplicate application."""
from pathlib import Path
import hashlib
import sys

HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
TEMP = P4.parents[1]/'tmp'
RUNTIME = Path('Assets/Campaign/Runtime')
RESOURCE = Path('Assets/Resources/TownV02/Quay')


def apply(candidate, render=None):
    project = Path(candidate).resolve(strict=True)
    if not project.is_relative_to(TEMP) or project.name != 'Project' or project.relative_to(TEMP).parts[0] in ('p4-j16','p4-j07'):
        raise ValueError('Use an isolated copy named Project below .agents/tmp')
    files = {}
    def edit(name, before, after):
        rel = RUNTIME / (name if '/' in name else 'Adventure/'+name)
        path = project / rel.with_suffix('.cs')
        if path not in files: files[path] = path.read_bytes()
        src = files[path].decode('utf-8-sig').replace('\r\n','\n')
        if src.count(before) != 1:
            raise ValueError(f'Expected one anchor: {name}, {before[:82]}')
        files[path] = src.replace(before, after).encode()
    def add(rel, raw):
        path = project/rel
        if path.exists(): raise FileExistsError(path)
        files[path] = raw
    def new(rel, raw, folder=False):
        guid = hashlib.sha256(('dnf_pixel:v0.8:J42:'+rel.as_posix()).encode()).hexdigest()[:32]
        meta = f'fileFormatVersion: 2\nguid: {guid}\n'
        if folder: meta += 'folderAsset: yes\n'
        else: add(rel,raw)
        add(Path(str(rel)+'.meta'),meta.encode())
    for path in sorted((HERE/RUNTIME).rglob('*.cs')): new(path.relative_to(HERE),path.read_bytes())
    render = Path(render) if render else HERE.parent/'J41/render'
    new(RESOURCE,None,True)
    for key in ('base.png','state.png','state_b.png','foreground.png','objects.json','walkmask.bytes'):
        path = render/('bell_quay_'+key)
        new(RESOURCE/(path.stem+'.bytes'),path.read_bytes())
    for path in [P4/'prep/P01/quay.png',P4/'prep/P02/art/waymarks-24.png',P4/'prep/P02/art/waymarks-16.png']:
        if path.is_file(): new(RESOURCE/(path.stem+'.bytes'),path.read_bytes())
    edit('TownWalkV02', '        internal void Reset()', '''        internal void ValidateRing()
        {
            // Both bridge states must preserve the entire spawn -> return -> ring corridor.
            foreach (var m in new[] { broken, repaired })
            {
                for (int y=602; y<=SpawnY; ++y)
                    if (!Open(m,SpawnX,y)) throw new ArgumentException("南街通道中断");
                for (int x=SpawnX; x<=846; ++x)
                    if (!Open(m,x,602)) throw new ArgumentException("南街阵心不可达");
            }
        }
        internal void LandWest() { ValidateRing(); X = 782; Y = 602; frozen = false; }

        internal void Reset()''')
    edit('WorldDriver','internal readonly TownWalkV02 Nav;', 'internal TownWalkV02 Nav { get; private set; }')
    edit('WorldDriver','var site = Nav.Nearby', '''int gate = NearDoor();
                if (gate >= 0) return QuayMap.Ids[gate];
                if (AtQuay) return null;
                var site = Nav.Nearby''')
    edit('WorldDriver','input = new TownInput(game, controls, keys);','input = new TownInput(game, controls, keys) { Touch = Touch };')
    edit('WorldDriver','if (room && !away) { Nav.Reset(); Motion.Reset(1); }','if (room && !away) AfterRoom();')
    edit('WorldDriver','if (game.Trail.Active || Panel','if (AtQuay || TravelOpen || game.Trail.Active || Panel')
    edit('WorldDriver','=> Nav.Move(dx,dy,', '=> AtQuay ? Quay.Move(dx,dy) : Nav.Move(dx,dy,')
    edit('WorldDriver','if (game.Trail.Active) { TrailFrame', '''if (TravelFrame(ms)) return;
            if (game.Trail.Active) { TrailFrame''')
    edit('CampaignTown','        internal TownInput(Campaign','        internal Action<string> Touch;\n        internal TownInput(Campaign')
    edit('CampaignTown','game.OpenSite(nearby);','if (Touch == null) game.OpenSite(nearby); else Touch(nearby);')
    edit('Features/finale/Homecoming','if (!game.Walking || controls.Paused','if (world.AtQuay || world.TravelOpen || !game.Walking || controls.Paused')
    edit('Features/finale/Homecoming','game.Ended ? "再战抹平者" : "挑战抹平者"','game.Ended ? "标路 · 再战抹平者" : "标路 · 双钟院"')
    edit('Features/finale/Homecoming','if (!game.StartSoloTrial()) { visitNote = game.Message;', 'if (!world.MarkDoor(QuayMap.Summit)) { visitNote = game.ReadSummit().Hint;')
    edit('Features/finale/Homecoming','"再战  ·  上山准备", OpenSummit','"再战  ·  标路双钟院", StartFromSummit')
    edit('EchoHuntHud','if (game.EnterEcho(row))','if (world.MarkDoor(row))')
    edit('EchoHuntHud','"挑战",echoColumn','"标路",echoColumn')
    edit('TownAtlas','next != AtlasPage.Closed && !game.Walking','next != AtlasPage.Closed && (!game.Walking || world.AtQuay || world.TravelOpen)')
    if b'partial void BlockAtlasShortcut(ref bool blocked);' in files[project/RUNTIME/'Adventure/TownAtlas.cs']:
        edit('QuayHud','        void AttachTravel()', '''        partial void BlockAtlasShortcut(ref bool blocked) => blocked |= world.AtQuay || world.TravelOpen;
        void AttachTravel()''')
    edit('TownCanvas','var f = world.Nav.Lens;', 'if (world.AtQuay) { DrawQuay(world); return; }\n            var f = world.Nav.Lens;')
    edit('TownCanvas','ResidentStreet.Draw(world, false);','DrawSouth(world, -2*f.X, -2*f.Y, 2);\n            ResidentStreet.Draw(world, false);')
    edit('TownCanvas','foreach(var image in landmarks.Values)', 'DisposeQuay();\n            foreach(var image in landmarks.Values)')
    edit('M4Game','game.ShowHomecoming = OpenHomecoming;', 'game.ShowHomecoming = first => world.OnHomecoming(first);')
    edit('M4Game','canvas = new TownCanvas();', 'canvas = new TownCanvas();\n                AttachTravel();')
    # J20 already offers a read-only reload at startup, including non-profile failures.
    if 'if (error != null) { DrawStartupError(); return; }' not in (project/RUNTIME/'Adventure/CampaignHud.cs').read_text(encoding='utf-8-sig'):
        edit('CampaignHud','Label(230,210,840,"无法打开战役：" + error, body,240);','Label(230,210,840,"暮铃镇  /  无法打开战役：" + error, body,160); if (Button(430,414,420,"重新载入旅程")) UnityEngine.SceneManagement.SceneManager.LoadScene(gameObject.scene.name);')
    edit('CampaignHud','if (game.Trail.Active) { DrawTrailHud(); return; }','''if (world.Departing) return;
                if (world.TravelOpen) { DrawTravelPrompt(); return; }
                if (game.Trail.Active) { DrawTrailHud(); return; }''')
    edit('CampaignHud','if (!game.LandmarkVisible(site.id)) continue;', 'if (!MapSiteVisible(site.id)) continue;')
    edit('CampaignHud','Label(x-47,labelY,112,site.name,small,38);','''if (site.id == "south_ring")
                {
                    canvas.OverviewRing(x-40,labelY+19);
                    Label(x-22,labelY,80,site.name,small,38);
                }
                else Label(x-47,labelY,112,site.name,small,38);''')
    edit('CampaignHud','mapSites = TownWalkV02.Sites;', 'mapSites = TownWalkV02.Sites.Concat(new[] { ("south_ring", "南街阵", 846, 602) }).ToArray();')
    edit('CampaignHud','game.OpenSite(world.Near);','world.Touch(world.Near);')
    edit('CampaignHud','void TownHud()\n        {', 'void TownHud()\n        {\n            if (world.AtQuay) { QuayHud(); return; }')
    edit('CampaignHud','if (game.GateLead || trackingRumor) DrawGateLead();','if (game.GateLead || trackingRumor || world.Destination >= 0) DrawGateLead();')
    edit('CampaignHud','if (trackingRumor)\n                {','''if (world.Destination >= 0 && !trackingRumor)
                {
                    Label(40,y+3,497,"经南街阵 · " + QuayMap.Names[world.Destination],body,36);
                    Label(40,y+37,520,game.Message,small,44);
                    if (Button(571,y+17,148,"停止引路")) { world.UnmarkDoor(); return; }
                }
                else if (trackingRumor)
                {''')
    edit('CampaignHud','game.SitePrompt(near)', '(near == "south_ring" ? "去候钟埠" : game.SitePrompt(near))')
    edit('CampaignHud','if (game.InTrial && game.Cleared) { DrawFinaleHud();','if (world.DoorResult) { DrawDoorResult(); return; }\n            if (game.InTrial && game.Cleared) { DrawFinaleHud();')
    edit('CampaignHud','var verb = game.Pending ? "重试结算" : "回镇";', 'var verb = game.Pending ? "重试结算" : world.AtQuay ? "撤回门外" : "回镇";')
    edit('TrialCueHud','Key(Interact)+"   回镇"','Key(Interact)+(world.AtQuay ? "   撤回门外" : "   回镇")')
    edit('Features/j01/WhiteStoneHud','(game.TrackedSite ?? "gate")','(game.TrackedSite ?? (world.Destination >= 0 ? "south_ring" : "gate"))')
    edit('Features/guide/GuideHud','if (!game.LandmarkVisible(site.id)) continue;', '''if (!MapSiteVisible(site.id)) continue;
                if (site.id == "south_ring")
                {
                    if (GuideButton(493,390,161,site.name,id == site.id)) id = guideSite = site.id;
                    continue;
                }''')
    edit('Features/guide/GuideHud','Label(495, 386, 382, direct ?', 'if (!world.SouthRingOpen) Label(495, 386, 382, direct ?')
    edit('Features/guide/GuideHud','case "shift_board": return', 'case "south_ring": return "由南街传送至候钟埠。北院为单人终局，四角为单人回响。";\n                case "shift_board": return')
    edit('Features/guide/GuideHud','TrialLine(Px(guideX)-8,Py(guideY)-8,17,17,Ink);','''if (id == "south_ring")
            {
                int mx=Px(x)+28, my=Py(y)-16;
                if (Math.Abs(mx-Px(guideX)) <= 16 && Math.Abs(my-Py(guideY)) <= 16) mx=Px(x)-12;
                canvas.GuideRing(mx,my);
            }
            TrialLine(Px(guideX)-8,Py(guideY)-8,17,17,Ink);''')
    edit('SettingsHud','else if (i==2) ToggleSfx();','else if (i==2) ToggleSfx();\n            else if (i==4 && world.CanRescue) { world.Rescue(); DrawStage(); }')
    edit('SettingsHud','game.Pending ? 3:4;', 'game.Pending ? 3 : world.CanRescue ? 5 : 4;')
    edit('SettingsHud','game.InRoom?"撤回南门？"','game.InRoom?(world.AtQuay?"撤回门外？":"撤回南门？")')
    edit('SettingsHud','game.InRoom?"撤回南门":"保存并退出"','game.InRoom?(world.AtQuay?"撤回门外":"撤回南门"):"保存并退出","脱困回暮铃镇"')
    edit('SettingsHud','Label(406,458,472,danger', 'Label(406,486,472,danger')
    for path in files:
        if path.resolve() != path or not path.is_relative_to(project) or path.exists() and path.stat().st_nlink != 1: raise ValueError(path)
    for path, raw in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    return files

if __name__ == '__main__':
    print(len(apply(sys.argv[1])), 'files prepared')
