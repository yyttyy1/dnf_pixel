using System;
using System.Collections.Generic;
using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        // Project display data from the same offers as the keyboard router. No title parsing,
        // saved menu cursor or alternate entry callback for an unavailable room.
        internal readonly struct GateTicket
        {
            internal readonly string Kind, Name, Verb, Node;
            internal GateTicket(string kind, string name, string verb, string node)
            { Kind = kind; Name = name; Verb = verb; Node = node; }
            internal int Chapter => Node != null && Node[0] == 'C' ? Node[1] - '0' : Node == null ? 1 : 4;
            internal bool Battle => Kind == "出发" || Kind == "补打";
        }

        readonly Dictionary<int, GateTicket> gateTickets = new Dictionary<int, GateTicket>();
        void GateTicketFor(string kind, string name, string verb, string node = null) =>
            gateTickets[Options.Count] = new GateTicket(kind, name, verb, node);
        internal GateTicket Ticket(int index) => gateTickets.TryGetValue(index, out var ticket)
            ? ticket : new GateTicket("路线", Options[index].name, "确认", null);
    }

    public sealed partial class M4Game
    {
        static readonly string[] GateAreas = { "暮铃山道", "回声铜矿", "逆潮裂谷", "月痕深庭" };
        static readonly Color GateDim = new Color32(166,184,201,255);
        static readonly Color GateShadow = new Color32(12,18,32,246);
        Texture2D gateLandscape;
        string gateLandscapePath;

        void GateText(int x, int y, int width, int height, string value, int size, Color color,
            TextAnchor anchor = TextAnchor.MiddleLeft) =>
            TownFrames.Text(new Rect(x,y,width,height),value,font,size,color,anchor,dark:true);

        // A small brass lock, sized on the same two-pixel grid as the enamel frames.
        static void GateLock(int x, int y)
        {
            TrialLine(x-6,y-10,12,12,GateDim);
            TrialLine(x-4,y-8,8,10,GateShadow);
            TrialLine(x-8,y-2,16,12,GateDim);
            TrialLine(x-8,y+8,16,2,new Color32(102,127,152,255));
            TrialLine(x-2,y,4,6,GateShadow);
        }

        void GateLandscape(Campaign.GateTicket ticket, int chapter)
        {
            if (Event.current.type != EventType.Repaint) return;
            var node = ticket.Node;
            string path = node == "summit" || node == "echo" ? "P4/finale/twilight" :
                BattleScenery.PathFor(node?.Length == 5 && node[3] == '0' ? node : $"C{chapter}-01",
                    game.P.world.landmarkChoice == "clock", true);
            if (gateLandscapePath != path)
            {
                gateLandscapePath = path;
                gateLandscape = Resources.Load<Texture2D>(path);
            }
            TownFrames.Plate(new Rect(114,136,618,356),true,dark:true);
            if (gateLandscape) GUI.DrawTexture(new Rect(124,146,598,336),gateLandscape);
            // Leave the skyline open; turn just the floor into an inlaid route map.
            for (int i=0; i<8; i++)
                TrialLine(124,302+i*10,598,10,new Color32(9,18,36,(byte)(20+26*i)));
            TrialLine(124,382,598,100,new Color32(9,18,36,217));
            var title = node == "summit" ? "终局  /  双钟院" : node == "echo" ? "回响  /  候钟埠" :
                $"第{chapter}章  /  {GateAreas[chapter-1]}";
            int titleWidth = Mathf.Clamp(Mathf.CeilToInt(TownFrames.MeasureText(title,font,23))+4,216,568);
            TrialLine(124,164,titleWidth+30,46,new Color32(11,24,42,213));
            TrialLine(124,164,4,46,Gold);
            GateText(144,164,titleWidth,46,title,23,Ivory);
            int reached = MarketEconomy.Chapter(game.P);
            for (int i=0;i<4;i++)
            {
                int x=198+i*150, y=404;
                bool active = chapter==i+1, locked = i>=reached;
                if (i<3)
                {
                    for (int j=1;j<=9;j++)
                        TrialLine(x+12+j*12,y-2,6,4,i+1<reached ? Jade : new Color32(121,147,165,165));
                }
                var rim = active ? Gold : locked ? GateDim : Jade;
                for (int k=-10;k<=10;k++)
                {
                    int r = 22-2*Math.Abs(k);
                    TrialLine(x-r,y+2*k,2*r,2,rim);
                    if (r>4) TrialLine(x-r+4,y+2*k,r*2-8,2,GateShadow);
                }
                if (locked) GateLock(x,y);
                else GateText(x-14,y-15,28,30,(i+1).ToString(),19,rim,TextAnchor.MiddleCenter);
                if (active)
                {
                    int lift = world.Animate ? Mathf.RoundToInt(2*Mathf.Sin(Time.unscaledTime*3))*2 : 0;
                    GUI.DrawTexture(new Rect(x-20,y-60+lift,40,40),TownGlyphs.Get("pin"));
                }
                GateText(x-68,432,136,34,GateAreas[i],21,rim,TextAnchor.MiddleCenter);
            }
        }

        void GateInformation(Campaign.GateTicket ticket)
        {
            if (Event.current.type != EventType.Repaint) return;
            if (!ticket.Battle || game.P.world.worldFlags.Contains("clear:"+ticket.Node))
            {
                Label(124,496,600,game.SiteRow(game.SiteIndex).hint,small,68);
                return;
            }
            var row = Array.Find(CampaignTables.Ledger, entry => entry.Trigger == "clear:"+ticket.Node);
            string reward = "首胜奖励";
            int rewardWidth = Mathf.Clamp(Mathf.CeilToInt(TownFrames.MeasureText(reward,font,23))+4,132,194);
            int coinX = 136+rewardWidth;
            bool showXp = row != null && !game.P.claimedRewards.Contains(row.RewardId);
            GateText(132,504,rewardWidth,48,reward,23,Ivory);
            GUI.DrawTexture(new Rect(coinX,508,40,40),TownGlyphs.Get("coin"));
            GateText(coinX+48,500,(showXp ? 506 : 710)-coinX-48,56,GoldText.Format(MarketEconomy.WinGold(ticket.Node))+" 金",28,Gold);
            if (showXp) GateText(514,504,196,48,$"经验  +{row.XP:N0}",22,Jade,TextAnchor.MiddleRight);
        }

        void DrawGateAtlas()
        {
            TrialLine(0,0,1280,720,new Color32(9,13,30,140));
            TownFrames.Plate(new Rect(86,48,1108,618),true,dark:true);
            GUI.DrawTexture(new Rect(122,82,40,40),TownGlyphs.Get("map"));
            GateText(176,74,232,56,"南门传送",31,Gold);
            GateText(430,78,500,48,$"{CharacterClassCatalog.Name(game.P.classId)}   Lv.{game.P.level}      首胜   {game.P.encounterCounter} / {game.RoomCount}",21,Ivory,TextAnchor.MiddleRight);
            string back=keys.Profile.GetKey(Pause)==InputKey.None ? "" : Key(Pause)+"   ";
            if (Button(956,76,208,back+"返回街上")) { world.Close(); SyncPanel(); return; }
            bool ready = game.SiteCount>0;
            var ticket = ready ? game.Ticket(game.SiteIndex) : default;
            int chapter = ready ? ticket.Chapter : MarketEconomy.Chapter(game.P);
            GateLandscape(ticket,chapter);
            GateText(760,146,game.TownPages>1 ? 164 : 398,42,"选择目的地",23,Gold);
            if (game.TownPages>1)
            {
                if (TownFrames.Button(new Rect(932,142,70,42),"上页",font)) { game.TurnTownPage(-1); return; }
                TownFrames.ButtonText(new Rect(1004,142,82,42),$"{game.TownPage+1}/{game.TownPages}",font,18,Ivory,dark:true);
                if (TownFrames.Button(new Rect(1088,142,70,42),"下页",font)) { game.TurnTownPage(1); return; }
            }
            int start=game.TownPage*Campaign.TownRows, rows=Math.Min(Campaign.TownRows,game.SiteCount-start);
            for (int i=0;i<rows;i++)
            {
                int index=start+i, y=196+i*54;
                var route=game.Ticket(index);
                bool selected=game.SiteIndex==index;
                var rect=new Rect(752,y,412,50);
                if (TownFrames.Button(rect,"",font,selected)) { game.SelectSiteRow(index); return; }
                if (selected) TrialLine(762,y+12,4,26,Gold);
                string tag=route.Battle ? route.Node[1]+" - "+route.Node[4] : route.Kind;
                float tagWidth=route.Battle ? 70 : Mathf.Clamp(Mathf.Ceil(TownFrames.MeasureText(tag,font,20))+4,70,140);
                TownFrames.ButtonText(new Rect(776,y,tagWidth,50),tag,font,20,selected ? Gold : Ivory);
                TownFrames.ButtonText(new Rect(796+tagWidth,y,346-tagWidth,50),route.Name,font,22,selected ? Gold : Ivory,TextAnchor.MiddleLeft);
            }
            if (ready)
            {
                // The visible itinerary below the offers is read-only. A survey grants XP,
                // never a clear, and a locked future room must never dispatch an action.
                int line=rows;
                for (int i=1;i<=4 && line<4;i++)
                {
                    string id=$"C{chapter}-0{i}";
                    if (game.P.world.worldFlags.Contains("clear:"+id)) continue;
                    bool offered=false;
                    for (int j=0;j<game.SiteCount;j++)
                        if (game.Ticket(j).Node==id) { offered=true; break; }
                    if (offered) continue;
                    var room=Array.Find(game.Service.Catalog.Config.chapterRooms,r=>r.nodeId==id);
                    if (room==null) continue;
                    int y=196+54*line++;
                    GateLock(810,y+24);
                    TownFrames.ButtonText(new Rect(866,y,276,50),room.name,font,20,GateDim,TextAnchor.MiddleLeft,dark:true);
                }
                GateInformation(ticket);
                if (TownFrames.Button(new Rect(752,484,412,72),ticket.Verb,font,true,null,28))
                { game.PickSiteRow(game.SiteIndex); controls.Flush(); SyncPanel(); DrawStage(); return; }
            }
            else Label(760,210,392,string.IsNullOrEmpty(game.Message) ? "暂无可用路线" : game.Message,body,180);
            TrialLine(124,572,1038,2,new Color32(135,167,175,112));
            if (TownFrames.Button(new Rect(122,588,196,50),"任务手记",font,false,TownGlyphs.Get("quest"))) { Shortcut(4); return; }
            if (TownFrames.Button(new Rect(330,588,196,50),"技能装配",font,false,TownGlyphs.Get("sword"))) { Shortcut(3); return; }
            if (TownFrames.Button(new Rect(538,588,196,50),"装备预设",font,false,TownGlyphs.Get("style"))) { Shortcut(1); return; }
            if (TownFrames.Button(new Rect(746,588,196,50),"制作升阶",font,false,TownGlyphs.Get("coin"))) { Shortcut(2); return; }
            if (TownFrames.Button(new Rect(954,588,210,50),"山门条件",font,false,TownGlyphs.Get("bell")))
            { world.Close(); SyncPanel(); OpenSummit(); }
        }
    }
}
