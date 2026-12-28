using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        // The route owns the regional receipt. The general-purpose toast can change while paused.
        internal string ResultRegionReceipt => route.Message;
    }

    public sealed partial class M4Game
    {
        GameProfile resultOwner;
        string resultNext, resultReceipt;
        bool resultReload;
        GUIStyle resultFit;
        double resultStart;
        ResultSpoils resultSpoils;
        static Color32 ResultTone(int hex) => new Color32((byte)(hex>>16),(byte)(hex>>8),(byte)hex,255);
        static readonly Color ResultMist = ResultTone(0xb3cbdb), ResultSea = ResultTone(0x153448),
            ResultDark = ResultTone(0x0e1c2d), ResultBrass = ResultTone(0xa36c3c), ResultRose = ResultTone(0xff9b87);

        void CloseResult()
        {
            resultOwner = null;
            resultNext = resultReceipt = null;
            resultSpoils = null;
            resultReload = false;
        }

        string ResultKey(InputActionId action) => keys.Profile.GetKey(action) == InputKey.None ? "点击" : Key(action);

        sealed class ResultSpoils
        {
            internal string Xp, Level, Coins;
            internal readonly List<(string tag,string text,string id)> Items = new List<(string,string,string)>();
        }

        // Only the settled receipt supplies quantities. Chapter one can award the same material
        // twice, so partition fixed equipment and materials before tagging the optional draw.
        ResultSpoils ReadSpoils(string node, RewardSummary paid, string receipt)
        {
            var loot = new ResultSpoils();
            var catalog = game.Service.Catalog;
            void Add(string row, string tag)
            {
                if (row.StartsWith("金币 +",StringComparison.Ordinal)) { loot.Coins = row.Substring(3); return; }
                if (row.StartsWith("经验 +",StringComparison.Ordinal)) { loot.Xp = row; return; }
                if (row.StartsWith("升级 Lv.",StringComparison.Ordinal)) { loot.Level = row.Substring(3); return; }
                if (row.StartsWith("图纸：",StringComparison.Ordinal)) { tag = "图纸"; row = row.Substring(3); }
                if (row.Contains("炉印")) tag = "炉印";
                var item = catalog.Config.items.FirstOrDefault(i => row == i.name || row.StartsWith(i.name + " ×",StringComparison.Ordinal));
                loot.Items.Add((tag,row,item?.id));
            }
            if (paid == null)
            {
                // Regional claims publish RewardSummary.Describe() on the route. Preserve any
                // unrecognised entry verbatim, rather than inferring a drop from the catalog.
                foreach (string row in receipt.Split('，')) Add(row,"固定");
                return loot;
            }
            if (paid.experience > 0) loot.Xp = "经验 +" + paid.experience;
            if (paid.levelAfter > paid.levelBefore) loot.Level = $"Lv.{paid.levelBefore} → Lv.{paid.levelAfter}";
            var pack = catalog.Config.firstClears.Single(w => w.nodeId == node);
            int equipment = 0, materials = 0;
            foreach (var row in pack.grants)
                if (catalog.Item(row.itemId).kind == "equipment") equipment += row.quantity;
                else materials++;
            foreach (string row in paid.materials.Take(materials).Concat(paid.items.Take(equipment))) Add(row,"固定");
            bool draw = pack.optionalPool > 0;
            foreach (string row in paid.materials.Skip(materials).Concat(paid.items.Skip(equipment)))
            { Add(row,draw ? "随机" : "奖励"); draw = false; }
            return loot;
        }

        string ResultDestination(string node)
        {
            var next = game.ReadJournal().Tasks.Find(t => t.Primary && t.CanTrack);
            if (next == null) return "暮铃镇志   /   候钟埠再战";
            string forge = node == "C1-01" ? "   →   东北工坊 · " + (IsSwordLook ? "暮铁长剑" : "查看武器") : "";
            return next.Site == "notice_board" ? "铃庭公告栏 · 庄伯「" + next.Title + "」" + forge :
                next.Place + "   ·   " + next.Title;
        }

        void ResultCaption(int x,int y,int w,int h,string text,int size,Color color,bool center=false)
        {
            if (Event.current.type != EventType.Repaint || string.IsNullOrEmpty(text)) return;
            resultFit ??= new GUIStyle { font=font, wordWrap=true, richText=false, clipping=TextClipping.Clip };
            resultFit.alignment = center ? TextAnchor.MiddleCenter : TextAnchor.MiddleLeft;
            resultFit.normal.textColor = color;
            if (h <= 56)
            {
                resultFit.fontSize = size;
                UiCaption.Label(new Rect(x,y,w,h), text, resultFit);
                return;
            }
            var caption = new GUIContent(text);
            resultFit.fontSize = size;
            while (resultFit.fontSize > 14 && resultFit.CalcHeight(caption,w) > h) resultFit.fontSize--;
            GUI.Label(new Rect(x,y,w,h),caption,resultFit);
        }

        // Ten digits, a plus and a comma, cut into a single gilded strip. Only
        // the quads move: no texture allocations during the staggered landing.
        static Texture2D resultMint;
        static Texture2D ResultMint()
        {
            if (resultMint) return resultMint;
            byte[,] cuts = {
                {62,127,99,99,99,99,99,99,127,62}, {12,28,60,12,12,12,12,12,63,63},
                {62,127,99,3,7,14,28,56,127,127}, {126,127,3,3,30,31,3,3,127,126},
                {6,14,30,54,102,102,127,127,6,6}, {127,127,96,96,126,127,3,3,127,126},
                {30,62,96,96,126,127,99,99,127,62}, {127,127,99,3,6,12,24,24,24,24},
                {62,127,99,99,62,127,99,99,127,62}, {62,127,99,99,127,63,3,3,62,60},
                {0,0,12,12,126,126,12,12,0,0}, {0,0,0,0,0,0,0,0,48,48}
            };
            const int w=12*9, h=14;
            var pixels = new Color32[w*h];
            for (int i=0; i<12; i++)
            for (int y=0; y<10; y++)
            for (int x=0; x<7; x++)
            {
                int bit = 64>>x;
                if ((cuts[i,y]&bit)==0) continue;
                int p=(h-2-y)*w+9*i+x+1;
                bool top = y==0 || (cuts[i,y-1]&bit)==0;
                int face = top ? 0xfff9c7 : y<5 ? 0xffdf68 : y==5 ? 0xffad37 : 0xffc34b;
                pixels[p] = ResultTone(face);
                pixels[p-w] = ResultTone(0xb36022);
                pixels[p-2*w] = ResultTone(0x492025);
            }
            pixels[2*w+102]=pixels[w+101]=ResultTone(0xffbd3d);
            resultMint = new Texture2D(w,h,TextureFormat.RGBA32,false) {
                name="Bell mint", filterMode=FilterMode.Point, wrapMode=TextureWrapMode.Clamp,
                hideFlags=HideFlags.HideAndDontSave
            };
            resultMint.SetPixels32(pixels);
            resultMint.Apply(false,true);
            return resultMint;
        }

        void ResultAmount(string text, int y)
        {
            if (Event.current.type != EventType.Repaint || string.IsNullOrEmpty(text)) return;
            int width=0;
            foreach (char c in text)
            {
                if (c!='+' && c!=',' && (c<'0' || c>'9')) { width=999; break; }
                width+=c==',' ? 12 : 24;
            }
            if (width>200) { ResultCaption(30,y,202,43,text,31,Gold,true); return; }
            float elapsed=(float)(Now-resultStart);
            int x=131-width/2;
            for (int i=0; i<text.Length; i++)
            {
                char c=text[i];
                int index=c=='+' ? 10 : c==',' ? 11 : c-'0';
                float t=Mathf.Clamp01((elapsed-.022f*i)/.17f);
                int lift=Mathf.RoundToInt((1-t)*(1-t)*4);
                GUI.DrawTextureWithTexCoords(new Rect(x-1,y-lift,27,42),ResultMint(),new Rect(index/12f,0,1/12f,1));
                x+=c==',' ? 12 : 24;
            }
            if (width<=168)
            {
                ResultGlint(116-width/2,y+25,elapsed>.18f && elapsed<.34f);
                ResultGlint(146+width/2,y+9,elapsed>.28f && elapsed<.46f);
            }
        }

        static void ResultGlint(int x,int y,bool flash)
        {
            int r=flash ? 6 : 4;
            TrialLine(x-r,y-1,2*r,2,ResultBrass);
            TrialLine(x-1,y-r-2,2,2*r+4,flash ? Ivory : Gold);
            TrialLine(x-2,y-2,4,4,flash ? Color.white : Ivory);
        }

        void ResultRoute(string next)
        {
            if (Event.current.type != EventType.Repaint) return;
            TrialLine(24,292,852,54,ResultSea);
            TrialLine(24,292,852,2,ResultTone(0x31556b));
            GUI.DrawTexture(new Rect(38,299,40,40),TownGlyphs.Get(game.Pending ? "book" : game.Defeated ? "sword" : "pin"));
            ResultCaption(86,293,90,50,game.Pending ? "存档" : game.Defeated ? "要领" : "下一步",20,Jade);
            ResultCaption(176,294,690,50,next,20,Ivory);
        }

        static void ResultInset(int x,int y,int w,int h,bool rare)
        {
            Color lip=rare ? ResultBrass : ResultTone(0x41637b);
            TrialLine(x,y+2,w,h-4,lip);
            TrialLine(x+2,y,w-4,h,lip);
            TrialLine(x+2,y+2,w-4,h-4,ResultDark);
            TrialLine(x+4,y+4,w-8,h-8,rare ? ResultTone(0x392637) : ResultTone(0x17273c));
            TrialLine(x+4,y+4,w-8,h/2,rare ? ResultTone(0x472e36) : ResultTone(0x1d3348));
            Color edge=rare ? Gold : ResultTone(0x6593a5);
            TrialLine(x+4,y,16,2,edge);
            TrialLine(x,y+4,2,12,edge);
            TrialLine(x+w-20,y+h-2,16,2,lip);
        }

        void ResultPurse(ResultSpoils loot)
        {
            ResultInset(24,124,214,158,true);
            GUI.DrawTexture(new Rect(72,129,30,30),TownGlyphs.Get("coin"));
            ResultCaption(106,125,128,34,loot.Coins==null ? "本场所得" : "本场金币",19,Gold);
            ResultAmount(loot.Coins,165);
            TrialLine(42,211,178,2,ResultTone(0x85523d));
            ResultCaption(30,214,202,30,loot.Xp ?? "首胜奖励",20,Ivory,true);
            ResultCaption(30,244,202,32,loot.Level==null ? $"Lv.{game.P.level}" : "升级  "+loot.Level,19,
                loot.Level==null ? ResultMist : Jade,true);
        }

        void DrawSpoils(ResultSpoils loot)
        {
            int count = loot.Items.Count;
            if (count == 0 || count > 8)
            {
                ResultBlock(count == 0 && loot.Xp == null && loot.Coins == null ? "回访记录" : "本场所得",resultReceipt,resultNext);
                return;
            }
            if (Event.current.type != EventType.Repaint) return;
            ResultPurse(loot);
            int columns = Math.Min(count,4), step = 636 / columns;
            for (int i = 0; i < count; i++)
            {
                var row = loot.Items[i];
                bool tall = count <= 4, rare = row.tag == "随机" || row.tag == "图纸";
                int x = 248 + i % columns * step, y = 124 + i / columns * 82, w = step-6;
                int size = tall ? 48 : 36;
                ResultInset(x,y,w,tall ? 158 : 76,rare);
                int ix = tall ? x+(w-size)/2 : x+7, iy = tall ? y+49 : y+20;
                if (tall)
                {
                    TrialLine(ix-7,iy-7,size+14,size+14,rare ? ResultBrass : ResultTone(0x355572));
                    TrialLine(ix-5,iy-5,size+10,size+10,ResultDark);
                }
                if (row.id != null && (ItemIcons.Tile(row.id) >= 0 || row.id.EndsWith("_staff",StringComparison.Ordinal)))
                    ForgeTile(row.id,ix,iy,size);
                else GUI.DrawTexture(new Rect(ix,iy,size,size),TownGlyphs.Get(row.tag == "图纸" ? "book" : "bell"));
                int tx = tall ? x+4 : x+47, tw = tall ? w-8 : w-55;
                ResultCaption(tx,y+6,tw,tall ? 32 : 26,row.tag,17,rare ? Gold : ResultMist,tall);
                ResultCaption(tx,y+(tall ? 107 : 32),tw,tall ? 45 : 40,row.text,tall ? 20 : 17,rare ? Gold : Ivory,tall);
            }
            ResultRoute(resultNext);
        }

        void ResultBlock(string heading, string detail, string next)
        {
            if (Event.current.type != EventType.Repaint) return;
            ResultInset(24,124,852,158,false);
            GUI.DrawTexture(new Rect(94,145,48,48),TownGlyphs.Get(game.Defeated ? "sword" : "book"));
            ResultCaption(32,196,172,54,heading,22,game.Defeated ? ResultRose : Gold,true);
            TrialLine(210,148,2,110,ResultTone(0x446779));
            ResultCaption(234,134,618,138,detail,21,Ivory);
            ResultRoute(next);
        }

        // An echo receipt has a separate line for the collection state. Extract only
        // the amount actually present; never look up (or infer) a possible reward.
        void ResultEcho(string receipt,string next)
        {
            const string marker=" · 金币 ";
            int start=receipt.IndexOf(marker,StringComparison.Ordinal);
            if (start<0) { ResultBlock("回响奖励",receipt,next); return; }
            int from=start+marker.Length, end=from;
            while (end<receipt.Length && (char.IsDigit(receipt[end]) || receipt[end]==',' || receipt[end]=='+')) end++;
            if (end==from) { ResultBlock("回响奖励",receipt,next); return; }
            if (Event.current.type != EventType.Repaint) return;
            resultSpoils ??= new ResultSpoils { Coins=receipt.Substring(from,end-from), Xp="回响追件" };
            ResultPurse(resultSpoils);
            ResultInset(248,124,630,158,false);
            ResultCaption(266,130,588,138,receipt.Remove(start,end-start),22,Ivory,true);
            ResultRoute(next);
        }

        bool ResultButton(int x,int y,int width,string text,bool selected=false) =>
            TownFrames.Button(new Rect(x,y,width,50),text,font,selected,size:22);

        void ResultPending()
        {
            bool echo = game.EchoPending, registered = game.P.echo.Pending != null;
            bool stale = game.Message.Contains("其他会话") || game.Message.Contains("已变更");
            bool full = game.Message.Contains("背包");
            string source = game.EndingRetry ? "终局首胜" : echo ? "回响追件" :
                game.First.RewardBlocked && game.Battle?.Phase != BattlePhase.RoomCleared ? "点灯人救援" :
                game.InRoom ? "战斗结算" : "城镇交付";
            string problem = stale ? "存档已在其他会话变更，无法覆盖。" :
                full ? $"背包空位不足（已用 {game.P.inventory.Count}/{game.P.inventoryCapacity} 格），本次未发奖。" :
                registered ? "胜利已登记，奖励尚未领取。" : "进度尚未写入，结果仍保留在本场。";
            string help = stale ? "请重新载入，以磁盘上的进度为准。" : full ? "重新载入后整理背包，再来挑战。" :
                "请解除存档占用，检查写入权限和剩余空间，再重试。";
            ResultBlock(source, problem + "\n" + help, resultReload ? "重新载入会放弃本场未保存的进度。已保存的奖励会保留。" :
                registered ? "确认后只领取已登记的奖励，无需再战。" : "重试沿用本次结果，不用重新挑战。每笔奖励只发一次。");
            if (ResultButton(26,351,registered ? 848 : 403, registered ? "领取回响奖励" : "重试保存", true))
            { CloseResult(); Confirm(); return; }
            if (!registered)
            {
                if (!resultReload)
                {
                    if (ResultButton(448,351,426,"重新载入…")) { resultReload = true; game.Sound("UiConfirm"); }
                }
                else if (ResultButton(448,351,241,"放弃本场并读档")) { CloseResult(); ReloadRoster(); return; }
                else if (ResultButton(700,351,174,"取消")) { resultReload = false; game.Sound("UiCancel"); }
            }
            ResultCaption(28,403,844,32,registered ? "已登记的回响会在下次读档时继续等待领取。" : "离开游戏前，请先确认保存成功。",18,ResultMist,true);
        }

        void ResultActions()
        {
            if (world.DoorResult)
            {
                string[] choices = { "同门再战", "退到门外", game.InTrial ? "回镇重读尾页" : "回暮铃镇" };
                for (int i = 0; i < choices.Length; i++)
                {
                    bool selected = world.Option == i;
                    if (ResultButton(26 + i * 287,351,274,(selected ? "›  " : "") + choices[i],selected))
                    { CloseResult(); world.ChooseExit(i); DrawStage(); return; }
                }
                bool arrows = keys.Profile.GetKey(MoveLeft) != InputKey.None && keys.Profile.GetKey(MoveRight) != InputKey.None;
                string move = arrows ? Key(MoveLeft) + " / " + Key(MoveRight) + "  选择" : "点击按钮选择去向";
                ResultCaption(28,403,844,32,move + "     " + ResultKey(Pause) + "  退到门外",18,ResultMist,true);
                return;
            }
            bool defeat = game.Defeated;
            if (defeat && ResultButton(74,363,356,ResultKey(Retry) + (game.InTrial ? "   从起拍重试" : "   重试本场"),true))
            { CloseResult(); game.Retry(); controls.Flush(); DrawStage(); return; }
            string verb = game.InTrial && !defeat ? game.Ended ? "回镇重读尾页" : "确认首胜并回镇" :
                world.AtQuay ? "退到门外" : "回暮铃镇";
            if (ResultButton(defeat ? 470 : 290,363,defeat ? 356 : 320,verb,!defeat))
            { CloseResult(); Confirm(); return; }
            if (!defeat && Event.current.type==EventType.Repaint)
            {
                ResultFlourish(268,388,-1);
                ResultFlourish(632,388,1);
            }
        }

        static void ResultFlourish(int x,int y,int direction)
        {
            TrialLine(x+(direction<0 ? -172 : 8),y,164,2,ResultBrass);
            TrialLine(x+(direction<0 ? -108 : 14),y+5,94,2,ResultTone(0x547581));
            TrialLine(x-5,y-1,10,4,ResultBrass);
            TrialLine(x-3,y-3,6,8,Gold);
            TrialLine(x-1,y-5,2,12,Ivory);
            TrialLine(x+direction*182-2,y-1,4,4,Gold);
        }

        void ResultStat(int n,string label,string value,Color color)
        {
            int x=26+n*170;
            if (n!=0) TrialLine(x-1,85,2,22,ResultTone(0x33536a));
            // A short count can yield space to a translated stat, but not the other way round.
            int valueWidth = Mathf.Clamp(Mathf.CeilToInt(TownFrames.MeasureText(value,font,21))+6,36,100);
            int labelWidth = Mathf.Min(158-valueWidth,Mathf.Max(84,Mathf.CeilToInt(TownFrames.MeasureText(label,font,17))+4));
            ResultCaption(x+4,76,labelWidth,38,label,17,ResultMist,true);
            ResultCaption(x+8+labelWidth,76,158-labelWidth,38,value,21,color,true);
        }

        void ResultFrame(Rect area,string heading,string room,string emblem,Color accent)
        {
            if (Event.current.type!=EventType.Repaint) return;
            TownFrames.Plate(area,true,true);
            TrialLine(16,15,868,418,ResultTone(0x112437));
            TrialLine(16,15,868,52,ResultSea);
            TrialLine(16,65,868,2,ResultBrass);
            TrialLine(36,65,234,2,accent);
            TrialLine(40,67,100,2,ResultBrass);
            TrialLine(44,16,34,46,ResultBrass);
            TrialLine(38,22,46,34,ResultBrass);
            TrialLine(46,18,30,42,ResultDark);
            TrialLine(40,24,42,30,ResultDark);
            GUI.DrawTexture(new Rect(41,19,40,40),TownGlyphs.Get(emblem));
            ResultCaption(98,10,242,54,heading,34,ResultDark);
            ResultCaption(98,7,242,54,heading,34,accent);
            if (TownFrames.MeasureText(heading,font,34)<=142)
            {
                ResultGlint(252,39,false);
                TrialLine(264,38,68,2,ResultBrass);
                TrialLine(264,43,32,2,ResultTone(0x547581));
            }
            ResultCaption(340,15,286,50,room,21,Ivory,true);
            TrialLine(634,26,2,28,ResultTone(0x446779));
            GUI.DrawTexture(new Rect(650,26,28,28),TownGlyphs.Get("coin"));
            string wallet = "持有";
            int walletWidth = Mathf.Clamp(Mathf.CeilToInt(TownFrames.MeasureText(wallet,font,17))+4,48,84);
            ResultCaption(682,15,walletWidth,50,wallet,17,ResultMist);
            ResultCaption(686+walletWidth,15,190-walletWidth,50,GoldText.Short(game.P.gold),20,Gold);
            TrialLine(24,76,852,38,ResultDark);
            var fight=game.Battle;
            if (game.InTrial)
                ResultCaption(30,76,840,38,$"试炼用时 {game.Trial.Elapsed * CombatFrameClock.TickMs / 1000f:0.00} 秒     生命 {game.Trial.Hp:0.#}     蓝量 {game.Trial.Mp:0.#}",20,Ivory,true);
            else if (fight==null)
                ResultCaption(30,76,840,38,$"Lv.{game.P.level}     首胜 {game.P.encounterCounter} 场",20,Ivory,true);
            else
            {
                ResultStat(0,"用时",$"{fight.ElapsedMs/1000f:0.0} 秒",Ivory);
                ResultStat(1,"最高连击",battleReport.Best.ToString(),Gold);
                ResultStat(2,"受击",battleReport.HitsTaken.ToString(),Ivory);
                ResultStat(3,"破招",battleReport.Breaks.ToString(),Ivory);
                ResultStat(4,"精准防御",battleReport.Perfect.ToString(),Jade);
            }
        }

        void DrawResult(Rect area)
        {
            if (resultOwner != game.P) { CloseResult(); resultOwner = game.P; resultStart=Now; }
            bool pending = game.Pending, defeat = game.Defeated, trial = game.InTrial;
            var fight = game.Battle;
            string node = fight?.EncounterId ?? game.P.echo.Pending?.Node;
            bool echo = game.Echo != null || game.EchoPending;
            bool paid = node != null && game.P.world.worldFlags.Contains("clear:" + node);
            string heading = pending ? game.EndingRetry ? "首胜尚未保存" : game.P.echo.Pending != null ? "回响待领取" : "结算待保存" :
                defeat ? "挑战失败" : trial ? game.Ended ? "再战告捷" : "战胜抹平者" : echo ? "回响已结算" : paid ? "战斗胜利" : "房间已变更";
            string room = trial ? "终局  /  双钟院" : echo ? "回响追件" : "暮铃镇";
            if (node != null) room = (echo ? "回响" : node) + "  /  " + game.Service.Catalog.Config.chapterRooms.FirstOrDefault(r => r.nodeId == node)?.name;
            ResultFrame(area,heading,room,defeat ? "sword" : pending ? "book" : "bell",defeat ? ResultRose : Gold);
            if (pending) { ResultPending(); return; }
            resultReload = false;
            if (defeat && trial)
            {
                var cue = new TrialCues(game.Trial,keys,config);
                ResultBlock("试炼中断",cue.Stage + "  /  " + cue.Failure + "\n" + cue.Objective,cue.Advice);
            }
            else if (defeat)
                ResultBlock("最后受击",ReportCause(battleReport.LastAttack) + "\n本场未获得" + (echo ? "回响奖励。" : "通关奖励。"), battleReport.Advice(Tactics));
            else if (trial)
                ResultBlock("六拍留痕","断环散尽，暮铃镇传来了第一声晨钟。\n" + (game.Ended ? "首胜已记入镇志，本次不再发放纪念。" : "首胜纪念与镇志尾页等待确认。"),
                    game.Ended ? "回镇可重读镇志尾页。" : "保存后回南门，找青棠交班。镇志尾页可随时重读。");
            else if (echo)
                ResultEcho(resultReceipt ??= game.Message,game.P.echo.Full ? "图样已齐，可在回响追件中切换装备正反面。" :
                    game.P.echo.Pieces >= 2 ? "到回响追件，用两枚回响片换取一张未收集的图样。" : "再胜一场，凑齐两枚回响片就能兑换图样。");
            else if (paid)
            {
                bool first = game.First.Active;
                var summary = first ? game.First.LastReward : null;
                resultReceipt ??= first ? summary?.Describe() ?? ("本次回访没有新的首胜奖励。\n" + game.Message) : game.ResultRegionReceipt;
                resultNext ??= ResultDestination(node);
                if (first && summary == null) ResultBlock("回访记录",resultReceipt,resultNext);
                else if (string.IsNullOrWhiteSpace(resultReceipt)) ResultBlock("通关记录","本次没有新的奖励。",resultNext);
                else DrawSpoils(resultSpoils ??= ReadSpoils(node,summary,resultReceipt));
            }
            else ResultBlock("未结算",game.Message,"回镇核对手记，重新选择路线。");
            ResultActions();
        }
    }
}
