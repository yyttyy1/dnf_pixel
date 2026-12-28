using System;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        int guideMode, guideChapter, guideOption, guideFrame = -2;
        string guideSite, guideDestination;
        bool guideBridge, guideChoosingSite;
        double guideX, guideY;
        byte[] guideMask;
        GuidePath guidePath;
        Texture2D guideMap;
        GUIStyle guideText, guideTip, guideTitle;
        JourneyTips Tactics => new JourneyTips(game.P.classId, keys.Profile);

        void DrawGuide(Rect area)
        {
            if (guideText == null)
            {
                guideTitle = Style(23, Gold);
                guideText = Style(18, Ivory);
                guideTip = Style(17, Jade);
            }
            int frame = Time.frameCount;
            if (guideFrame + 1 < frame)
            {
                guideSite = null;
                guideChoosingSite = false;
                guideOption = guideMode = guideChapter = 0;
                while (guideChapter < 4 && GuideFinished(guideChapter)) guideChapter++;
            }
            guideFrame = frame;
            Label(14, 0, 352, $"远行指南    Lv.{game.P.level}   ·   首胜 {game.P.encounterCounter}/{game.RoomCount}", guideTitle, 48);
            if (GuideButton(373, 4, 158, "任务与找路", guideMode == 0)) guideMode = 0;
            if (GuideButton(543, 4, 158, "四章与试炼", guideMode == 1)) guideMode = 1;
            if (GuideButton(713, 4, 174, "操作与备战", guideMode == 2)) guideMode = 2;
            if (guideMode == 0) GuideRoutes();
            else if (guideMode == 1) GuideJourney();
            else GuideKeys();
        }

        bool GuideButton(int x, int y, int width, string text, bool selected = false, int height = 39)
        {
            var rect = new Rect(x,y,width,height);
            if (height >= 48) return TownFrames.Button(rect,text,font,selected,null,18);
            bool hit = TownFrames.Button(rect,"",font,selected);
            // Keep the tight CJK captions above the lower bevel on the miniature map.
            var label = new Rect(x+8,y-3,width-16,height);
            if (GUI.enabled && GUIUtility.hotControl != 0 && rect.Contains(Event.current.mousePosition)) label.y += 2;
            TownFrames.Text(label,text,font,18,selected ? Gold : Ivory,TextAnchor.MiddleCenter);
            return hit;
        }

        void GuideRoutes()
        {
            Panel(6, 52, 464, 394);
            Panel(480, 52, 414, 394);
            int count = game.Options.Count;
            if (guideOption >= count) guideOption = 0;
            if (GuideButton(494, 65, 143, game.Ended ? "回看终局" : "当前主线", guideSite == null && guideOption == 0))
            { guideChoosingSite = false; guideSite = null; guideOption = 0; }
            if (count > 1)
            {
                if (GuideButton(650, 65, 66, "上项")) { guideChoosingSite = false; guideSite = null; guideOption = (guideOption + count - 1) % count; }
                Label(731, 65, 70, $"{guideOption + 1} / {count}", guideText, 39);
                if (GuideButton(811, 65, 67, "下项")) { guideChoosingSite = false; guideSite = null; guideOption = (guideOption + 1) % count; }
            }
            string id = guideSite ?? (count == 0 ? "notice_board" : game.GuideDestination(guideOption));
            if (!guideChoosingSite)
            {
                TrialLine(32,365,12,12,Jade);
                Label(54,350,162,"你的位置",guideText);
                TrialLine(32,396,3,18,Gold);
                TrialLine(35,396,12,10,Gold);
                Label(54,382,162,"前往目标",guideText);
                if (TownFrames.Button(new Rect(222,352,224,54),"选择城镇地标",font,false,TownGlyphs.Get("pin")))
                    guideChoosingSite = true;
            }
            else
            {
                for (int i = 0; i < mapSites.Length; ++i)
                {
                    var site = mapSites[i];
                    if (!MapSiteVisible(site.id)) continue;
                    bool pick = site.id == "south_ring"
                        ? GuideButton(493,390,161,site.name,id == site.id)
                        : GuideButton(14+(i%4)*113,320+(i/4)*41,109,site.name,id == site.id,36);
                    if (!pick) continue;
                    id = guideSite = site.id;
                    guideChoosingSite = false;
                    break;
                }
                if (GuideButton(704,390,164,"收起地标")) guideChoosingSite = false;
            }
            var target = Array.Find(mapSites, s => s.id == id);
            GuideMapTo(id, target.x, target.y);
            bool direct = guideSite != null || count == 0;
            string heading = direct ? "暮铃镇  /  " + target.name : game.Options[guideOption].name;
            string hint = direct ? GuideSiteHint(id) : GuideTipForOffer(guideOption);
            Label(495, 110, 382, heading, guideTitle, 66);
            Label(495, 178, 382, hint, guideText, 80);
            TrialLine(497, 263, 377, 1, Gold);
            bool reached = guidePath.Points.Count == 1;
            Label(495, 269, 382, (reached ? "已到达  ·  " : "目的地  ·  ") + target.name, guideTitle, 37);
            string action = keys.Profile.GetKey(Interact) == InputKey.None ? "点击互动提示" : $"按 {Key(Interact)} 互动";
            string walk = reached ? "回到街上即可" : "沿金线走到旗子附近，";
            Label(495, 306, 382, guidePath.Points.Count == 0 ? "当前不可达，请回街上暂停后脱困。" :
                walk + action + "。" + (direct ? "" : GuidePick(id)), guideText, 77);
            if (!guideChoosingSite) Label(495, 386, 382, direct ? "点上方主线，回到任务路线。" :
                count > 1 ? "上项、下项可查看其他路线，不会选定。" : "选择城镇地标可查看设施和路线。", guideTip, 50);
        }

        string GuideTipForOffer(int index)
        {
            var option = game.Options[index];
            if (index == 0 && game.P.claimedRewards.Contains("c4_q05_close"))
                return game.Ended ? "已记录结局。还可以再战抹平者，或翻看其他路线补做传闻。" : $"南门标路，经南街阵到候钟埠北院。起拍开窗后对齐目标用 {Tactics.Strike} 两次。";
            if (option.name.Contains("选路"))
                return option.hint + "。两路只选一条，确认后会保存。点「下项」或「上项」对比路线。";
            if (option.name.Contains("修复")) return "断桥和钟楼共用一套材料，只能修一处。也可沿普通山道前进。";
            if (option.name.Contains("出发") && option.name.Length >= 5)
            {
                string node = option.name.Substring(0, 5);
                return node.EndsWith("-04", StringComparison.Ordinal) ? Tactics.Boss(node[1] - '1') : Tactics.Room(node) ?? option.hint;
            }
            return option.hint;
        }

        string GuidePick(string id)
        {
            if (id == "bridge" || id == "clock") return game.P.world.landmarkChoice == id ? "此处已修好，选同名项即可交付或出发。" : "确认修复前仍能返回。";
            if (id == "shift_board" || id == "ferry_pier" || id == "star_well") return "按线索调查。";
            if (id == "gate") return game.Options.Count == 1 ? "确认后继续。" : $"选第 {guideOption / Campaign.TownRows + 1} 页第 {guideOption % Campaign.TownRows + 1} 项。";
            return "选择上方同名选项，或到南门选路线。";
        }

        string GuideSiteHint(string id)
        {
            switch (id)
            {
                case "south_ring": return "由南街传送至候钟埠。北院为单人终局，四角为单人回响。";
                case "shift_board": return "沿轨找回铜牌。补齐班表后能查看轨铜的来源。";
                case "ferry_pier": return game.Rumors.RiverOpen ? "循缆绳核对无灯船号，点亮夜航灯后可回看两岸。" : "舟册已归还，交付逆潮闸心后再来。";
                case "star_well": return "低头看倒影，找暗点。补星后可以回看亮口。";
                case "dojo": return "选槽装配已学的章节技能。最多带三招，站在地面施放。";
                case "notice_board": return "回报委托、领取经验，也可翻阅冒险手记。若只打开了手记，先到南门查看下一程。";
                case "workshop": return "用图纸和材料打造装备，点材料查首通来源。升阶会提升选中的原件。";
                case "storage": return "查看背包、比较属性，换上新装备。先选预设，再查看对应部位。";
                case "inn": return "进旅馆选「休整」。要继续冒险，请回到南门。";
                case "gate": return "主线、选路、回报和已开放的支线都在这里。打赢后回镇，别忘了交付委托。";
                case "clock": case "bridge":
                    if (game.P.world.landmarkChoice != "unselected") return game.P.world.landmarkChoice == id ?
                        "此处已修好。跳过的关卡可从南门补打，领取首胜物品。" : "本次旅程已修复另一处地标，不能再改选。";
                    return "首章出现修复委托时可选一处。" + (id == "bridge" ? "断桥通往哨塔侧路。" : "修好钟楼，守门人预警或出招时可敲钟一次。");
                default: return game.Rumors.Chapter(1).Available ? "裂墙通向旧塔。引发怒的守门人撞上边墙，别让它只撞到悬铃。" : "裂墙透着微光，听过守门人简报后再回来看看。";
            }
        }

        void UpdateGuidePath(string id, int x, int y)
        {
            var nav = world.Nav;
            bool bridge = world.Visual.BridgeOpen;
            if (guidePath == null || guideBridge != bridge)
            {
                guidePath ??= new GuidePath();
                guideBridge = bridge;
                string variant = bridge ? "repaired" : "broken";
                guideMask = TownCanvas.Bytes(variant);
                guideMap = Resources.Load<Texture2D>("P4/guide/" + variant);
                guideDestination = null;
            }
            if (guideDestination != id || nav.X != guideX || nav.Y != guideY)
            {
                guideDestination = id;
                guideX = nav.X; guideY = nav.Y;
                guidePath.Find(guideMask, guideX, guideY, x, y);
            }
        }

        void GuideMapTo(string id, int x, int y)
        {
            UpdateGuidePath(id, x, y);
            if (Event.current.type != EventType.Repaint) return;
            const int w = TownWalkV02.Width;
            int Px(double worldX) => 14 + (int)(worldX*448/w);
            int Py(double worldY) => 60 + (int)(worldY*252/TownWalkV02.Height);
            if (guideMap) GUI.DrawTexture(new Rect(14,60,448,252),guideMap);
            // Compact each straight section into one stroke and outline it for contrast.
            var path = guidePath.Points;
            for (int pass = 0; pass < 2; ++pass)
            {
                int r = pass == 0 ? 3 : 1;
                for (int i = 0; i + 1 < path.Count; )
                {
                    int a = path[i], step = path[i+1] - a;
                    do ++i; while (i+1 < path.Count && path[i+1] - path[i] == step);
                    int b = path[i];
                    int ax = Px(a%w), ay = Py(a/w), bx = Px(b%w), by = Py(b/w);
                    TrialLine(Math.Min(ax,bx)-r,Math.Min(ay,by)-r,Math.Abs(bx-ax)+2*r+1,Math.Abs(by-ay)+2*r+1,pass==0? Ink : Gold);
                }
            }
            TrialLine(Px(x)-2,Py(y)-24,5,25,Ink);
            TrialLine(Px(x),Py(y)-23,19,14,Ink);
            TrialLine(Px(x),Py(y)-22,2,22,Gold);
            TrialLine(Px(x)+2,Py(y)-21,15,10,Gold);
            if (id == "south_ring")
            {
                int mx=Px(x)+28, my=Py(y)-16;
                if (Math.Abs(mx-Px(guideX)) <= 16 && Math.Abs(my-Py(guideY)) <= 16) mx=Px(x)-12;
                canvas.GuideRing(mx,my);
            }
            TrialLine(Px(guideX)-8,Py(guideY)-8,17,17,Ink);
            TrialLine(Px(guideX)-5,Py(guideY)-5,11,11,Jade);
            if (guideChoosingSite)
            {
                TrialLine(20,65,190,32,Ink);
                Label(26,64,184,"青点是你  ·  金旗是目标",guideTip,32);
            }
        }

        static readonly string[] GuideChapters = { "一   暮铃山道", "二   回声铜矿", "三   逆潮裂谷", "四   月痕深庭", "终局   抹平者" };
        static readonly string[] GuideEndings = { "c1_q05_chapter_close", "c2_q05_close", "c3_q05_close", "c4_q05_close" };
        bool GuideFinished(int chapter) => chapter == 4 ? game.Ended : game.P.claimedRewards.Contains(GuideEndings[chapter]);

        string GuideBranch(int i)
        {
            if (i == 4) return "50 级且交付深庭星图后，从南街阵到候钟埠，进北边的双钟院。首胜后确认交班。";
            if (i == 0)
            {
                switch (game.P.world.landmarkChoice)
                {
                    case "bridge": return "已修断桥。交勘察可补经验，南门补打可领首胜物品。";
                    case "clock": return $"已修钟楼。守门人预警或出招时用 {Tactics.Use(Interact, "敲钟")}，每场一次。跳过的关卡可补打。";
                    default: return "山道可逐关直走。出现修复委托时，也可以只修断桥或钟楼，交勘察走捷径。";
                }
            }
            string prefix = "C" + (i + 1);
            var a = Array.Find(CampaignTables.Nodes,n => n.NodeId == prefix + "-A");
            var b = Array.Find(CampaignTables.Nodes,n => n.NodeId == prefix + "-B");
            foreach (var branch in new[] { a,b })
                if (game.P.world.worldFlags.Contains("choice:" + branch.NodeId)) return "已选「" + branch.Name + "」：" + branch.VisibleReturn + "。";
            return a.Name + "：" + a.VisibleReturn + "。\n" + b.Name + "：" + b.VisibleReturn + "。";
        }

        void GuideJourney()
        {
            Panel(6,52,240,394);
            Panel(256,52,638,394);
            for (int i = 0; i < GuideChapters.Length; ++i)
            {
                string status = GuideFinished(i) ? "已过" : i == 0 || GuideFinished(i-1) ? "当前" : "未到";
                if (GuideButton(17,65+i*74,217,GuideChapters[i]+"    "+status,i == guideChapter,61)) guideChapter=i;
            }
            int chapter = guideChapter;
            Label(275,61,596,GuideChapters[chapter],guideTitle,38);
            if (chapter == 4)
                Label(275,107,590,"起拍   →   错拍   →   倒流   →   折线   →   返照   →   留痕",guideText,64);
            else
            {
                for (int n=1; n<=4; n++)
                {
                    string node="C"+(chapter+1)+"-0"+n;
                    var room=Array.Find(config.chapterRooms,r=>r.nodeId==node);
                    string status = game.P.world.worldFlags.Contains("clear:"+node) ? "首胜" :
                        chapter == 0 && game.P.claimedRewards.Contains("c1_c0"+n+"_clear") ? "勘察" : "未胜";
                    Label(275+(n-1)%2*298,100+(n-1)/2*35,291,n+"   "+room.name+"  ·  "+status,guideText,34);
                }
            }
            TrialLine(275,178,590,1,Gold);
            Label(275,184,600,chapter == 4 ? "入场须知" : "路线选择  ·  每场胜利后回镇交付", guideTip,30);
            Label(275,215,602,GuideBranch(chapter),guideText,70);
            TrialLine(275,294,590,1,Gold);
            Label(275,299,590,Tactics.Summoner ? "召唤师  ·  首领破招" : "剑士  ·  首领破招",guideTip,33);
            Label(275,332,596,Tactics.Boss(chapter),guideText,100);
        }

        void GuideKeys()
        {
            Panel(6,52,436,394); Panel(452,52,442,394);
            Label(24,65,399,"镇内与菜单",guideTitle);
            Label(24,112,401,$"上 {Key(MoveUp)}     下 {Key(MoveDown)}     左 {Key(MoveLeft)}     右 {Key(MoveRight)}",guideText,52);
            Label(24,164,401,$"{Key(Interact)}  互动、确认和回镇    {Key(Pause)}  返回\n{Key(QuickSave)}  街上保存    {Key(Mute)}  音效开关", guideText,66);
            TrialLine(24,238,398,1,Gold);
            Label(24,244,401,"道场  ·  章节技能选三招，地面施放",guideTip,36);
            var tips = Tactics;
            var build = game.Service.CreateBuild();
            for (int i = 0; i < game.SkillChoices.Length; ++i)
            {
                var (skill, level) = game.SkillChoices[i];
                Label(24,283+i*38,406,tips.Lesson(skill,level,game.P.skillLoadout,build),guideTip,36);
            }
            Label(470,65,401,tips.Summoner ? "召唤师  ·  立契与发令" : "剑士  ·  进攻与防守",guideTitle);
            if (tips.Summoner)
            {
                Label(470,110,401,$"{tips.Strike} 回蓝，有伙伴且满共鸣时长按合击。\n{tips.Follow}。\n{tips.Stop}，首召即可打断。\n{tips.Use(Guard, "召矿甲犰")}，再按同键冲撞。\n{tips.Block}，可敲钟时优先敲钟。",guideText,168);
                Label(470,278,401,$"{tips.Leap}   {tips.Use(Updraft, "借风印")}   {tips.Use(Traverse, "星隙移")}\n契约将尽长按续约，重试后重新立契。",guideText,70);
            }
            else
            {
                Label(470,110,401,$"{tips.Strike} 命中回蓝，接 {tips.Follow}。\n{tips.Stop} 近身打断可破的蓄力。\n面向来招用 {tips.Block}，抓准时机可精挡。\n{tips.Leap} 越过低震波，落石要走开。",guideText,168);
                Label(470,278,401,$"{tips.Use(Updraft, "借风印")} 增强跳跃。\n{tips.Use(Traverse, "折霞三渡")} 配合方向换位。",guideText,70);
            }
            Label(470,351,401,$"失败后用 {tips.Use(Retry, "重试")}，也可回镇换装。\n未绑定的动作可到游戏设置中改键。",guideTip,80);
        }
    }
}
