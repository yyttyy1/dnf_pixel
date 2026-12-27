using System;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly Color Gold = new Color32(255, 214, 126, 255), Ivory = new Color32(255, 245, 216, 255),
            Jade = new Color32(130, 242, 202, 255), Ink = new Color32(29, 28, 43, 241);
        GUIStyle title, body, small, button;
        string Key(InputActionId action) => keys.KeyLabel(action);
        GUIStyle Style(int size, Color color) => new GUIStyle(GUI.skin.label) {
            font = font, fontSize = size, wordWrap = true, alignment = TextAnchor.MiddleLeft,
            normal = { textColor = color }
        };
        void Panel(float x, float y, float w, float h)
        {
            GUI.color = Ink;
            GUI.DrawTexture(new Rect(x,y,w,h), Texture2D.whiteTexture);
            GUI.color = Gold;
            GUI.DrawTexture(new Rect(x,y,w,2), Texture2D.whiteTexture);
            GUI.color = Color.white;
        }
        bool Button(int x, int y, int width, string text, bool selected = false)
        {
            GUI.backgroundColor = selected ? new Color(1f,.73f,.32f) : new Color(.62f,.6f,.79f);
            bool pressed = GUI.Button(new Rect(x, y, width, 50), text, button);
            GUI.backgroundColor = Color.white;
            return pressed;
        }
        void Label(int x, int y, int w, string text, GUIStyle style = null, int h = 42) =>
            GUI.Label(new Rect(x, y, w, h), text, style ?? body);
        void Confirm() { game.Confirm(); controls.Flush(); DrawStage(); }

        void OnGUI()
        {
            if (clearPointer) { GUIUtility.hotControl=0; clearPointer=false; }
            if (bindings && bindings.IsOpen) return;
            if (title == null)
            {
                title = Style(31, Gold); body = Style(23, Ivory); small = Style(20, Jade);
                button = new GUIStyle(GUI.skin.button) { font = font, fontSize = 22, wordWrap = false };
            }
            float s = Mathf.Min(Screen.width / 1280f, Screen.height / 720f);
            var matrix = GUI.matrix;
            GUI.matrix = Matrix4x4.TRS(new Vector3((Screen.width - 1280*s)/2,(Screen.height - 720*s)/2,0),
                Quaternion.identity, new Vector3(s,s,1));
            try
            {
                if (error != null) { DrawStartupError(); return; }
                if (game.Trail.Active) DrawTrailWorld();
                else if (!game.InRoom) canvas.Draw(world);
                if (game.InRoom)
                {
                    var issue = game.InTrial ? finalLayers?.Issue : view.AppearanceIssue;
                    if (issue != null) Label(533,140,216,issue,small);
                }
                if (!focused) return;
                if (release && Event.current.isMouse) return;
                if (settingsOpen) { SettingsHud(); return; }
                if (controls.Paused) { PauseHud(); return; }
                if (world.Departing) return;
                if (world.TravelOpen) { DrawTravelPrompt(); return; }
                if (game.Trail.Active) { DrawTrailHud(); return; }
                if (visitPage != VisitPage.Closed) { DrawHomecoming(); return; }
                if (atlas != AtlasPage.Closed) { DrawAtlas(); return; }
                if (world.Party != null) { ExpeditionPanel(); return; }
#if UNITY_5_3_OR_NEWER
                if (game.InTrial && game.Running && game.Trial.Sample != null)
                {
                    expeditionHud.Draw(game.Trial.Sample,keys,font,soloActor:PaintSoloForm);
                    SoloFormStatus();
                    if (keys.Profile.GetKey(Pause)==InputKey.None && Button(1120,110,130,"暂停"))
                    { controls.SetPaused(true); EnterPause(); }
                    return;
                }
#endif
                if (game.Running && keys.Profile.GetKey(Pause)==InputKey.None && Button(1120,110,130,"暂停"))
                { controls.SetPaused(true); EnterPause(); return; }
                if (game.Practice != null) { PracticeHud(game.Practice); return; }
                if (game.Pending || game.Cleared || game.Defeated) { ResultMenu(); return; }
                if (game.InRoom) FightHud(); else TownHud();
            }
            finally
            {
                if (prefs!=null && !settingsOpen && !controls.Paused && infoUntil>Now && !game.Running)
                { Panel(365,88,550,52); Label(384,92,520,prefs.Message,small); }
                GUI.matrix=matrix;
            }
        }

        void ChangeOutfit()
        {
            if (!IsSwordLook)
            {
                world.Close();
                game.CloseSite();
                SyncPanel();
            }
            SwitchWardrobeSleeve();
        }
        void StreetMap()
        {
            Panel(136,12,1008,696);
            Label(166,29,470,"暮铃镇   /   街区图",title);
            if (Button(928,25,181,Key(Pause)+"   返回")) { world.Close(); SyncPanel(); return; }
            canvas.Overview(world);
            int px=160+(int)Math.Round(world.Nav.X*.625), py=90+(int)Math.Round(world.Nav.Y*.625);
            foreach(var site in mapSites)
            {
                if (!MapSiteVisible(site.id)) continue;
                int x=160+(int)Math.Round(site.x*.625), y=90+(int)Math.Round(site.y*.625);
                int labelY=Math.Abs(px-x)<76 && Math.Abs(py-y+26)<23 ? y+10 : y-46;
                if (site.id == "shift_board") labelY = y - 85;
                Panel(x-58,labelY,116,38);
                if (site.id == "south_ring")
                {
                    canvas.OverviewRing(x-40,labelY+19);
                    Label(x-22,labelY,80,site.name,small,38);
                }
                else Label(x-47,labelY,112,site.name,small,38);
                TrialLine(x-4,y-4,9,9,Gold);
            }
            TrialLine(px-10,py-10,21,21,Ink);
            TrialLine(px-7,py-7,15,15,Jade);
            Label(166,646,935,"青色方块是你的位置。靠近金色地标后按 "+Key(Interact)+" 互动，南门可选择出战路线。",body);
        }
        static readonly (string id,string name,int x,int y)[] mapSites = TownWalkV02.Sites.Concat(new[] { ("south_ring", "南街阵", 846, 602) }).ToArray();
        string SiteName(string id) => id == "gate" ? "南门   /   选择下一步" : mapSites.FirstOrDefault(s=>s.id==id).name ?? "路线";
        void Shortcut(int id) { world.Shortcut(id); SyncPanel(); }
        void TouchSite()
        {
            world.Touch(world.Near);
            world.Freeze();
            SyncPanel();
            DrawStage();
        }
        void TownHud()
        {
            if (world.AtQuay) { QuayHud(); return; }
            if (tab == 0 && !game.SiteMenu)
            {
                string near = world.Near;
                Panel(18,16,650,68);
                Label(38,28,312,game.Ended ? "旅程已完成" : game.Summoner ? "暮铃镇  /  召唤师" : "暮铃镇   /   铃庭环街",title);
                Label(366,29,292,$"Lv.{game.P.level}   金币 {game.P.gold}   {game.P.encounterCounter}/{game.RoomCount}",small);
                Panel(694,16,568,68);
                if(Button(704,25,87,world.Running ? "步行" : "跑步")) world.Running = !world.Running;
                if(Button(797,25,96,"街区图")) { Shortcut(5); return; }
                if(Button(899,25,94,"手记")) { Shortcut(4); return; }
                if(Button(999,25,154,"冒险册",true)) { SetAtlas(AtlasPage.Guide); return; }
                if(Button(1159,25,92,"设置")) { OpenPreferences(); return; }
                // The south edge fits above the lower strip at spawn. Keep feet visible near the borders.
                int y = world.Nav.Lens.FootY > 286 ? 94 : 621;
                bool trackingRumor = game.TrackedSite != null;
                if (trackingRumor || world.Destination >= 0) DrawGateLead();
                else if (game.JournalLead?.Site is string site && site != "atlas") DrawGateLead(site);
                Panel(18,y,1244,84);
                if (world.Destination >= 0 && !trackingRumor)
                {
                    Label(40,y+3,497,"经南街阵 · " + QuayMap.Names[world.Destination],body,36);
                    Label(40,y+37,520,game.Message,small,44);
                    if (Button(571,y+17,148,"停止引路")) { world.UnmarkDoor(); return; }
                }
                else if (trackingRumor)
                {
                    var r = game.Rumors.Chapter(game.TrackedChapter);
                    Label(40,y+3,497,"引路 · " + r.Name,body,36);
                    Label(40,y+37,520,r.Directions,small,44);
                    if (Button(571,y+17,148,"停止引路")) { game.StopTracking(); return; }
                }
                else JournalStreet(y);
                if (near != null)
                {
                    if (Button(746,y+17,498,Key(Interact)+"   "+(near == "south_ring" ? "去候钟埠" : game.SitePrompt(near)),true)) TouchSite();
                }
                else
                {
                    Label(749,y+4,498,Key(MoveLeft)+Key(MoveUp)+Key(MoveDown)+Key(MoveRight)+" 移动    "+Key(Pause)+" 菜单    "+Key(QuickSave)+" 保存",small,36);
                    Label(749,y+40,498,AtlasShortcutHint(),small,36);
                }
                if (ResidentClick()) SetAtlas(AtlasPage.Residents);
                return;
            }
            if (tab == 5) { StreetMap(); return; }
            Panel(28,24,1224,82);
            Label(58,42,389,"暮铃镇   /   远征手记",title);
            Label(451,43,462,$"{CharacterClassCatalog.Name(game.P.classId)}    Lv.{game.P.level}    金币 {game.P.gold}    首胜 {game.P.encounterCounter}/{game.RoomCount}");
            if (tab == 1 && Button(900,41,168,"切换外观")) { ChangeOutfit(); return; }
            if (game.ActiveSite==null && (craft==null || craft.Request==null) && Button(1080,41,145,"游戏设置")) { OpenPreferences(); return; }
            if (tab == 0)
            {
                bool routes = game.SiteRoutes;
                if (routes && Button(900,41,304,"山门  ·  查看条件")) { world.Close(); SyncPanel(); OpenSummit(); return; }
                Panel(48,126,751,474);
                Label(76,138,306,SiteName(game.ActiveSite),title);
                if (routes && game.TownPages > 1)
                {
                    if (Button(468,136,100,"上页")) { game.TurnTownPage(-1); return; }
                    Label(592,140,68,$"{game.TownPage + 1}/{game.TownPages}",small);
                    if (Button(671,136,100,"下页")) { game.TurnTownPage(1); return; }
                }
                Label(76,192,694,Key(MoveUp)+" / "+Key(MoveDown)+" 选择    "+Key(Interact)+" 确认    "+Key(Pause)+" 返回街上",small);
                int start = routes ? game.TownPage * Campaign.TownRows : 0;
                for (int i = start; i < Math.Min(start+Campaign.TownRows,game.SiteCount); ++i)
                {
                    bool selected = i == game.SiteIndex;
                    if (Button(76,241+(i-start)*56,694,(selected ? "›   " : "")+game.SiteRow(i).title,selected))
                    {
                        game.PickSiteRow(i); controls.Flush(); SyncPanel(); DrawStage(); return;
                    }
                }
                if (game.SiteCount>0) Label(76,524,698,game.SiteRow(game.SiteIndex).hint,small,66);
                Panel(841,126,386,474);
                if (game.HuntOffer != null && (game.SiteIndex == 1 || game.RumorPanel == 1)) DrawHuntGuide();
                else if (game.RumorPanel > 1) DrawRumorPanel();
                else
                {
                    Label(879,151,309,"随身菜单",title);
                    if (Button(879,224,309,"冒险手记")) { Shortcut(4); return; }
                    if (Button(879,286,309,"技能  ·  装配")) { Shortcut(3); return; }
                    if (Button(879,348,309,"装备  ·  预设")) { Shortcut(1); return; }
                    if (Button(879,410,309,"制作  ·  升阶")) { Shortcut(2); return; }
                }
                if (Button(879,514,309,"返回街上")) { world.Close(); SyncPanel(); return; }
            }
            else
            {
                if (tab == 4) ShowJournal();
                else if (tab == 3) Skills();
                else if (tab == 2) CraftGuide();
                else Workshop();
                if (tab == 0) { world.Close(); SyncPanel(); return; }
            }
            if (tab == 1 && page == 0 && gearSlot == "weapon") return;
            Panel(28,615,1224,80);
            if (tab == 4)
                Label(52,619,1176,Key(MoveLeft)+" / "+Key(MoveRight)+" 分类     "+Key(MoveUp)+" / "+Key(MoveDown)+" 选条目     "+Key(Pause)+" 返回    ·    翻阅和追踪不领取奖励",small,72);
            else Label(52,619,1176,game.Message,body,72);
        }

        void Skills()
        {
            Panel(48,120,1180,480);
            if (Button(76,143,125,"返回")) { tab = page = 0; return; }
            Label(225,145,240,"章节技能",title);
            if (game.SkillChoices.Length == 0)
            {
                Label(80,235,1080,"当前职业暂时没有可换装的章节技能。",body);
                Label(80,310,1080,string.Join("  ·  ", game.P.unlockedSkills.Select(id => game.Service.Catalog.Config.Skill(id).name)),small,110);
                return;
            }
            Label(475,145,705,game.Summoner ? "选择槽位再装配，变更自动保存。终局试炼仅可用基础技能。" :
                "选槽换招，自动保存。单人试炼仅留痕开核可用挑星和远岫。",small);
            var build = game.Service.CreateBuild();
            var equipped = game.P.skillLoadout.Snapshot(build);
            for (int i = 0; i < Campaign.Slots.Length; i++)
            {
                string name = equipped[i] == null ? "空槽" : game.Service.Catalog.Config.Skill(equipped[i]).name;
                if (Button(76 + i*302,210,288,Key(Campaign.Slots[i])+"    "+name,page == i)) page = i;
            }
            var selected = Campaign.Slots[page];
            if (equipped[page] != null && Button(998,210,200,"卸下"))
            { game.SetSkill(selected,equipped[page],null); return; }
            for (int i = 0; i < game.SkillChoices.Length; i++)
            {
                var (skill, level) = game.SkillChoices[i];
                int y = game.SkillChoices.Length > 4 ? 273 + i*54 : 290 + i*72;
                int slot = Array.IndexOf(equipped,skill.id);
                Label(80,y,230,$"Lv.{level}    {skill.name}");
                string rule = skill.id switch {
                    SwordForms.Lift => "    近身截击，挑起小怪",
                    SwordForms.Arc => "    锁定朝向，长弧推离",
                    "swordsman_parry" => "    完美格挡后使用",
                    "summoner_drive" => "    火狐扫近身群敌",
                    "summoner_recall" => "    召回伙伴，强化下一令",
                    "summoner_feather" => "    铃鸮锁前方最远敌脚下",
                    "summoner_shelter" => "    矿甲犰减伤一半，持续3秒",
                    _ => ""
                };
                Label(332,y,600,$"蓝量 {skill.mp:0}    基础冷却 {skill.cooldown:0.#} 秒{rule}",small);
                bool study = SwordForms.CanStudy(game.P, game.Service.Catalog.Config, skill.id);
                if (!study && !build.HasUnlockedSkill(skill.id)) Label(1020,y,166,"未学会",small);
                else if (slot >= 0) Label(1000,y,200,"已装配 · " + Key(Campaign.Slots[slot]),small);
                else if (Button(998,y,200,(study ? "补学并装到 " : "装到  ")+Key(selected)))
                { game.SetSkill(selected,equipped[page],skill.id); return; }
            }
        }

        void Workshop()
        {
            if (tab == 1) { GearOverview(); return; }
            var p = game.P;
            var service = game.Service;
            var current = CombatBuildFactory.ActivePreset(p);
            Panel(48,120,1180,480);
            if (Button(76,143,125,"返回")) { tab = page = 0; return; }
            Label(224,144,270,tab == 1 ? "装备   " + p.inventory.Count + "/" + p.inventoryCapacity : "工坊",title);
            int total = tab == 1 ? p.inventory.Count : config.recipes.Length + config.ascensions.Length;
            if (Button(868,143,115,"上一页")) page = Math.Max(0,page-1);
            Label(1000,144,80,$"{page+1}/{(total+5)/6}");
            if (Button(1084,143,115,"下一页")) page = Math.Min((total-1)/6,page+1);
            if (tab == 1)
            {
                int left = 480;
                foreach (var preset in p.presets)
                {
                    if (Button(left,143,160,preset.name,current.id == preset.id)) game.Message = service.SwitchPreset(preset.id).Message;
                    left += 170;
                }
            }
            for (int i = page*6; i < Math.Min(total,page*6+6); ++i)
            {
                int y = 220 + (i % 6)*60;
                if (tab == 1)
                {
                    var item = p.inventory[i];
                    var def = service.Catalog.Item(item.itemId);
                    bool equipped = current.Contains(item.instanceId);
                    Label(80,y,760,$"{config.equipmentSlots.First(s=>s.slot==def.slot).name}    {def.name}    Lv.{def.requiredLevel}    {item.rank} 阶");
                    if (Button(998,y,200,equipped ? "已装备 · 卸下" : "装备",equipped))
                        game.Message = (equipped ? service.Unequip(def.slot) : service.Equip(item.instanceId,def.slot)).Message;
                    continue;
                }
                bool ascent = i >= config.recipes.Length;
                var step = ascent ? config.ascensions[i-config.recipes.Length] : null;
                var recipe = ascent ? null : service.Catalog.Config.recipes[i];
                var costs = ascent ? step.materialCosts : recipe.materialCosts;
                var name = ascent ? step.name : service.Catalog.Item(recipe.outputItem).name;
                Label(80,y,275,name);
                Label(350,y,636,string.Join("  ",costs.Select(c => $"{service.Catalog.Item(c.itemId).name} {service.MaterialCount(c.itemId)}/{c.quantity}")) +
                    (ascent ? "" : "  金币 " + recipe.goldCost), small,52);
                if (Button(998,y,200,ascent ? "升阶" : "制作"))
                {
                    string request = Guid.NewGuid().ToString("N");
                    var owned = ascent ? p.inventory.FirstOrDefault(t => t.itemId == step.item && t.rank == step.fromRank) : null;
                    game.Message = !ascent ? service.Craft(recipe.id,request).Message : owned == null ? "缺少对应阶数的装备" :
                        service.Ascend(owned.instanceId,step.id,request).Message;
                }
            }
        }
        void ResultMenu()
        {
            if (game.Hunt != null) { HuntResult(); return; }
            DrawReport();
            if (world.DoorResult) { DrawDoorResult(); return; }
            if (game.InTrial && game.Cleared) { DrawFinaleHud(); DrawEndingReceipt(); return; }
            if (game.InTrial && game.Defeated && !game.Pending) { TrialFailureMenu(); return; }
            Panel(302,165,676,310);
            string titleText = game.Pending ? "结算待重试" : game.Defeated ? "挑战失败" : "战斗胜利";
            Label(335,192,597,titleText,title);
            if (!FirstForgeReceipt()) Label(335,245,600,game.Defeated ? "重试会恢复本场生命、蓝量及冷却。" : game.Message, body,95);
            if (game.Defeated && Button(336,376,269,Key(Retry)+"   重试",true)) { game.Retry(); controls.Flush(); DrawStage(); return; }
            var verb = game.Pending ? "重试结算" : world.AtQuay ? "撤回门外" : "回镇";
            if (Button(624,376,314,Key(Interact)+"   "+verb,!game.Defeated)) Confirm();
        }

        partial void ShowBoss1(BattleSimulation battle);

        void FightHud()
        {
            if (game.InTrial) { TrialFightHud(); DrawFinaleHud(); return; }
            if (game.Hunt != null) HuntHud();
            else
            {
            Panel(22,18,1236,124);
            {
                var b = game.Battle;
                Label(45,25,704,$"{(game.Echo != null ? "回响 · " : "")}{b.CurrentRoomName}    生命 {b.Hp:0}/{b.MaxHp:0}    蓝量 {b.Mp:0}/{b.MaxMp:0}",body);
                ShowMobility(b);
                if (game.ClockFight)
                    Label(780,82,440, game.First.BellAvailable ? Key(Interact) + " 敲钟 · 预警或出招时限一次" : "铜钟已响 · 本场已用",small);
                ThreatStrip(b,game.ClockFight ? 710 : 1160);
            }
            ShowBoss1(game.Battle);
            ShowBoss2(game.Battle);
            ShowBoss3(game.Battle);
            ShowBoss4(game.Battle);
            DrawReport();
            }
            if (game.Battle.Summon != null) { SummonBar(game.Battle.Summon); return; }
            {
                Panel(22,634,1236,36);
                for (int i = 0; i < Campaign.Slots.Length; ++i)
                {
                    var slot = Campaign.Slots[i];
                    var id = game.P.skillLoadout.Resolve(slot,game.Battle.Build);
                    string text = "空槽";
                    if (id != null)
                    {
                        float cooldown = game.Battle.GetSkillCooldownMs(id);
                        var status = game.Battle.GetSkillAvailability(id);
                        text = config.Skill(id).name + (cooldown > 0 ? $"   {cooldown/1000:0.0} 秒" :
                            status == SkillAvailability.NeedsPerfectBlock ? "   待完美格挡" :
                            status == SkillAvailability.LowMp ? "   蓝量不足" : "");
                    }
                    Label(46 + i*396,635,390,Key(slot) + "    " + text,small,34);
                }
            }
            Panel(22,670,1236,43);
            Label(46,671,1175,$"{Key(BasicAttack)} 普攻      {Key(Chase)} 追斩      {Key(Break)} 破势      {Key(Guard)} 回风守      {Key(Jump)} 跳跃      {Key(Pause)} 暂停");
        }
    }
}

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void PracticeHud(TideDrill drill)
        {
            if (drill.Done)
            {
                Panel(236,156,808,350);
                Label(280,188,700,drill.Passed ? "练习达成" : "再试一次",title);
                Label(280,245,730,drill.Summary,body,60);
                string feedback = drill.Passed ? "练习结束，不消耗道具、不发奖励。" : !drill.CounterMode ?
                    $"约 1.00 秒按 {Key(drill.Slot)}，让两道旋风分别扫中身前与身后的目标。" :
                    drill.Perfect == 0 ? $"落石前一刻（约 1.18 秒）按 {Key(Guard)} 完美格挡。" :
                    $"已经完美格挡！等到约 1.70 秒，按 {Key(drill.Slot)} 还击。";
                Label(280,312,730,feedback,small,60);
                if (Button(280,402,330,Key(Retry)+"    再练一次",!drill.Passed))
                { game.Retry(); controls.Flush(); DrawStage(); return; }
                if (Button(650,402,343,Key(Interact)+"    返回出发页",drill.Passed)) Confirm();
                return;
            }
            int t = drill.Time;
            string skillKey = Key(drill.Slot);
            string action = drill.CounterMode ? $"1.18 秒  {Key(Guard)} 精挡     1.70 秒  {skillKey} 反击" :
                $"1.00 秒  {skillKey} 旋风双扫，前后各命中一次";
            string cue = drill.Casts > 0 ? $"命中 {drill.Hits} 次" : !drill.CounterMode ?
                t < 98 ? "准备旋风" : t <= 135 ? skillKey + "  旋风" : "目标已靠近" :
                t < 120 ? "落石将至" : t < 150 ? Key(Guard) + "  精挡" : drill.Perfect == 0 ? "错过精挡" :
                t < 180 ? "完美格挡" : t < 230 ? skillKey + "  反击" : "已过反击时机";
            Panel(22,18,1236,132);
            Label(46,30,1160,$"舟册练习 · {drill.Name}     {t/120f:0.00} / 2.50 秒      {cue}",title);
            Label(46,89,1160,action+"      仅本场试装，不消耗道具、不发奖励。",small);
            var b = drill.Arena;
            Panel(22,614,1236,86);
            Label(46,636,930,$"生命 {b.Hp:0}    蓝量 {b.Mp:0}/{b.MaxMp:0}    {config.Skill(drill.Skill).name} 冷却 {b.GetSkillCooldownMs(drill.Skill)/1000f:0.0} 秒     {Key(Pause)} 暂停");
            if (Button(986,632,243,Key(Interact)+"    返回出发页")) Confirm();
        }
    }
}

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        JournalBook journal;

        void OpenJournal()
        {
            journal = game.ReadJournal();
            var focus = journal.Tasks.Find(t => t.CanTrack && game.JournalPinned(t));
            JournalFilter(focus?.Category ?? (game.Ended ? JournalGroup.Rumor : JournalGroup.Main),focus);
            world.JournalInput = JournalKeys;
            tab = 4;
        }

        void ShowJournal() => JournalPanel();
    }
}

namespace DnfPixel.Adventure
{
    using System.Collections.Generic;

    public sealed partial class M4Game
    {
        string gearSlot = "weapon";
        int gearIndex;

        void GearOverview()
        {
            if (page > 0) { OutfitBook(); return; }
            var p = game.P;
            var current = CombatBuildFactory.ActivePreset(p);
            var catalog = game.Service.Catalog;
            Panel(48,120,1180,480);
            if (Button(66,133,110,"返回")) { tab = page = 0; return; }
            int count = config.equipmentSlots.Count(s => !string.IsNullOrEmpty(current.Get(s.slot)));
            Label(190,136,291,$"装备 {count}/{config.equipmentSlots.Length}    背包 {p.inventory.Count}/{p.inventoryCapacity}");
            if (Button(490,133,140,"搭配册"))
            {
                page = 1;
                for (int i = 0; i < FixedOutfit.Plans.Count; ++i)
                    if (FixedOutfit.Plans[i].Id == current.id) page = i+1;
                return;
            }
            int x = 1214 - p.presets.Count * 190;
            foreach (var preset in p.presets)
            {
                bool active = preset.id == current.id;
                if (Button(x,133,180,preset.name,active) && !active)
                {
                    var result = game.Service.SwitchPreset(preset.id);
                game.ResultSound(result.Ok,"Loadout");
                    game.Message = result.Message;
                    if (result.Ok) gearIndex = 0;
                    return;
                }
                x += 190;
            }

            // Each column holds six buttons and two group headings in table order.
            int Group(int left, int y, string group, string name)
            {
                Label(left+4,y,258,name,small,30);
                y += 32;
                foreach (var row in config.equipmentSlots.Where(s => s.group == group))
                {
                    var worn = CombatBuildFactory.Find(p,current.Get(row.slot));
                    string state = worn != null ? catalog.Item(worn.itemId).name : GearEmpty(p,row);
                    bool selected = row.slot == gearSlot;
                    if (Button(left,y,266,row.name + "   " + state,selected) && !selected)
                    { gearSlot = row.slot; gearIndex = 0; }
                    y += 56;
                }
                return y;
            }
            Group(66,Group(66,189,"weapon","武器"),"armor","防具");
            Group(344,Group(344,189,"jewelry","首饰"),"special","特殊装备");

            var slot = config.equipmentSlots.First(s => s.slot == gearSlot);
            var equipped = CombatBuildFactory.Find(p,current.Get(gearSlot));
            var candidates = p.inventory.Where(i => i != equipped &&
                EquipmentPreset.Canonical(catalog.Item(i.itemId).slot) == gearSlot).ToArray();
            gearIndex = Math.Min(gearIndex,Math.Max(0,candidates.Length-1));
            string position = candidates.Length == 0 ? "无候选" : $"候选  {gearIndex+1}/{candidates.Length}";
            Label(640,198,300,slot.name + "   /   " + position);
            if (candidates.Length > 1)
            {
                if (Button(958,194,118,"上一件")) { gearIndex = (gearIndex+candidates.Length-1)%candidates.Length; return; }
                if (Button(1086,194,118,"下一件")) { gearIndex = (gearIndex+1)%candidates.Length; return; }
            }
            var candidate = candidates.Length == 0 ? null : candidates[gearIndex];
            WeaponPreview(candidate);
            GearCard(640,"当前",equipped,GearEmpty(p,slot));
            GearCard(928,"候选",candidate,"暂无同槽装备");
            if (equipped != null && Button(640,533,270,"卸下当前"))
            {
                var result = game.Service.Unequip(gearSlot);
                game.ResultSound(result.Ok,"Loadout");
                game.Message = result.Message;
                if (result.Ok) gearIndex = p.inventory.TakeWhile(i => i != equipped)
                    .Count(i => EquipmentPreset.Canonical(catalog.Item(i.itemId).slot) == gearSlot);
                return;
            }
            if (candidate == null)
            {
                Label(640,437,560,"选择左侧槽位，查看背包中的同槽装备。",small,82);
                return;
            }
            if (catalog.CheckEquipment(p,catalog.Item(candidate.itemId),gearSlot,out string reason) != ProgressionCode.Ok)
            {
                Label(640,437,560,"暂不能装备：" + reason,small,82);
                return;
            }
            Label(640,437,564,"预设变化   " + GearChange(candidate),small,82);
            if (Button(928,533,276,"装备候选",true))
            {
                var result = game.Service.Equip(candidate.instanceId,gearSlot);
                game.ResultSound(result.Ok,"Loadout");
                game.Message = result.Message;
                if (result.Ok) gearIndex = 0;
            }
        }

        static string GearEmpty(GameProfile p, EquipmentSlotData row)
        {
            if (p.level < row.level) return $"Lv.{row.level} 开放";
            if (!string.IsNullOrEmpty(row.unlock) && !p.unlockedFeatures.Contains(row.unlock) &&
                !(row.slot == "necklace" && p.unlockedFeatures.Contains("equipment.necklace"))) return "未解锁";
            return "空位";
        }

        static string GearSigned(float value) => value.ToString("+0.##;-0.##;0");

        void GearCard(int x, string kind, ItemInstance item, string empty)
        {
            if (item == null) { Label(x,255,276,kind + "   " + empty,small,34); return; }
            var p = game.P;
            var catalog = game.Service.Catalog;
            var def = catalog.Item(item.itemId);
            int level = game.Service.EnhancementLevel(item);
            string enhanced = level > 0 ? $"   炉阶 +{level}" : "";
            ForgeTile(item.itemId,x,256,32);
            Label(x+37,255,239,$"{kind}  #{p.inventory.IndexOf(item)+1}  {def.name}",small,34);
            Label(x,293,276,$"需求 Lv.{def.requiredLevel}   {item.rank} 阶" + enhanced,small,32);
            float attack = catalog.AscensionAttack(p,item);
            if (def.slot == "weapon")
                for (int i = 0; i < level; i++) attack += catalog.Enhancement(i).attackBonus;
            var stats = new List<string>();
            foreach (var stat in def.baseStats ?? Array.Empty<StatModifierData>())
            {
                if (stat.stat == "Attack") attack += stat.value;
                else if (stat.stat == "MaxHp") stats.Add("生命 " + GearSigned(stat.value));
                else if (stat.stat == "MaxMp") stats.Add("蓝量 " + GearSigned(stat.value));
                else if (stat.stat == "Defense") stats.Add("减伤 " + GearSigned(stat.value) + "%");
            }
            if (attack != 0) stats.Insert(0,"攻击 " + GearSigned(attack));
            Label(x,331,276,stats.Count > 0 ? string.Join("   ",stats) : "无基础属性",body,36);
            var effects = new List<ModifierDefinition>();
            bool reverse = CombatBuildFactory.AppendItem(p,catalog,def,effects);
            Label(x,371,276,effects.Count == 0 ? "无附加效果" :
                (reverse ? "反面 · " : "") + string.Join("\n",effects.Select(GearEffect)),small,62);
        }

        string GearEffect(ModifierDefinition m) => SummonGrowth.Caption(game.P,GearLabel(m));

        static string GearLabel(ModifierDefinition m)
        {
            string n = Math.Min(Math.Max(0,m.value),Math.Max(0,m.cap)).ToString("0.##");
            switch (m.operation)
            {
                case "RestoreMp":
                    string condition = string.IsNullOrEmpty(m.condition) ? "" :
                        "生命 ≥ " + m.condition.Substring("HpAbove:".Length) + "% 时\n";
                    return condition + "普攻命中回蓝 +" + n;
                case "RefundCooldownMs": return "追斩命中返 " + n + "ms";
                case "EmpowerNextBreakPercent": return "精挡后破势 +" + n + "%";
                case "DamageTakenPercent": return "受到伤害 +" + n + "%";
                case "CooldownReductionPercent": return "技能冷却 -" + n + "%";
                default: return m.id;
            }
        }

        // Commits replace GameProfile. Reuse the same read-only comparison across IMGUI passes.
        GameProfile gearProfile;
        string gearPreviewId, gearSummary;
        string GearChange(ItemInstance candidate)
        {
            var p = game.P;
            if (gearProfile == p && gearPreviewId == candidate.instanceId) return gearSummary;
            var preview = p.Clone();
            CombatBuildFactory.ActivePreset(preview).Set(gearSlot,candidate.instanceId);
            var before = game.Service.CreateBuild();
            var report = new CombatBuildFactory(game.Service.Catalog).Preview(preview);
            var after = report.Build;
            var stats = new List<string>();
            var effects = new List<string>();
            void Add(List<string> line, string label, float delta, string unit = "")
            {
                if (Math.Abs(delta) > .001f) line.Add(SummonGrowth.Caption(p,label) + " " + GearSigned(delta) + unit);
            }
            Add(stats,"攻击",(after.attackScale-before.attackScale)*Math.Max(1,config.progression[0].baseAttack));
            Add(stats,"生命",after.maxHp-before.maxHp);
            Add(stats,"蓝量",after.maxMp-before.maxMp);
            Add(stats,"减伤",after.damageReductionPercent-before.damageReductionPercent,"百分点");
            Add(effects,"受到伤害",after.damageTakenPercent-before.damageTakenPercent,"百分点");
            Add(effects,"技能冷却",(after.cooldownScale-before.cooldownScale)*100,"百分点");
            Add(effects,"普攻回蓝",after.basicHitMpBonus-before.basicHitMpBonus);
            float hp = Math.Max(before.highHpThresholdPercent,after.highHpThresholdPercent);
            Add(effects,$"生命≥{hp:0.##}% 普攻回蓝",after.basicHitHighHpBonus-before.basicHitHighHpBonus);
            Add(effects,"追斩返还",after.chaseHitCooldownRefundMs-before.chaseHitCooldownRefundMs,"ms");
            Add(effects,"精挡后破势",after.perfectBlockBreakBonusPercent-before.perfectBlockBreakBonusPercent,"百分点");
            gearSummary = stats.Count > 0 ? string.Join("   ",stats) : "属性不变";
            gearSummary += "\n" + (effects.Count > 0 ? string.Join("   ",effects) : "效果不变");
            if (report.Overflow.Length != 0) gearSummary += "\n溢出：" + SummonGrowth.Caption(p,report.Overflow);
            gearProfile = p;
            gearPreviewId = candidate.instanceId;
            return gearSummary;
        }
    }
}

namespace DnfPixel.Adventure
{
    using System.Collections.Generic;

    public sealed partial class M4Game
    {
        sealed class CraftCost
        {
            internal string Caption, Hint, Payment;
            internal int Missing;
            internal readonly List<string> Sources = new List<string>();
        }

        CraftCost CraftMaterial(MaterialCostData cost, bool surplusOnly, MaterialCostData[] payable = null)
        {
            var service = game.Service;
            var p = game.P;
            int stock = service.MaterialCount(cost.itemId), reserved = 0, available = stock;
            if (surplusOnly) service.MaterialBudget(cost.itemId, out reserved, out available);
            string name = service.Catalog.Item(cost.itemId).name;
            int due = payable == null ? cost.quantity : Array.Find(payable, v => v.itemId == cost.itemId)?.quantity ?? 0;
            int missing = Math.Max(0, due - available);
            var line = new CraftCost {
                Missing = missing,
                Payment = $"{name} ×{due}" + (due < cost.quantity ? $"（旧炉抵 {cost.quantity-due}）" : ""),
                Caption = due < cost.quantity ? $"{name}  实扣 {due} · 旧炉抵 {cost.quantity-due}" :
                    $"{name}   {(reserved > 0 ? "可用" : "")}{available}/{cost.quantity}   " +
                    (missing > 0 ? $"还差 {missing}" : "已齐")
            };
            int guaranteed = 0, possible = 0;
            foreach (var win in config.firstClears)
            {
                var fixedItem = Array.Find(win.grants, g => g.itemId == cost.itemId);
                // Only the non-guaranteed entries of the linked pool get rolled by ChapterClaims.
                var lottery = win.optionalPool == 0 ? null : Array.Find(config.dropTable, d =>
                    d.room == win.optionalPool && !d.guarantee && d.entryKind == "item" && d.entry == cost.itemId);
                if (fixedItem == null && lottery == null) continue;
                string room = Array.Find(config.chapterRooms, r => r.nodeId == win.nodeId).name;
                bool cleared = p.world.worldFlags.Contains("clear:" + win.nodeId);
                bool credited = p.claimedRewards.Contains(win.rewardId);
                bool backfill = credited && !cleared && CampaignTables.Routes.Any(r =>
                    r.RewardId == win.rewardId && r.GrantMode == "backfill");
                bool open = !cleared && (!credited || backfill);
                string state = cleared ? "已领 · 不再可得" : backfill ? "经验已领 · 补打可得" :
                    credited ? "记录异常 · 无法再领" : "首通未领";
                string prefix = $"{win.nodeId}  {room}    ";
                if (fixedItem != null)
                {
                    line.Sources.Add(prefix + $"首通保底 ×{fixedItem.quantity}    {state}");
                    if (open) guaranteed += fixedItem.quantity;
                }
                if (lottery != null)
                {
                    // A clear proves the draw was spent, never which item it produced.
                    string chance = cleared ? "机会已用" : !open ? "无法再抽" : backfill ? "补打抽选" : "未抽选";
                    line.Sources.Add(prefix + $"首通随机 ×{lottery.quantity}    {chance} · 非必得");
                    if (open) possible += lottery.quantity;
                }
            }
            string stockHint = reserved > 0 ? $"库存 {stock} · 其他配方预留 {reserved}    " : "";
            string budget = guaranteed + possible == 0 ? "当前战役已无可得来源" :
                $"剩余首通保底 {guaranteed}" + (possible > 0 ? " · 随机另计" : "");
            if (missing > guaranteed + possible && guaranteed + possible > 0) budget += " · 全领仍不足";
            line.Hint = stockHint + budget;
            return line;
        }

        string CraftBlueprint(string flag)
        {
            if (string.IsNullOrEmpty(flag)) return "无需图纸";
            bool known = game.Service.Catalog.HasBlueprint(game.P, flag);
            var win = Array.Find(config.firstClears, w => Array.IndexOf(w.blueprints ?? Array.Empty<string>(), flag) >= 0);
            if (win != null) return $"{win.nodeId} 首通图纸 · " + (known ? "已领" : "未领");
            var row = Array.Find(config.progression, r => Array.IndexOf(r.unlocks ?? Array.Empty<string>(), flag) >= 0);
            if (row == null) return "暂无图纸来源";
            return $"Lv.{row.level} 图纸 · " + (known ? "已解锁" : "未解锁");
        }

        // Successful service transactions replace the profile. Never silently transfer a
        // selection or a retry ticket to an item at the same position in a newer profile.
        sealed class CraftOrder
        {
            internal GameProfile Profile;
            internal int Index, CostIndex, SourcePage, TargetPage;
            internal RecipeDefinition Recipe;
            internal AscensionDefinition Step;
            internal CraftCost[] Costs;
            internal ItemInstance[] Targets;
            internal ItemInstance Selected;
            internal string Name, Requirement, Blocked, Request;
            internal bool Picking, Retry;
            internal string Verb => Step == null ? "制作" : "升阶";
        }
        CraftOrder craft;

        void CraftOpen(int index)
        {
            var p = game.P;
            var catalog = game.Service.Catalog;
            var recipe = index < config.recipes.Length ? catalog.Config.recipes[index] : null;
            var step = recipe == null ? config.ascensions[index - config.recipes.Length] : null;
            var gear = catalog.Item(step == null ? recipe.outputItem : step.item);
            string flag = step == null ? recipe.unlockFlag : step.unlockFlag;
            int level = step == null ? gear.requiredLevel : step.requiredLevel;
            bool surplus = recipe != null && (recipe.repeatable || p.inventory.Exists(i => i.itemId == gear.id));
            MaterialCostData[] payable = null;
            bool covered = recipe == null || LegacyForge.TryQuote(p, catalog, recipe.id, out payable);
            var required = step == null ? recipe.materialCosts : step.materialCosts;
            var costs = required.Select(c => CraftMaterial(c, surplus, covered ? payable : null)).ToArray();
            craft = new CraftOrder {
                Profile = p, Index = index, Step = step, Recipe = recipe, Costs = costs,
                CostIndex = Math.Max(0, Array.FindIndex(costs, c => c.Missing > 0)),
                Name = step == null ? gear.name : $"{step.name} · {gear.name}   {step.fromRank} → {step.toRank} 阶",
                Requirement = $"需要 Lv.{level}    {CraftBlueprint(flag)}    " +
                    (step == null ? $"金币 {recipe.goldCost}" : $"攻击 +{step.attackDelta}"),
                Targets = step == null ? Array.Empty<ItemInstance>() : p.inventory
                    .Where(i => i.itemId == step.item && i.rank == step.fromRank).ToArray()
            };
            if (recipe != null && !recipe.repeatable && p.recipes.Exists(r => r.recipeId == recipe.id))
                craft.Blocked = "已制作 · 此图纸仅能制作一次";
            else if (step != null && craft.Targets.Length == 0)
            {
                var prev = Array.Find(config.ascensions, a => a.item == gear.id && a.toRank == step.fromRank);
                bool advanced = p.inventory.Any(i => i.itemId == step.item && i.rank >= step.toRank);
                craft.Blocked = advanced ? $"已升过此阶 · 没有其他 {step.fromRank} 阶{gear.name}" :
                    prev != null ? $"需要 {step.fromRank} 阶{gear.name} · 先完成「{prev.name}」" : $"请先制作 {gear.name}";
            }
            else if (!catalog.HasBlueprint(p, flag) || p.level < level) craft.Blocked = "尚未满足等级或图纸要求";
            else if (required.Any(c => c.itemId == "bell_cord")) craft.Blocked = "铜丝绳只能用于修桥或修钟";
            else if (!covered && costs.All(c => c.Missing == 0)) craft.Blocked = "材料已为其他配方或炉阶预留";
            else if (costs.Any(c => c.Missing > 0)) craft.Blocked = "材料不足 · 点选材料查看来源";
            else if (recipe != null && p.gold < recipe.goldCost) craft.Blocked = $"还差 {recipe.goldCost - p.gold} 金币";
            else if (recipe != null && p.inventory.Count >= p.inventoryCapacity) craft.Blocked = "背包已满 · 制作需要一个空位";
        }

        void CraftGuide()
        {
            // The existing Escape handler resets page to zero even if the profile is unchanged.
            if (page != -2 || craft == null || craft.Profile != game.P)
            {
                if (page == -2 && craft?.Request != null) game.Message = "档案有变，请重新选择。";
                trailCraftOpen = false;
                CraftOpen(0);
                page = -2;
            }
            Panel(48,120,1180,480);
            if (craft.Request != null) { CraftReview(); return; }
            if (craft.Picking) { CraftTargets(); return; }
            if (DrawTrail(true)) return;
            if (Button(72,138,94,"返回")) { tab = page = 0; craft = null; return; }
            int split = config.recipes.Length;
            bool making = craft.Step == null;
            if (Button(177,138,94,"制作",making)) { CraftOpen(0); return; }
            if (Button(282,138,94,"升阶",!making)) { CraftOpen(split); return; }
            int count = making ? split : config.ascensions.Length;
            int offset = making ? 0 : split;
            int first = (craft.Index - offset) / 6 * 6;
            for (int i = first; i < Math.Min(first + 6, count); i++)
            {
                string text;
                if (making)
                {
                    var r = game.Service.Catalog.Config.recipes[i];
                    var item = game.Service.Catalog.Item(r.outputItem);
                    bool done = !r.repeatable && game.P.recipes.Exists(m => m.recipeId == r.id);
                    text = item.name + (done ? "    已制作" : $"    Lv.{item.requiredLevel}");
                }
                else text = $"{config.ascensions[i].name}    Lv.{config.ascensions[i].requiredLevel}";
                if (Button(72,201 + 55*(i-first),304,text,craft.Index == offset+i)) { CraftOpen(offset+i); return; }
            }
            if (first > 0 && Button(72,537,100,"上一页")) { CraftOpen(offset+first-6); return; }
            Label(207,540,64,$"{first/6+1}/{(count+5)/6}");
            if (first+6 < count && Button(276,537,100,"下一页")) { CraftOpen(offset+first+6); return; }

            Label(412,138,EchoLedger.Open(game.P) ? 215 : 380,craft.Name,title);
            if (EchoLedger.Open(game.P) && Button(635,134,149,"回响追件"))
            { world.Close(); game.CloseSite(); SyncPanel(); OpenEchoHunt(); return; }
            Label(802,138,208,$"背包 {game.P.inventory.Count}/{game.P.inventoryCapacity}",small);
            if (Button(1010,134,188,"留料与来源")) { TrailOpen(true); return; }
            Label(412,181,794,craft.Requirement,small);
            for (int i = 0; i < craft.Costs.Length; ++i)
                if (Button(412 + i*400,230,388,craft.Costs[i].Caption,craft.CostIndex == i))
                { craft.CostIndex = i; craft.SourcePage = 0; return; }
            var cost = craft.Costs[craft.CostIndex];
            Label(412,286,cost.Sources.Count > 4 ? 615 : 788,cost.Hint,small);
            for (int i = 0; i < 4 && craft.SourcePage*4+i < cost.Sources.Count; ++i)
                Label(412,330 + i*40,788,cost.Sources[craft.SourcePage*4+i],body,38);
            if (cost.Sources.Count > 4 && Button(1046,280,150,"更多来源"))
                craft.SourcePage = (craft.SourcePage + 1) % ((cost.Sources.Count + 3) / 4);
            string foot = making ? "点选材料查看来源 · 制作后自动保存" : $"可选 {craft.Targets.Length} 件 · 原件升阶，不占新格";
            Label(412,528,560,craft.Blocked ?? foot,body,58);
            if (craft.Blocked == null && Button(990,533,210,making ? "核对制作" : "选择装备",true))
            {
                if (making) craft.Request = Guid.NewGuid().ToString("N");
                else craft.Picking = true;
            }
        }

        string CraftNumber(ItemInstance item) => "#" + (game.P.inventory.IndexOf(item)+1);

        string CraftOccupancy(ItemInstance item)
        {
            var current = CombatBuildFactory.ActivePreset(game.P);
            string use = current.Contains(item.instanceId) ? "当前已装备" : "当前未装备";
            var others = game.P.presets.Where(p => p.id != current.id && p.Contains(item.instanceId)).Select(p => p.name);
            return use + (others.Any() ? "    另用于 " + string.Join("、",others) : "");
        }

        void CraftTargets()
        {
            if (Button(76,143,125,"返回")) { craft.Picking = false; return; }
            Label(232,143,540,craft.Name,title);
            Label(796,143,406,"当前：" + CombatBuildFactory.ActivePreset(game.P).name,small);
            Label(76,202,1120,"请按背包编号选一件。共用这件装备的所有预设都会生效。",small);
            int first = craft.TargetPage * 4;
            for (int i = first; i < Math.Min(first+4,craft.Targets.Length); i++)
            {
                var item = craft.Targets[i];
                int y = 258 + 65*(i-first);
                Label(76,y,346,$"{CraftNumber(item)}    {item.rank} 阶    强化 +{game.Service.EnhancementLevel(item)}");
                Label(426,y,566,CraftOccupancy(item),small,52);
                if (Button(1000,y,196,"选择 " + CraftNumber(item)))
                {
                    craft.Selected = item;
                    craft.Request = Guid.NewGuid().ToString("N");
                    return;
                }
            }
            if (first > 0 && Button(76,533,150,"上一页")) craft.TargetPage--;
            Label(600,534,110,$"{craft.TargetPage+1}/{(craft.Targets.Length+3)/4}");
            if (first+4 < craft.Targets.Length && Button(1046,533,150,"下一页")) craft.TargetPage++;
        }

        void CraftReview()
        {
            var target = craft.Selected;
            string number = target == null ? "" : CraftNumber(target) + "    ";
            Label(94,157,1090,"核对" + craft.Verb + "    /    " + number + craft.Name,title);
            Label(94,231,1090,craft.Requirement);
            Label(94,290,1090,"将消耗    " + string.Join("    ", craft.Costs.Select(c => c.Payment)) +
                (target == null ? $"    金币 ×{craft.Recipe.goldCost}" : ""));
            if (target != null)
            {
                Label(94,348,1090,$"强化 +{game.Service.EnhancementLevel(target)}    {CombatBuildFactory.ActivePreset(game.P).name}    " + CraftOccupancy(target));
                Label(94,406,1090,"只提升这件装备的阶数，所有使用它的预设一起生效。",small);
            }
            else Label(94,350,1090,craft.Recipe.repeatable ? "制作后占用一格背包。" : "这张图纸只能制作一次，成品占用一格背包。",small);
            if (craft.Retry) Label(94,461,1090,"上次操作未完成，可重试或取消。",small);
            if (Button(94,522,220,"取消"))
            {
                craft.Request = null;
                craft.Selected = null;
                craft.Retry = false;
                game.Sound("UiCancel");
                game.Message = "已取消" + craft.Verb;
                return;
            }
            // This is the only submit point. A failed save keeps exactly the same target and request.
            if (!Button(621,522,342,(craft.Retry ? "重试" : "确认") + craft.Verb +
                (target == null ? "" : "   " + CraftNumber(target)),true)) return;
            if (game.InRoom || game.Pending || game.P != craft.Profile ||
                (craft.Step != null && (target == null || !game.P.inventory.Contains(target) ||
                 target.itemId != craft.Step.item || target.rank != craft.Step.fromRank)))
            {
                game.Message = "目标或进度有变，请回镇后重新选择。";
                CraftOpen(craft.Index);
                return;
            }
            var result = craft.Step == null ? game.Service.Craft(craft.Recipe.id,craft.Request) :
                game.Service.Ascend(target.instanceId,craft.Step.id,craft.Request);
            game.ResultSound(result.Ok && result.Code==ProgressionCode.Ok,craft.Step==null ? "CraftSuccess":"Ascended",craft.Request);
            game.Message = result.Code == ProgressionCode.SaveFailed ? "保存失败，材料未扣除。请检查存档后重试。" :
                result.Message + (result.Ok && target != null ? "    " + number : "");
            if (result.Ok) CraftOpen(craft.Index);
            else craft.Retry = true;
        }
    }
}
