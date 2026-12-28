using System;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        partial void BlockAtlasShortcut(ref bool blocked) => blocked |= world.AtQuay || world.TravelOpen || world.Party != null;
        void AttachTravel()
        {
            world.LoadQuay = canvas.PrepareQuay;
            world.LoadTown = canvas.PrepareTown;
            world.HasLight = canvas.LoadTravelMarks();
            world.SouthGate = OpenHomecoming;
            world.TravelFence = () =>
            {
                guideSite = guideDestination = null;
                guidePath = null;
                Fence();
            };
            world.TitleRetry = () => error = "主城资源暂不可用，修复后请重试。";
        }
        bool MapSiteVisible(string id) => id == "south_ring" ? world.SouthRingOpen : game.LandmarkVisible(id);
        void QuayHud()
        {
            Panel(18,14,1244,62);
            Label(38,22,300,"候钟埠   /   云栈街",title);
            int target = world.Destination;
            Label(373,23,350,target < 0 ? "北院终局 · 四角回响 · 南阵回镇" : (world.Quay.Nearby() == target ? "已到达 · " : "沿金点 · ") + QuayMap.Names[target],small);
            if (target >= 0 && Button(730,20,137,"停止引路")) world.UnmarkDoor();
            if (Button(877,20,131,world.Animate ? "关闭动效" : "开启动效")) world.Animate = !world.Animate;
            if (Button(1017,20,110,world.Running ? "步行" : "跑步")) world.Running = !world.Running;
            if (Button(1137,20,108,"暂停")) { controls.SetPaused(true); EnterPause(); return; }
            const int y = 632;
            int near = world.Quay.Nearby();
            Panel(18,y,520,74);
            Panel(765,y,497,74);
            Label(38,y+4,480,game.Message,small,66);
            if (near >= 0)
            {
                if (Button(785,y+12,457,RouteKey+"   "+QuayMap.Names[near],true)) TouchSite();
            }
            else Label(790,y+15,444,"靠近门口后" + JournalInteract + "。",small);
        }
        void DrawTravelPrompt()
        {
            int gate = world.Prompt;
            bool south = gate == QuayMap.South, home = gate == QuayMap.Home, summit = gate == QuayMap.Summit;
            bool travel = south || home, party = world.Party != null;
            string art = gate switch {
                QuayMap.South => "ferry", QuayMap.Home => "south", QuayMap.Summit => "blank",
                0 => "gate", 1 => "hammer", 2 => "tide", _ => "keeper"
            };
            string name = south ? "候钟埠  ·  云栈街" : home ? "暮铃镇  ·  南街" :
                summit ? "双钟院  ·  抹平者" : world.Quay.Map.sites[gate].label + "  ·  " + EchoEncounter.Choices[gate].title;
            string mode = party ? "双人远征" : travel ? "城镇传送" : summit ? "单人终局" : "单人回响";
            string note = south ? "北院通往终局，四角可寻回响。可原路返回。" : home ? "免费返回南街阵西，随时可再来。" :
                summit ? (game.Ended ? "首胜纪念已收录，再战不重复领取。" : "六段试炼，首胜纪念写入镇志。") :
                "胜利获得回响片，收齐图样后余片留念。";
            if (party)
                note = south ? "两人确认后前往候钟埠。" : home ? "两人同意后一起回镇，或退组独自返回。" :
                    "两人到齐并确认后开战，首胜纪念各自领取。";

            TrialLine(0,0,1280,720,new Color32(9,13,29,136));
            TownFrames.Plate(new Rect(286,88,708,404),true,dark:true);
            DrawStoryArt(art,new Rect(320,116,640,176));
            TownFrames.Text(new Rect(320,298,504,42),name,font,29,Gold,dark:true);
            TownFrames.Text(new Rect(826,298,134,42),mode,font,21,Jade,TextAnchor.MiddleRight,dark:true);
            bool tip = !party && !travel && !summit;
            TownFrames.Text(new Rect(320,340,640,tip ? 28 : 46),note,font,20,Ivory,dark:true);
            if (tip) TownFrames.Text(new Rect(320,368,640,26),
                DnfPixel.Progression.SummonGrowth.Caption(game.P,EchoEncounter.Choices[gate].challenge),font,18,Jade,dark:true);

            string ShortcutLabel(InputActionId key) => keys.Profile.GetKey(key) == InputKey.None ? "" : Key(key) + "   ";
            bool accept = world.Option == 0;
            string action = south ? "前往候钟埠" : home ? "返回暮铃镇" : "确认挑战";
            if (TownFrames.Button(new Rect(314,400,307,56), (accept ? ShortcutLabel(Interact) : "") + action,font,accept,null,23))
            { world.Decide(true); DrawStage(); return; }
            if (TownFrames.Button(new Rect(652,400,307,56),ShortcutLabel(accept ? Pause : Interact) + "取消",font,!accept,null,23))
                world.Decide(false);
        }
        void DrawDoorResult()
        {
            Panel(221,164,838,359);
            Label(257,194,748,game.InTrial ? "双钟再响" : "回响已结算",title);
            Label(257,246,748,game.InTrial ? "首胜已记入镇志。回镇后可重读尾页。" : game.Message,body,106);
            string[] labels = { "同门再战", "出门", game.InTrial ? "回镇重读" : "回镇" };
            for (int i=0; i<labels.Length; ++i)
                if (Button(257+260*i,368,240,labels[i],i==world.Option)) { world.ChooseExit(i); DrawStage(); return; }
            Label(257,442,753,"方向键选择    "+Key(Interact)+" 确认    "+Key(Pause)+" 出门",small);
        }
    }
}
