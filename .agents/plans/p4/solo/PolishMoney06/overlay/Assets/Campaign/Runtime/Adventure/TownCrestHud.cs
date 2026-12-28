using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly string[] CrestIcons = { "style", "run", "map", "quest", "book", "settings" };
        static readonly string[] CrestNames = { "换景", "跑步", "地图", "任务", "冒险册", "设置" };
        static readonly Color CrestSilver = new Color32(221, 230, 242, 255);
        static readonly Color CrestRose = new Color32(255, 151, 139, 255);
        static readonly Color CrestInk = new Color32(18, 17, 28, 250);
        static readonly Color CrestRed = new Color32(197, 38, 62, 255);
        Texture2D CrestShield;
        GUIStyle CrestBody;
        readonly GUIContent CrestMessage = new GUIContent();

        void DisposeCrest()
        {
            if (CrestShield) Destroy(CrestShield);
            CrestShield = null;
        }

        // 60 x 58 sprite. Layered steel rim, a folded red field and a faceted keystone.
        Texture2D CrestArms()
        {
            if (CrestShield) return CrestShield;
            const int w = 60, h = 58;
            var pixels = new Color32[w*h];
            for (int y = 0; y < h; ++y)
            for (int x = 0; x < w; ++x)
            {
                int u = x < 30 ? 29-x : x-30;
                int top = 2 + Mathf.Min(7,u/2) - Mathf.Max(0,u-18)/3;
                int d = Mathf.Min(y-top, Mathf.Min(24-u-Mathf.Max(0,y-21)/6, 56-y-u*2/3-Mathf.Max(0,u-10)/2));
                bool light = x < 30 || y < 15;
                int rgb = 0;
                for (int i = 0; i < 3; i++)
                {
                    int wing = y-12-8*i+(u-19)/2;
                    if (u >= 18 && u <= 29-i*2 && wing >= 0 && wing < 12 && u+wing/2 <= 29-i*2)
                        rgb = wing == 0 || wing > 9 || u+wing/2 == 29-i*2 ? 0x140f20 : wing < 3 ? 0xf8f7ed :
                            wing < 5 ? 0x9fb3cb : wing < 7 ? 0x677891 : 0x34364d;
                }
                if (d >= 0)
                {
                    rgb = d switch {
                        0 => 0x100e1e, 1 => light ? 0xfffcee : 0x94a2bc,
                        2 => light ? 0xbdccdc : 0x66768d, 3 => 0x393a52, 4 => 0x181422,
                        5 => light ? 0xff8c78 : 0xa52e43, 6 => 0x640e28,
                        _ => y > 40 ? 0x681330 : u < 4 ? 0x9b1734 : u < 10 ? 0xb31e3b : 0x87112c
                    };
                    if (d >= 7 && (y+u/2 == 17 || y-u/2 == 33)) rgb = 0xe93c4d;
                    if (d >= 7 && y > 36 && u + y < 47) rgb = x < 30 ? 0xe3414f : 0xb91a39;
                    if (d == 2 && (y == 19 || y == 35)) rgb = 0xfff4d4;
                }
                int gem = u*3 + Mathf.Abs(y-8)*2;
                if (gem <= 16) rgb = gem >= 14 ? 0x140f20 : gem >= 11 ? (light ? 0xf9f6e0 : 0x70849a) :
                    gem >= 9 ? 0x59112a : y < 8 ? 0xffbec1 : x < 30 ? 0xff4956 : 0xbd0a2f;
                if (rgb != 0) pixels[(h-y-1)*w+x] = new Color32((byte)(rgb>>16), (byte)(rgb>>8), (byte)rgb, 255);
            }
            CrestShield = new Texture2D(w,h,TextureFormat.RGBA32,false) {
                name = "Town/Crimson crest", hideFlags = HideFlags.HideAndDontSave,
                filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
            };
            CrestShield.SetPixels32(pixels);
            CrestShield.Apply(false,true);
            return CrestShield;
        }

        void CrestText(Rect r, string value, int size, Color tint, TextAnchor anchor = TextAnchor.MiddleLeft) =>
            TownFrames.Text(r, value, font, size, tint, anchor);

        void CrestIdentity(int y)
        {
            if (Event.current.type != EventType.Repaint) return;
            var p = game.P;
            int xp = game.Service.Catalog.Level(p.level).expToNext;
            TownFrames.Plate(new Rect(70,y,326,88),true);
            GUI.DrawTexture(new Rect(10,y-20,120,116),CrestArms());
            GUI.DrawTexture(new Rect(50,y+10,40,40),TownGlyphs.Get(p.classId == CharacterClassCatalog.Summoner ? "summon" : "sword"));
            CrestText(new Rect(128,y+5,150,34),CharacterClassCatalog.Name(p.classId)+"  Lv."+p.level,22,Ivory);
            GUI.DrawTexture(new Rect(278,y+12,20,20),TownGlyphs.Get("coin"));
            CrestText(new Rect(301,y+6,80,32),GoldText.Short(p.gold),20,Gold);
            CrestText(new Rect(128,y+38,146,28),xp == 0 ? "经验  已满级" : $"经验  {p.experience}/{xp}",18,CrestSilver);
            CrestText(new Rect(274,y+38,106,28),game.Ended ? "旅程完成" : $"首胜 {p.encounterCounter}/{game.RoomCount}",18,CrestRose,TextAnchor.MiddleRight);
            TrialLine(128,y+68,252,10,CrestInk);
            TrialLine(130,y+70,248,6,new Color32(74,73,90,255));
            int fill = xp == 0 ? 248 : 248*p.experience/xp;
            if (fill > 0) { TrialLine(130,y+70,fill,6,Gold); TrialLine(130,y+70,fill,2,Ivory); }
        }

        bool CrestKeys(int y, out string tip)
        {
            int mail = MarketMailBox.Pending(game.P);
            tip = null;
            for (int i=0; i<CrestIcons.Length; i++)
            {
                int x = 418+76*i;
                var key = new Rect(x,y,70,88);
                bool over = key.Contains(Event.current.mousePosition);
                bool walk = i==1 && world.Running;
                if (TownFrames.Button(key,"",font,over || (mail>0 && i==4)))
                {
                    switch (i)
                    {
                        case 0: SetAtlas(TownStylePage); break;
                        case 1: world.Running=!world.Running; break;
                        case 2: Shortcut(5); break;
                        case 3: Shortcut(4); break;
                        case 4: SetAtlas(AtlasPage.Guide); break;
                        case 5: OpenPreferences(); break;
                    }
                    return true;
                }
                if (over) tip = i switch {
                    0 => "城镇风格  ·  更换街景和界面",
                    1 => Key(MoveLeft)+Key(MoveUp)+Key(MoveDown)+Key(MoveRight)+(walk ? " 移动  ·  切换步行" : " 移动  ·  切换跑步"),
                    2 => "街区图  ·  查看引路金线",
                    3 => "冒险手记  ·  选择追踪目标",
                    4 => mail > 0 ? "冒险册  ·  待领邮件 "+mail : AtlasShortcutHint(),
                    _ => Key(Pause)+" 菜单   "+Key(QuickSave)+" 保存   设置与改键"
                };
                int top = y+(over && GUIUtility.hotControl != 0 ? 2 : 0);
                GUI.DrawTexture(new Rect(x+14,top+8,40,40),TownGlyphs.Get(walk ? "walk" : CrestIcons[i]));
                if (mail>0 && i==4) GUI.DrawTexture(new Rect(x+36,top-6,40,40),TownGlyphs.Get("mail"));
                CrestText(new Rect(x+4,top+46,62,31),walk ? "步行" : CrestNames[i],19,over ? Gold : Ivory,TextAnchor.MiddleCenter);
                TrialLine(x+20,top+78,30,2,over ? Gold : CrestRed);
            }
            return false;
        }

        bool CrestQuest(Rect r, StreetRoute target, string directions)
        {
            if (routeLastId != target.Id || routeLastSite != target.Site)
            {
                if (routeLastId != null) routeChangedUntil = Now+3;
                routeLastId = target.Id; routeLastSite = target.Site;
            }
            float w = r.width-(target.Manual ? 126 : 16);
            var region = new Rect(r.x,r.y,w,r.height);
            bool hover = region.Contains(Event.current.mousePosition);
            TownFrames.Plate(r,hover);
            if (target.Manual && TownFrames.Button(new Rect(r.x+w+6,r.y+16,106,52),
                game.HasJournalPin ? "取消追踪" : "停止引路",font,false,null,19))
            { world.UnmarkDoor(); game.StopTracking(); return true; }
            if (GUI.Button(region,GUIContent.none,GUIStyle.none))
            {
                if (target.Bounty != 0) { bountyRegion=target.Bounty-1; SetAtlas(AtlasPage.Bounty); }
                else Shortcut(4);
                return true;
            }
            int x = (int)r.x+12, y = (int)r.y;
            TrialLine(x,y+4,44,66,CrestInk);
            TrialLine(x+2,y+4,40,64,CrestRed);
            TrialLine(x+6,y+4,32,64,new Color32(142,21,49,255));
            for (int i=0; i<8; i++) TrialLine(x+i*2,y+68+i*2,44-i*4,2,i==7 ? CrestInk : CrestRed);
            GUI.DrawTexture(new Rect(x+2,y+18,40,40),TownGlyphs.Get("pin"));
            string heading = (Now<routeChangedUntil ? "更新 · " : "")+target.Title;
            bool town = heading.Length <= 14;
            if (town) CrestText(new Rect(x+w-92,y+8,80,32),"暮铃镇",18,CrestRose,TextAnchor.MiddleRight);
            CrestText(new Rect(x+56,y+8,w-(town ? 154 : 68),32),heading,23,hover ? Gold : Ivory);
            if (target.Bounty != 0) directions = "点击打开委托册 · 领取印章";
            CrestText(new Rect(x+56,y+40,w-68,34),directions,19,Gold);
            return false;
        }

        bool CrestAction(int y, string tip)
        {
            var area = new Rect(890,y,372,88);
            if (world.Near != null)
            {
                if (TownFrames.Button(area,"",font,true)) { TouchSite(); return true; }
                if (tip == null)
                {
                    string prompt = world.Near == "south_ring" ? "去候钟埠" : game.SitePrompt(world.Near);
                    int width = Mathf.Clamp(RouteKey.Length*15+20,56,112);
                    TownFrames.Plate(new Rect(906,y+20,width,48));
                    CrestText(new Rect(912,y+20,width-12,48),RouteKey,24,Gold,TextAnchor.MiddleCenter);
                    CrestText(new Rect(916+width,y+10,330-width,68),prompt,24,Ivory,TextAnchor.MiddleCenter);
                    return false;
                }
            }
            TownFrames.Plate(area);
            string moves = Key(MoveLeft)+Key(MoveUp)+Key(MoveDown)+Key(MoveRight)+" 移动   "+Key(Pause)+" 菜单   "+Key(QuickSave)+" 保存";
            CrestText(new Rect(904,y+8,344,34),tip == null ? moves : "暮铃镇  ·  快捷操作",19,Gold,TextAnchor.MiddleCenter);
            CrestText(new Rect(904,y+42,344,34),tip ?? AtlasShortcutHint(),19,CrestSilver,TextAnchor.MiddleCenter);
            return false;
        }

        Rect CrestNotice(Rect hero, int dockY)
        {
            string text = GateAdvice();
            if (text != journalNotice) { journalNotice = text; journalUntil = Now+Mathf.Max(5,(text?.Length ?? 0)/7f); }
            if (string.IsNullOrWhiteSpace(text) || Now >= journalUntil) return default;
            CrestBody ??= new GUIStyle { font = font, fontSize = 19, wordWrap = true, richText = false,
                alignment = TextAnchor.MiddleLeft, normal = { textColor = Ivory } };
            CrestMessage.text = text;
            float width = Mathf.Clamp(text.Length*20+76,250,500);
            float height = Mathf.Max(56,Mathf.Ceil(CrestBody.CalcHeight(CrestMessage,width-76))+22);
            var r = new Rect(640-width/2,dockY>300 ? dockY-height-10 : 148,width,height);
            if (r.Overlaps(hero))
            {
                r.x = hero.center.x < 640 ? 1262-width : 18;
                if (r.x < 24 && dockY>300) r.y -= 16;
            }
            TownFrames.Plate(r);
            GUI.DrawTexture(new Rect(r.x+12,r.center.y-20,40,40),TownGlyphs.Get("bell"));
            GUI.Label(new Rect(r.x+58,r.y+8,width-76,height-16),CrestMessage,CrestBody);
            return r;
        }

        void CrestPeople(TownWalkV02.Window f, Rect hero, Rect quest, Rect dock, Rect note)
        {
            if (!game.Walking || world.Panel != 0 || controls.Paused) return;
            bool Block(Rect rect) => rect.Overlaps(quest) || rect.Overlaps(dock) || rect.Overlaps(note);
            var pointer = Event.current.mousePosition;
            bool blocked = Block(new Rect(pointer.x,pointer.y,1,1));
            for (int i = 0; i < ResidentStories.People.Length; ++i)
            {
                var sprite = ResidentStreet.Footprint(f,i);
                var hit = new Rect(sprite.x+20,sprite.y+18,88,98);
                if (hit.xMax <= 0 || hit.x >= 1280 || hit.yMax <= 0 || hit.y >= 720) continue;
                int x = Mathf.Clamp((int)sprite.center.x-44,4,1188), y = (int)sprite.y-32;
                var tag = new Rect(x,y,88,32);
                if (y >= 2 && !Block(tag) && !tag.Overlaps(hero))
                {
                    hit.yMin = y;
                    bool over = !blocked && hit.Contains(pointer);
                    TrialLine(x+4,y,80,32,CrestInk);
                    TrialLine(x,y+4,88,24,CrestInk);
                    TrialLine(x+6,y+30,76,2,over ? Gold : CrestRed);
                    CrestText(tag,over ? "交谈" : ResidentStories.People[i].name,19,over ? Gold : CrestSilver,TextAnchor.MiddleCenter);
                }
                if (GUI.Button(blocked ? default : hit,GUIContent.none,GUIStyle.none))
                { VisitResident(i); SetAtlas(AtlasPage.Residents); return; }
            }
        }

        void DrawCrestStreet()
        {
            var f = world.Nav.Lens;
            var hero = new Rect(2*f.FootX-TownMotion.FootX*2,2*f.FootY-TownMotion.FootY*2,
                TownMotion.DrawWidth*2,TownMotion.DrawHeight*2);
            var target = new StreetRoute(game,world);
            string directions = RouteDirections(target,false);
            int dockY = hero.yMax >= 590 ? 34 : 614;
            var dock = new Rect(10,dockY-20,1252,116);
            var quest = new Rect(18,dockY>300 ? 16 : 618,target.Manual ? 504 : 458,84);
            if (hero.Overlaps(quest)) quest.x = 1262-quest.width;
            if (CrestQuest(quest,target,directions)) return;
            CrestIdentity(dockY);
            if (CrestKeys(dockY,out var tip) || CrestAction(dockY,tip)) return;
            var note = CrestNotice(hero,dockY);
            CrestPeople(f,hero,quest,dock,note);
        }
    }
}
