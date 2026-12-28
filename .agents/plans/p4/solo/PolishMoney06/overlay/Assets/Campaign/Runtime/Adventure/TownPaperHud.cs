using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly Color PaperInk = new Color32(57, 35, 33, 255), PaperRed = new Color32(156, 42, 33, 255),
            PaperSilk = new Color32(255, 241, 203, 255), PaperOchre = new Color32(216, 166, 97, 255),
            PaperGold = new Color32(255, 212, 124, 255), PaperTeal = new Color32(29, 81, 77, 255),
            PaperShadow = new Color32(46, 24, 32, 88), PaperCoral = new Color32(211, 74, 43, 255);
        static readonly string[] PaperTools = { "run", "map", "quest", "book", "style", "settings" };
        static readonly string[] PaperNames = { "跑步", "街区图", "任务", "冒险册", "风格", "设置" };
        GUIStyle PaperLetter, PaperParagraph;
        readonly GUIContent PaperContent = new GUIContent();

        void DrawPaperStreet()
        {
            var f = world.Nav.Lens;
            int x = 2*f.FootX, y = 2*f.FootY;
            var hero = new Rect(x-2*TownMotion.FootX, y-2*TownMotion.FootY,
                2*TownMotion.DrawWidth, 2*TownMotion.DrawHeight);
            var route = new StreetRoute(game, world);
            string direction = RouteDirections(route, false);
            var tools = new Rect(1186, 166, 76, 472);
            if (hero.Overlaps(tools)) tools.x = 18;
            var task = new Rect(0, 20, route.Manual ? 532 : 420, 94);
            task.x = 1254-task.width;
            if (hero.Overlaps(task))
            {
                // At the north edge both rolls of a wide tracking scroll can reach the hero.
                task.width = Mathf.Min(task.width, Mathf.Max(hero.xMin,1280-hero.xMax)-42);
                task.x = x >= 640 ? 26 : 1254-task.width;
            }
            var card = new Rect(tools.x < 100 ? 114 : 20, 612, 344, 88);
            if (hero.Overlaps(card)) card.y = 20;
            PaperCard(card);
            if (PaperTask(task, route, direction)) return;
            if (PaperBookmarks(tools, out var tip)) return;
            var action = new Rect();
            string near = world.Near;
            if (near != null)
            {
                string prompt = near == "south_ring" ? "去候钟埠" : game.SitePrompt(near);
                string key = RouteKey;
                int cap = Mathf.Max(44, key.Length*16+16);
                int w = Mathf.Clamp(cap+58+22*prompt.Length, 236, 560);
                int left = tools.x < 100 ? 112 : 18;
                action = new Rect(Mathf.Clamp(x-w/2, left, 1170-w), y+32, w, 56);
                if (action.yMax > 704) action.y = hero.y-76;
                if (action.Overlaps(card)) action.x = card.xMax+16;
                if (action.Overlaps(task)) action.y = task.yMax+30;
                if (PaperAction(action, key, cap, prompt)) { TouchSite(); return; }
            }
            var note = PaperNotice(card, hero, action, task);
            if (PaperPeople(f, hero, task, card, tools, tip, action, note)) SetAtlas(AtlasPage.Residents);
        }

        // Pixel strokes use the shared white texel. No generated textures or lifetime hooks.
        static void PaperFill(float x, float y, float w, float h, Color c)
        {
            if (Event.current.type == EventType.Repaint) TrialLine((int)x, (int)y, (int)w, (int)h, c);
        }

        void PaperWrite(Rect r, string value, int size, Color color, TextAnchor anchor = TextAnchor.MiddleCenter)
        {
            if (Event.current.type != EventType.Repaint) return;
            PaperLetter ??= new GUIStyle { font = font, clipping = TextClipping.Clip };
            PaperLetter.normal.textColor = color;
            PaperLetter.fontSize = size;
            PaperLetter.alignment = anchor;
            PaperContent.text = value;
            while (PaperLetter.fontSize > 16 && PaperLetter.CalcSize(PaperContent).x > r.width) --PaperLetter.fontSize;
            PaperLetter.Draw(r, PaperContent, false, false, false, false);
        }

        static void PaperRoll(float x, float y, float w)
        {
            PaperFill(x-12,y+2,w+24,10,PaperInk);
            PaperFill(x-8,y+4,w+16,4,PaperGold);
            PaperFill(x-4,y,w+8,14,PaperInk);
            PaperFill(x-2,y+2,w+4,8,new Color32(117,60,40,255));
            PaperFill(x+2,y+2,w-4,2,PaperOchre);
            PaperFill(x+6,y+2,6,10,PaperGold);
            PaperFill(x+w-12,y+2,6,10,PaperGold);
        }

        bool PaperTask(Rect r, StreetRoute target, string direction)
        {
            if (routeLastId != target.Id || routeLastSite != target.Site)
            {
                if (routeLastId != null) routeChangedUntil = Now+3;
                routeLastId = target.Id; routeLastSite = target.Site;
            }
            float x=r.x, y=r.y, w=r.width;
            float right = r.xMax - (target.Manual ? 130 : 20);
            var read = new Rect(x, y, right-x+8, r.height);
            bool over = read.Contains(Event.current.mousePosition);
            PaperFill(x+4,y+6,w,r.height,PaperShadow);
            PaperFill(x,y,w,r.height,PaperInk);
            PaperFill(x+2,y,w-4,r.height,PaperOchre);
            PaperFill(x+8,y,w-16,r.height,over ? new Color32(255,249,222,255) : PaperSilk);
            PaperFill(x+74,y+46,right-x-74,2,PaperOchre);
            string title = target.Title ?? "";
            int split = title.IndexOf(" · ", System.StringComparison.Ordinal);
            bool shortTag = split == 2;
            string tag = shortTag ? title.Substring(0,2) : "行记";
            if (shortTag) title = title.Substring(5);
            // Red silk bookmark, with two separately set characters and a swallow tail.
            PaperFill(x+20,y,44,100,PaperShadow);
            PaperFill(x+18,y,44,100,PaperRed);
            PaperFill(x+20,y,2,100,PaperCoral);
            PaperFill(x+24,y,2,98,PaperOchre);
            PaperFill(x+54,y,2,98,PaperOchre);
            for (int i=0; i<5; ++i)
            {
                PaperFill(x+18,y+100+i*2,20-i*4,2,PaperRed);
                PaperFill(x+42+i*4,y+100+i*2,20-i*4,2,PaperRed);
            }
            PaperWrite(new Rect(x+18,y+14,44,30),tag.Substring(0,1),22,PaperSilk);
            PaperWrite(new Rect(x+18,y+42,44,30),tag.Substring(1),22,PaperSilk);
            PaperRoll(x,y-8,w);
            PaperRoll(x,y+86,w);
            if (Now < routeChangedUntil) title = "更新 · " + title;
            if (target.Bounty != 0) direction = "打开委托册 · 领取印章";
            TownFrames.Text(new Rect(x+76,y+8,right-x-80,36),title,font,25,over ? PaperRed : PaperInk);
            TownFrames.Text(new Rect(x+76,y+48,right-x-78,34),direction,font,19,PaperTeal);
            if (target.Manual && TownFrames.Button(new Rect(right+4,y+19,110,56),
                game.HasJournalPin ? "取消追踪" : "停止引路",font,false,null,19))
            { world.UnmarkDoor(); game.StopTracking(); return true; }
            if (!GUI.Button(read,GUIContent.none,GUIStyle.none)) return false;
            if (target.Bounty != 0) { bountyRegion = target.Bounty-1; SetAtlas(AtlasPage.Bounty); }
            else Shortcut(4);
            return true;
        }

        void PaperCard(Rect r)
        {
            float x=r.x, y=r.y;
            var p = game.P;
            PaperFill(x+4,y+6,r.width,r.height,PaperShadow);
            PaperFill(x,y,r.width,r.height,PaperInk);
            PaperFill(x+2,y+2,r.width-4,r.height-6,PaperOchre);
            PaperFill(x+4,y+4,r.width-8,r.height-10,PaperSilk);
            PaperFill(x+4,y+4,12,r.height-8,PaperRed);
            for (int i=0;i<4;i++) PaperFill(x+2,y+12+20*i,18,4,PaperGold);
            PaperFill(x+28,y+12,60,60,PaperRed);
            PaperFill(x+30,y+14,56,56,PaperSilk);
            PaperFill(x+32,y+16,52,52,PaperRed);
            GUI.DrawTexture(new Rect(x+38,y+22,40,40),TownGlyphs.Get(p.classId == CharacterClassCatalog.Summoner ? "summon" : "sword"));
            TownFrames.Text(new Rect(x+102,y+6,104,38),"暮铃镇",font,27,PaperInk);
            TownFrames.Text(new Rect(x+204,y+8,122,34), CharacterClassCatalog.Name(p.classId)+"  Lv."+p.level,font,20,PaperRed,TextAnchor.MiddleRight);
            PaperFill(x+102,y+44,224,2,PaperOchre);
            GUI.DrawTexture(new Rect(x+102,y+52,20,20),TownGlyphs.Get("coin"));
            TownFrames.Text(new Rect(x+128,y+46,96,30),GoldText.Short(p.gold),font,20,PaperInk);
            string progress = game.Ended ? "旅程完成" : $"首胜 {p.encounterCounter}/{game.RoomCount}";
            TownFrames.Text(new Rect(x+224,y+46,102,30),progress,font,19,PaperTeal,TextAnchor.MiddleRight);
        }

        bool PaperBookmarks(Rect r, out Rect tip)
        {
            tip = new Rect();
            float x = r.x;
            int hover = -1;
            string book = HubMailLabel("冒险册");
            bool mail = book != "冒险册";
            // Two continuous cords carry all six wooden tags.
            for (int n=0;n<2;n++)
            {
                float cord = x+14+n*42;
                PaperFill(cord,116,6,522,PaperInk);
                PaperFill(cord+2,116,2,522,PaperGold);
            }
            for (int i=0;i<6;i++)
            {
                float y = r.y+i*80;
                var b = new Rect(x,y,76,72);
                bool over = b.Contains(Event.current.mousePosition);
                bool running = i==0 && world.Running;
                if (over) hover=i;
                if (TownFrames.Button(b,"",font,over))
                {
                    switch (i)
                    {
                        case 0: world.Running = !world.Running; break;
                        case 1: Shortcut(5); break;
                        case 2: Shortcut(4); break;
                        case 3: SetAtlas(AtlasPage.Guide); break;
                        case 4: SetAtlas(TownStylePage); break;
                        case 5: OpenPreferences(); break;
                    }
                    return true;
                }
                GUI.DrawTexture(new Rect(x+18,y+4,40,40),TownGlyphs.Get(running ? "walk" : PaperTools[i]));
                PaperWrite(new Rect(x+6,y+41,64,24),running ? "步行" : PaperNames[i],18,over ? PaperRed : PaperInk);
                if (i==3 && mail) GUI.DrawTexture(new Rect(x-16,y-6,40,40),TownGlyphs.Get("mail"));
            }
            if (hover<0) return false;
            var roster = AtlasShortcut(InputKey.F2);
            string hint = hover switch {
                0 => (world.Running ? "改为步行" : "改为跑步")+"    "+Key(MoveLeft)+Key(MoveUp)+Key(MoveDown)+Key(MoveRight)+" 移动",
                1 => "街区图 · 查看引路金线", 2 => "任务手记 · 选择追踪目标",
                3 => (mail ? book.Replace("冒险册", "待领邮件")+"    " : "") + (roster == InputKey.None ? "冒险册 · 角色名册" : roster+" 角色名册"),
                4 => "切换城镇风格", _ => Key(Pause)+" 菜单    "+Key(QuickSave)+" 保存    设置与改键"
            };
            int w = Mathf.Clamp(hint.Length*19+36,166,540);
            tip = new Rect(x<100 ? x+92 : x-w-16, r.y+80*hover+14,w,44);
            PaperFill(tip.x,tip.y,w,44,PaperInk);
            PaperWrite(tip,hint,18,PaperSilk);
            return false;
        }

        bool PaperAction(Rect r, string key, int cap, string text)
        {
            float x=r.x, y=r.y, w=r.width;
            bool hot = r.Contains(Event.current.mousePosition);
            PaperFill(x+6,y+6,w-6,54,PaperShadow);
            PaperFill(x+4,y,w-8,56,PaperInk);
            PaperFill(x,y+4,w,48,PaperInk);
            PaperFill(x+4,y+2,w-8,52,PaperGold);
            PaperFill(x+6,y+4,w-12,48,hot ? PaperCoral : PaperRed);
            PaperFill(x+14,y+10,cap,36,PaperSilk);
            PaperWrite(new Rect(x+14,y+10,cap,36),key,21,PaperRed);
            PaperWrite(new Rect(x+cap+22,y,w-cap-40,56),text,22,PaperSilk);
            return GUI.Button(r,GUIContent.none,GUIStyle.none);
        }

        Rect PaperNotice(Rect card, Rect hero, Rect action, Rect task)
        {
            string text = GateAdvice();
            if (text != journalNotice) { journalNotice = text; journalUntil = Now+Mathf.Max(5,(text?.Length ?? 0)/7f); }
            if (string.IsNullOrWhiteSpace(text) || Now >= journalUntil) return new Rect();
            bool guard = text.StartsWith("青棠：", System.StringComparison.Ordinal);
            int pad = guard ? 84 : 24;
            PaperParagraph ??= new GUIStyle { font=font, fontSize=19, wordWrap=true,
                alignment=TextAnchor.MiddleLeft, normal = { textColor=PaperSilk } };
            PaperContent.text = text;
            int w = text.Length>48 ? 550 : guard ? 418 : 344;
            float h = Mathf.Max(guard ? 84 : 56,Mathf.Ceil(PaperParagraph.CalcHeight(PaperContent,w-pad-16))+22);
            var box = new Rect(card.x,card.y>300 ? card.y-h-10 : card.yMax+10,w,h);
            if (box.Overlaps(hero) || box.Overlaps(action))
            {
                box.y = card.y>300 ? 16 : 698-h;
                if (box.Overlaps(hero) || box.Overlaps(action) || box.Overlaps(task))
                    box.position = new Vector2(card.xMax+16,698-h);
            }
            PaperFill(box.x+4,box.y+4,w,h,PaperShadow);
            PaperFill(box.x,box.y,w,h,PaperInk);
            PaperFill(box.x+4,box.y+4,4,h-8,PaperCoral);
            if (guard) GUI.DrawTexture(new Rect(box.x+12,box.center.y-32,64,64),ResidentStreet.Art(5,true),ScaleMode.ScaleToFit);
            GUI.Label(new Rect(box.x+pad,box.y+8,w-pad-16,h-16),PaperContent,PaperParagraph);
            return box;
        }

        bool PaperPeople(TownWalkV02.Window f, Rect hero, Rect task, Rect card, Rect tools, Rect tip, Rect action, Rect note)
        {
            if (!game.Walking || world.Panel != 0 || controls.Paused) return false;
            bool Covered(Rect a) => a.Overlaps(task) || a.Overlaps(card) || a.Overlaps(tools) ||
                a.Overlaps(tip) || a.Overlaps(action) || a.Overlaps(note);
            var mouse = Event.current.mousePosition;
            bool blocked = Covered(new Rect(mouse.x,mouse.y,1,1));
            for (int i=0;i<ResidentStories.People.Length;i++)
            {
                var figure = ResidentStreet.Footprint(f,i);
                var hit = new Rect(figure.x+20,figure.y+18,88,98);
                if (hit.xMax<=0 || hit.x>=1280 || hit.yMax<=0 || hit.y>=720) continue;
                var tag = new Rect(Mathf.Clamp(figure.center.x-44,4,1188),figure.y-30,88,32);
                if (tag.y>=2 && !Covered(tag) && !tag.Overlaps(hero))
                {
                    hit.yMin = tag.y;
                    bool hot = !blocked && hit.Contains(mouse);
                    PaperFill(tag.x,tag.y+2,88,28,PaperInk);
                    PaperFill(tag.x+2,tag.y,84,32,PaperInk);
                    PaperFill(tag.x+4,tag.y+4,4,24,PaperCoral);
                    PaperFill(tag.x+40,tag.y+32,8,2,PaperInk);
                    PaperFill(tag.x+42,tag.y+34,4,2,PaperInk);
                    PaperWrite(tag,hot ? "交谈" : ResidentStories.People[i].name,19,hot ? PaperGold : PaperSilk);
                }
                if (GUI.Button(blocked ? new Rect() : hit,GUIContent.none,GUIStyle.none))
                { VisitResident(i); return true; }
            }
            return false;
        }
    }
}
