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
        bool guideBridge;
        double guideX, guideY;
        byte[] guideMask;
        GuidePath guidePath;
        Texture2D guideMap;
        GUIStyle guideBtn, guideText, guideTip, guideTitle;

        void DrawGuide(Rect area)
        {
            if (guideBtn == null)
            {
                guideBtn = new GUIStyle(GUI.skin.button) { font = font, fontSize = 18, wordWrap = false };
                guideTitle = Style(23, Gold);
                guideText = Style(18, Ivory);
                guideTip = Style(17, Jade);
            }
            int frame = Time.frameCount;
            if (guideFrame + 1 < frame)
            {
                guideSite = null;
                guideOption = guideMode = guideChapter = 0;
                while (guideChapter < 4 && GuideFinished(guideChapter)) guideChapter++;
            }
            guideFrame = frame;
            Label(14, 0, 352, $"远行指南    Lv.{game.P.level}   ·   首胜 {game.P.encounterCounter}/16", guideTitle, 48);
            if (GuideButton(373, 4, 158, "任务与找路", guideMode == 0)) guideMode = 0;
            if (GuideButton(543, 4, 158, "四章与试炼", guideMode == 1)) guideMode = 1;
            if (GuideButton(713, 4, 174, "操作与备战", guideMode == 2)) guideMode = 2;
            if (guideMode == 0) GuideRoutes();
            else if (guideMode == 1) GuideJourney();
            else GuideKeys();
        }

        bool GuideButton(int x, int y, int width, string text, bool selected = false, int height = 39)
        {
            var previous = GUI.backgroundColor;
            GUI.backgroundColor = selected ? new Color(1f,.73f,.32f) : new Color(.62f,.6f,.79f);
            bool result = GUI.Button(new Rect(x,y,width,height),text,guideBtn);
            GUI.backgroundColor = previous;
            return result;
        }

        void GuideRoutes()
        {
            Panel(6, 52, 464, 394);
            Panel(480, 52, 414, 394);
            int count = game.Options.Count;
            if (guideOption >= count) guideOption = 0;
            if (GuideButton(494, 65, 143, game.Ended ? "回看终局" : "当前主线", guideSite == null && guideOption == 0))
            { guideSite = null; guideOption = 0; }
            if (count > 1)
            {
                if (GuideButton(650, 65, 66, "上项")) { guideSite = null; guideOption = (guideOption + count - 1) % count; }
                Label(731, 65, 70, $"{guideOption + 1} / {count}", guideText, 39);
                if (GuideButton(811, 65, 67, "下项")) { guideSite = null; guideOption = (guideOption + 1) % count; }
            }
            string id = guideSite ?? (count == 0 ? "notice_board" : game.GuideDestination(guideOption));
            for (int i = 0; i < mapSites.Length; ++i)
            {
                var site = mapSites[i];
                if (site.id == "cracked_wall" && world.Visual.ClueHidden) continue;
                if (GuideButton(14+(i%3)*151, 320+(i/3)*41, 145, site.name, id == site.id, 36))
                    id = guideSite = site.id;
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
            string walk = reached ? "回到街上即可" : guidePath.Points.Count > 1 ? "沿金线走到旗子附近，" : "请打开街区图，靠近地标后";
            Label(495, 306, 382, walk + action + "。" + (direct ? "" : GuidePick(id)), guideText, 77);
            Label(495, 386, 382, direct ? "点左侧地标换目的地，点主线继续。" :
                count > 1 ? "上项、下项可查看其他路线，不会选定。" : "点左侧地标可查看设施和路线。", guideTip, 50);
        }

        string GuideTipForOffer(int index)
        {
            var option = game.Options[index];
            if (index == 0 && game.P.claimedRewards.Contains("c4_q05_close"))
                return game.Ended ? "已记录结局。还可以再战抹平者，或翻看其他路线补做传闻。" : "仅使用基础招式。起拍等窗口亮起后，普攻两次或普攻接追斩。";
            if (option.name.StartsWith("C1-01 ", StringComparison.Ordinal))
                return $"先到山道前场。北坡有盏残灯，西南木牌可回镇。走到白石旁按 {Key(Interact)} 接战。";
            if (option.name.Contains("选路"))
                return option.hint + "。两路只选一条，确认后会保存。点「下项」或「上项」对比路线。";
            if (option.name.Contains("修复")) return "断桥和钟楼共用一套材料，只能修一处。也可沿普通山道前进。";
            if (option.name.Contains("出发") && option.name.Length >= 5 && option.name.Substring(2, 3) == "-04")
                return GuideBoss(option.name[1] - '1');
            return option.hint;
        }

        string GuidePick(string id)
        {
            if (id == "bridge" || id == "clock") return "确认修复前仍能返回。";
            if (id == "gate") return $"选第 {guideOption / Campaign.TownRows + 1} 页第 {guideOption % Campaign.TownRows + 1} 项。";
            return "选择上方同名选项，或到南门选路线。";
        }

        string GuideSiteHint(string id)
        {
            switch (id)
            {
                case "dojo": return "装配已学的章节技能。抵达逆潮闸心前，若已学旋风和精挡反击，可查看舟册练习。";
                case "notice_board": return "回报委托、领取经验，也可翻阅冒险手记。若只打开了手记，先到南门查看下一程。";
                case "workshop": return "用图纸和材料打造装备，点材料查首通来源。升阶会提升选中的原件。";
                case "storage": return "查看背包、比较属性，换上新装备。先选预设，再查看对应部位。";
                case "inn": return "进旅馆选「休整」。要继续冒险，请回到南门。";
                case "gate": return "主线、选路、回报和已开放的支线都在这里。打赢后回镇，别忘了交付委托。";
                case "clock": case "bridge":
                    if (game.P.world.landmarkChoice != "unselected") return game.P.world.landmarkChoice == id ?
                        "此处已修好。跳过的关卡可从南门补打，领取首胜物品。" : "本次旅程已修复另一处地标，不能再改选。";
                    return "首章出现修复委托时可选一处。" + (id == "bridge" ? "断桥通往哨塔侧路。" : "修好钟楼，守门人预警或出招时可敲钟一次。");
                default: return game.CanRevisitTower ? "旧塔还能回访。引发怒的守门人撞上边墙，别让它只撞到悬铃。" : "裂墙透着微光，击败守门人后再回来看看。";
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
            TrialLine(Px(guideX)-8,Py(guideY)-8,17,17,Ink);
            TrialLine(Px(guideX)-5,Py(guideY)-5,11,11,Jade);
            TrialLine(20,65,190,32,Ink);
            Label(26,64,184,"青点是你  ·  金旗是目标",guideTip,32);
        }

        static readonly string[] GuideChapters = { "一   暮铃山道", "二   回声铜矿", "三   逆潮裂谷", "四   月痕深庭", "终局   抹平者" };
        static readonly string[] GuideEndings = { "c1_q05_chapter_close", "c2_q05_close", "c3_q05_close", "c4_q05_close" };
        bool GuideFinished(int chapter) => chapter == 4 ? game.Ended : game.P.claimedRewards.Contains(GuideEndings[chapter]);

        string GuideBoss(int chapter)
        {
            switch (chapter)
            {
                case 0: return "半血后站到金铃线上。等冲锋线变红再上下闪开，引它撞铃，趁倒地反打。";
                case 1: return $"引锤砸断铜栓。第二阶段看轨道预警，按 {Key(Jump)} 跳过热浪，或正面精挡反震炉心。";
                case 2: return "绕到背后引潮反噬。半血后把潮印引到首领身边，锁红后离圈，回流时退上干岸。";
                case 3: return $"绕背躲弧刃，按 {Key(Break)} 打断汲能。走缺口踩钟盘逆转回刻，见核心打开再猛攻。";
                default: return $"起拍、错拍等开窗打两次。倒流用 {Key(Break)} 打断。折线、返照换位追击，留痕贴近核心连打。";
            }
        }

        string GuideBranch(int i)
        {
            if (i == 4) return "90 级且交付第四章后，从南门进入。只能用基础招式，击败后记得记录通关并回镇。";
            if (i == 0)
            {
                switch (game.P.world.landmarkChoice)
                {
                    case "bridge": return "已修断桥。交勘察可补经验，南门补打可领首胜物品。";
                    case "clock": return $"已修钟楼。守门人预警或出招时按 {Key(Interact)} 敲钟，每场一次。跳过的关卡可补打。";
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
            for (int i = 0; i < 5; ++i)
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
            Label(275,299,590,"首领破招",guideTip,33);
            Label(275,332,596,GuideBoss(chapter),guideText,88);
        }

        void GuideKeys()
        {
            Panel(6,52,436,394); Panel(452,52,442,394);
            Label(24,65,399,"镇内与菜单",guideTitle);
            Label(24,112,401,$"上 {Key(MoveUp)}     下 {Key(MoveDown)}     左 {Key(MoveLeft)}     右 {Key(MoveRight)}",guideText,52);
            Label(24,172,401,$"{Key(Interact)}  互动、确认和回镇\n{Key(Pause)}  返回或暂停\n{Key(QuickSave)}  街上保存      {Key(Mute)}  音效开关", guideText,104);
            Label(24,282,401,"卡关先查装备和技能",guideTip,37);
            Label(24,323,401,$"仓库换装，工坊制作。去道场把已学技能装到 {Key(SkillSlotF)}、{Key(SkillSlotG)}、{Key(SkillSlotH)} 三个槽中。",guideText,97);
            Label(470,65,401,"剑士战斗",guideTitle);
            Label(470,110,401,$"{Key(BasicAttack)} 普攻命中可回蓝   ·   接 {Key(Chase)} 追斩\n{Key(Break)} 破势，打断可破的蓄力\n{Key(Guard)} 面向来招格挡，抓准时机可精挡\n{Key(Jump)} 跳过低震波，落石要走开", guideText,156);
            Label(470,279,401,$"失败后按 {Key(Retry)} 重试本场，恢复生命、蓝量和冷却。也可先回镇调整装备。",guideText,81);
            Label(470,365,401,"这里显示当前按键。若提示未绑定，请到游戏设置中改键。",guideTip,68);
        }
    }
}
