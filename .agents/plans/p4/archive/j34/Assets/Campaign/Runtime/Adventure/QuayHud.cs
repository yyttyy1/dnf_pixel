using System;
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
            Label(373,23,350,target < 0 ? "北院终局 · 四角回响 · 南阵回镇" : "引路 · " + QuayMap.Names[target],small);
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
                if (Button(785,y+12,457,Key(Interact)+"   "+QuayMap.Names[near],true)) TouchSite();
            }
            else Label(790,y+15,444,"靠近门口后按 " + Key(Interact) + " 或点击提示。",small);
        }
        void DrawTravelPrompt()
        {
            int gate = world.Prompt;
            bool south = gate == QuayMap.South, home = gate == QuayMap.Home, summit = gate == QuayMap.Summit;
            string name = south ? "去候钟埠 · 可原路返回" : home ? "回暮铃镇 · 南街" :
                summit ? "双钟院 · 抹平者" : world.Quay.Map.sites[gate].label + " · " + EchoEncounter.Choices[gate].title;
            string note = south ? "抵达云栈街。北院挑战终局，四角寻找回响。" : home ? "免费返回南街阵西，可随时再来。" :
                summit ? (game.Ended ? "单人终局 · 首胜纪念已收录，再战不重复领取。" : "单人终局 · 六段试炼，首胜纪念写入镇志。") :
                "单人回响 · 胜利获得回响片，收齐图样后余片留念。\n" + DnfPixel.Progression.SummonGrowth.Caption(game.P, EchoEncounter.Choices[gate].challenge);
            if (world.Party != null)
                note = south ? "双人远征 · 两席确认后前往候钟埠。" : home ? "两人同意后一起回镇，或退组独自返回。" :
                    "双人远征 · 两席到齐并确认后开战，首胜纪念各自领取。";
            if (south && CanOfferExpedition && world.PartyEligible && Button(442,524,396,"双人远征 · 打开组队大厅"))
            { RingLobby(); return; }
            Panel(276,194,728,320);
            Label(315,221,658,name,title);
            Label(315,275,658,note,body,90);
            if (Button(314,403,307,south || home ? "确认前往" : "确认挑战",world.Option == 0))
            { world.Decide(true); DrawStage(); return; }
            if (Button(652,403,307,"取消",world.Option == 1)) world.Decide(false);
            Label(314,460,656,Key(Interact)+" 确认    "+Key(Pause)+" 返回",small);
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
