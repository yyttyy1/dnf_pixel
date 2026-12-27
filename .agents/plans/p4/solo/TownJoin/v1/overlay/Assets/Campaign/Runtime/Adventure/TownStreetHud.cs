using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly string[] streetTools = { "style", "run", "map", "quest", "book", "settings" };
        static readonly string[] streetNames = { "换景", "跑步", "地图", "任务", "冒险册", "设置" };
        static readonly Color streetTeal = new Color32(147, 232, 208, 255);
        static readonly Color streetInk = new Color32(18, 34, 48, 255);
        GUIStyle streetBody;
        readonly GUIContent streetContent = new GUIContent();

        void DrawTownStreet()
        {
            var f = world.Nav.Lens;
            var hero = new Rect(2*f.FootX - TownMotion.FootX*2, 2*f.FootY - TownMotion.FootY*2,
                TownMotion.DrawWidth*2, TownMotion.DrawHeight*2);
            // RouteDirections owns path refresh and the world-space trail. Paint it below the HUD.
            var target = new StreetRoute(game, world);
            string direction = RouteDirections(target, false);
            var card = new Rect(18, 16, 314, 84);
            if (hero.Overlaps(card)) card.y = hero.yMax + 14;
            StreetIdentity(card);
            var tools = new Rect(872, 16, 390, 86);
            if (hero.Overlaps(tools)) tools.y = hero.yMax + 14;
            if (StreetTools(tools, out var tip)) return;

            var task = new Rect(18, 618, target.Manual ? 464 : 388, 84);
            if (hero.Overlaps(task)) task.x = 1262 - task.width;
            if (StreetTask(task, target, direction)) return;
            var note = StreetNotice(task, hero);
            var action = new Rect();
            string near = world.Near;
            if (near != null)
            {
                string prompt = near == "south_ring" ? "去候钟埠" : game.SitePrompt(near);
                string key = RouteKey;
                int keyWidth = Mathf.Max(48, 18 + 16 * key.Length);
                int width = Mathf.Clamp(keyWidth + 40 + prompt.Length * 22, 212, 480);
                float x = Mathf.Clamp(640 - width/2, task.x < 640 ? task.xMax + 16 : 18,
                    task.x > 640 ? task.x - width - 16 : 1262 - width);
                action = new Rect(x, 630, width, 60);
                if (hero.Overlaps(action)) action.y = hero.yMin - 76;
                if (TownFrames.Button(action, "", font, true)) { TouchSite(); return; }
                var keycap = new Rect(action.x + 12, action.y + 12, keyWidth, 36);
                StreetTag(keycap, key, Gold);
                TownFrames.Text(new Rect(keycap.xMax + 6, action.y, width - keyWidth - 28, 60),
                    prompt, font, 22, Ivory, TextAnchor.MiddleCenter);
            }
            if (StreetPeople(f, hero, card, tools, task, note, action, tip)) SetAtlas(AtlasPage.Residents);
        }

        void StreetIdentity(Rect r)
        {
            TownFrames.Plate(r, true);
            var p = game.P;
            float x = r.x, y = r.y;
            GUI.DrawTexture(new Rect(x+12, y+12, 60, 60),
                TownGlyphs.Get(p.classId == CharacterClassCatalog.Summoner ? "summon" : "sword"));
            TownFrames.Text(new Rect(x+80,y+9,94,34), "暮铃镇", font, 27, Gold);
            TownFrames.Text(new Rect(x+176,y+10,120,32), CharacterClassCatalog.Name(p.classId) + "  Lv." + p.level,
                font, 20, Ivory, TextAnchor.MiddleRight);
            GUI.DrawTexture(new Rect(x+80,y+50,20,20), TownGlyphs.Get("coin"));
            TownFrames.Text(new Rect(x+104,y+44,94,30), p.gold.ToString(), font, 20, Gold);
            string progress = game.Ended ? "旅程完成" : $"首胜 {p.encounterCounter}/{game.RoomCount}";
            TownFrames.Text(new Rect(x+198,y+44,98,30), progress, font, 19, streetTeal, TextAnchor.MiddleRight);
        }

        bool StreetTools(Rect r, out Rect tip)
        {
            tip = new Rect();
            int hover = -1;
            int mail = MarketMailBox.Pending(game.P);
            for (int i = 0; i < streetTools.Length; ++i)
            {
                var b = new Rect(r.x + 66*i, r.y, 58, 58);
                bool walk = i == 1 && world.Running;
                var text = new Rect(b.x-2, b.yMax, 62, 28);
                if (b.Contains(Event.current.mousePosition) || text.Contains(Event.current.mousePosition)) hover = i;
                if (TownFrames.Button(b, "", font, false, TownGlyphs.Get(walk ? "walk" : streetTools[i])) ||
                    GUI.Button(text, GUIContent.none, GUIStyle.none))
                {
                    switch (i)
                    {
                        case 0: SetAtlas(TownStylePage); break;
                        case 1: world.Running = !world.Running; break;
                        case 2: Shortcut(5); break;
                        case 3: Shortcut(4); break;
                        case 4: SetAtlas(AtlasPage.Guide); break;
                        case 5: OpenPreferences(); break;
                    }
                    return true;
                }
                if (i == 4 && mail > 0) GUI.DrawTexture(new Rect(b.x+32,b.y-8,40,40), TownGlyphs.Get("mail"));
                StreetTag(text, walk ? "步行" : streetNames[i], hover == i ? Gold : Ivory);
            }
            if (hover < 0) return false;
            var roster = AtlasShortcut(InputKey.F2);
            string help = hover switch {
                0 => "切换城镇风格",
                1 => (world.Running ? "改为步行" : "改为跑步") + "    " + Key(MoveLeft)+Key(MoveUp)+Key(MoveDown)+Key(MoveRight) + " 移动",
                2 => "街区图 · 查看引路金线",
                3 => "冒险手记 · 选择追踪目标",
                4 => (mail > 0 ? "待领邮件 " + mail + "    " : "") + (roster == InputKey.None ? "冒险册 · 角色名册" : roster + " 角色名册"),
                _ => Key(Pause)+" 菜单    "+Key(QuickSave)+" 保存    设置与改键"
            };
            float w = Mathf.Clamp(help.Length * 20 + 36, 182, 494);
            tip = new Rect(Mathf.Min(1262-w, r.x + 66*hover + 30 - w/2), r.yMax+6, w, 48);
            TownFrames.Plate(tip);
            TownFrames.Text(new Rect(tip.x+12,tip.y,w-24,48), help, font, 19, Ivory, TextAnchor.MiddleCenter);
            return false;
        }

        bool StreetTask(Rect r, StreetRoute target, string direction)
        {
            if (routeLastId != target.Id || routeLastSite != target.Site)
            {
                if (routeLastId != null) routeChangedUntil = Now + 3;
                routeLastId = target.Id; routeLastSite = target.Site;
            }
            TownFrames.Plate(r, true);
            float right = r.xMax - (target.Manual ? 124 : 16);
            if (target.Manual && TownFrames.Button(new Rect(right+6,r.y+16,104,52),
                game.HasJournalPin ? "取消追踪" : "停止引路", font, false, null, 19))
            {
                world.UnmarkDoor(); game.StopTracking(); return true;
            }
            if (GUI.Button(new Rect(r.x,r.y,right-r.x,r.height), GUIContent.none, GUIStyle.none))
            {
                if (target.Bounty != 0) { bountyRegion = target.Bounty-1; SetAtlas(AtlasPage.Bounty); }
                else Shortcut(4);
                return true;
            }
            GUI.DrawTexture(new Rect(r.x+14,r.y+22,40,40), TownGlyphs.Get("pin"));
            var row = new Rect(r.x+62,r.y+8,right-r.x-62,34);
            TownFrames.Text(row, (Now < routeChangedUntil ? "更新 · " : "") + target.Title, font, 22, Gold);
            row.y += 32;
            if (target.Bounty != 0) direction = "点击打开委托册 · 领取印章";
            else if (target.Site == world.Near && !string.IsNullOrEmpty(target.Arrival))
                direction = "已到" + System.Array.Find(mapSites, s => s.id == target.Site).name + " · " + target.Arrival;
            TownFrames.Text(row, direction, font, 19, streetTeal);
            return false;
        }

        Rect StreetNotice(Rect task, Rect hero)
        {
            string text = GateAdvice();
            if (text != journalNotice) { journalNotice = text; journalUntil = Now + Mathf.Max(5, (text?.Length ?? 0)/7f); }
            if (string.IsNullOrWhiteSpace(text) || Now >= journalUntil) return new Rect();
            bool guard = text.StartsWith("青棠：", System.StringComparison.Ordinal);
            if (guard) text = text.Substring(3);
            float pad = guard ? 82 : 18;
            streetBody ??= new GUIStyle { font = font, fontSize = 19, wordWrap = true,
                alignment = TextAnchor.MiddleLeft, normal = { textColor = Ivory } };
            streetContent.text = text;
            float width = text.Length > 56 ? 478 : task.width;
            float h = Mathf.Max(guard ? 86 : 54, Mathf.Ceil(streetBody.CalcHeight(streetContent, width-pad-18)) + 26);
            var area = new Rect(task.x < 640 ? 18 : 1262-width, task.y - h - 8, width, h);
            if (area.Overlaps(hero)) area.x = 1280-area.xMax;
            TownFrames.Plate(area);
            if (guard)
            {
                var face = ResidentStreet.Art(5,true);
                var portrait = new Rect(area.x+12,area.center.y-32,64,64);
                if (face) GUI.DrawTexture(portrait, face, ScaleMode.ScaleToFit);
                else TownFrames.Text(portrait, "青棠", font, 19, Gold, TextAnchor.MiddleCenter);
            }
            GUI.Label(new Rect(area.x+pad,area.y+10,width-pad-18,h-20),streetContent,streetBody);
            return area;
        }

        void StreetTag(Rect r, string text, Color color)
        {
            if (Event.current.type != EventType.Repaint) return;
            int x=(int)r.x, y=(int)r.y, w=(int)r.width, h=(int)r.height;
            TrialLine(x+4,y,w-8,h,streetInk);
            TrialLine(x,y+4,w,h-8,streetInk);
            TrialLine(x+2,y+2,w-4,h-4,streetInk);
            TrialLine(x+8,y+h-2,w-16,2,new Color32(96,161,154,255));
            TownFrames.Text(r,text,font,19,color,TextAnchor.MiddleCenter);
        }

        bool StreetPeople(TownWalkV02.Window f, Rect hero, Rect card, Rect tools, Rect task, Rect notice, Rect action, Rect tip)
        {
            if (!game.Walking || world.Panel != 0 || controls.Paused) return false;
            bool Covered(Rect a) => a.Overlaps(card) || a.Overlaps(tools) || a.Overlaps(task) ||
                a.Overlaps(notice) || a.Overlaps(action) || a.Overlaps(tip);
            var mouse = Event.current.mousePosition;
            bool blocked = Covered(new Rect(mouse.x,mouse.y,1,1));
            for (int i = 0; i < ResidentStories.People.Length; ++i)
            {
                var figure = ResidentStreet.Footprint(f,i);
                var hit = new Rect(figure.x+20,figure.y+18,88,98);
                if (hit.xMax <= 0 || hit.x >= 1280 || hit.yMax <= 0 || hit.y >= 720) continue;
                var tag = new Rect(Mathf.Clamp(figure.center.x-44,4,1188),figure.y-34,88,32);
                if (tag.y >= 2 && !Covered(tag) && !tag.Overlaps(hero))
                {
                    hit = Rect.MinMaxRect(tag.x,tag.y,tag.xMax,hit.yMax);
                    bool over = !blocked && hit.Contains(mouse);
                    StreetTag(tag,over ? "交谈" : ResidentStories.People[i].name,over ? Gold : streetTeal);
                    if (Event.current.type == EventType.Repaint)
                    {
                        int x=(int)tag.x, y=(int)tag.y;
                        TrialLine(x+2,y+10,2,12,Gold);
                        TrialLine(x+84,y+10,2,12,Gold);
                        TrialLine(x+38,y+30,12,4,streetInk);
                        TrialLine(x+40,y+34,8,2,streetInk);
                        TrialLine(x+42,y+36,4,2,streetInk);
                        TrialLine(x+42,y+32,4,2,Gold);
                    }
                }
                if (GUI.Button(blocked ? new Rect() : hit, GUIContent.none, GUIStyle.none))
                { VisitResident(i); return true; }
            }
            return false;
        }
    }
}
