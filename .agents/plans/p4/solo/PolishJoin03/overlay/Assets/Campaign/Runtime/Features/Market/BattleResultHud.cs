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
        GUIStyle resultHeading, resultFit;
        ResultSpoils resultSpoils;
        static readonly Color ResultSlate = new Color32(44,44,64,255), ResultMist = new Color32(184,198,222,255);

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
                if (row.StartsWith("金币 +",StringComparison.Ordinal)) { loot.Coins = row; return; }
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
            if (next == null) return "回镇后可翻阅暮铃镇志，或前往候钟埠再战。";
            string forge = node == "C1-01" ? "   →   东北工坊 · " + (IsSwordLook ? "暮铁长剑" : "查看武器") : "";
            return next.Site == "notice_board" ? "铃庭公告栏 · 找庄伯「" + next.Title + "」" + forge :
                next.Place + "   ·   " + next.Title;
        }

        void ResultCaption(int x,int y,int w,int h,string text,int size,Color color,bool center=false)
        {
            if (Event.current.type != EventType.Repaint || string.IsNullOrEmpty(text)) return;
            resultFit ??= new GUIStyle { font=font, wordWrap=true, richText=false, clipping=TextClipping.Clip };
            resultFit.alignment = center ? TextAnchor.MiddleCenter : TextAnchor.MiddleLeft;
            resultFit.normal.textColor = color;
            var caption = new GUIContent(text);
            resultFit.fontSize = size;
            while (resultFit.fontSize > 14 && resultFit.CalcHeight(caption,w) > h) resultFit.fontSize--;
            GUI.Label(new Rect(x,y,w,h),caption,resultFit);
        }

        void ResultRoute(string next)
        {
            TrialLine(26,259,848,74,new Color32(32,57,66,255));
            GUI.DrawTexture(new Rect(40,276,40,40),TownGlyphs.Get("pin"));
            ResultCaption(88,259,92,74,"下一步",21,Jade);
            ResultCaption(180,261,677,70,next,21,Ivory);
        }

        void DrawSpoils(ResultSpoils loot)
        {
            int count = loot.Items.Count;
            if (count == 0 || count > 8)
            {
                ResultBlock(count == 0 && loot.Xp == null && loot.Coins == null ? "回访记录" : "本场所得",resultReceipt,resultNext);
                return;
            }
            TrialLine(29,107,176,140,new Color32(35,48,63,255));
            ResultCaption(33,111,168,32,"首胜已入账",20,Jade,true);
            ResultCaption(33,143,168,34,loot.Xp ?? "经验已结算",23,Ivory,true);
            ResultCaption(33,177,168,28,loot.Level ?? $"Lv.{game.P.level}",18,ResultMist,true);
            if (loot.Coins != null)
            {
                GUI.DrawTexture(new Rect(46,215,20,20),TownGlyphs.Get("coin"));
                ResultCaption(73,208,128,34,loot.Coins,20,Gold);
            }
            int columns = Math.Min(count,4), step = 666 / columns;
            for (int i = 0; i < count; i++)
            {
                var row = loot.Items[i];
                bool tall = count <= 4, rare = row.tag == "随机" || row.tag == "图纸";
                int x = 212 + i % columns * step, y = 107 + i / columns * 73, w = step-5;
                int size = tall ? 48 : 36;
                TrialLine(x,y,w,tall ? 140 : 67,rare ? new Color32(65,51,53,255) : ResultSlate);
                TrialLine(x,y,w,2,rare ? Gold : new Color32(79,98,123,255));
                int ix = tall ? x+(w-size)/2 : x+6, iy = tall ? y+40 : y+16;
                if (row.id != null && (ItemIcons.Tile(row.id) >= 0 || row.id.EndsWith("_staff",StringComparison.Ordinal)))
                    ForgeTile(row.id,ix,iy,size);
                else GUI.DrawTexture(new Rect(ix,iy,size,size),TownGlyphs.Get(row.tag == "图纸" ? "book" : "bell"));
                int tx = tall ? x+4 : x+47, tw = tall ? w-8 : w-51;
                ResultCaption(tx,y+5,tw,tall ? 32 : 25,row.tag,17,rare ? Gold : ResultMist,tall);
                ResultCaption(tx,y+(tall ? 92 : 30),tw,tall ? 43 : 33,row.text,tall ? 20 : 18,Ivory,tall);
            }
            ResultRoute(resultNext);
        }

        void ResultBlock(string heading, string detail, string next)
        {
            Label(40,118,140,heading,resultHeading,119);
            ResultCaption(188,116,672,124,detail,20,Ivory);
            ResultRoute(next);
        }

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
            if (Button(26,347,registered ? 848 : 403, ResultKey(Interact) + (registered ? "   领取回响奖励" : "   重试保存"), true))
            { CloseResult(); Confirm(); return; }
            if (!registered)
            {
                if (!resultReload)
                {
                    if (Button(448,347,426,"重新载入…")) { resultReload = true; game.Sound("UiConfirm"); }
                }
                else if (Button(448,347,241,"放弃本场并读档")) { CloseResult(); ReloadRoster(); return; }
                else if (Button(700,347,174,"取消")) { resultReload = false; game.Sound("UiCancel"); }
            }
            Label(28,404,842,registered ? "已登记的回响会在下次读档时继续等待领取。" : "离开游戏前，请先确认保存成功。",small,36);
        }

        void ResultActions()
        {
            if (world.DoorResult)
            {
                string[] choices = { "同门再战", "退到门外", game.InTrial ? "回镇重读尾页" : "回暮铃镇" };
                for (int i = 0; i < choices.Length; i++)
                {
                    bool selected = world.Option == i;
                    if (Button(26 + i * 287,347,274,(selected ? "›  " : "") + choices[i],selected))
                    { CloseResult(); world.ChooseExit(i); DrawStage(); return; }
                }
                bool arrows = keys.Profile.GetKey(MoveLeft) != InputKey.None && keys.Profile.GetKey(MoveRight) != InputKey.None;
                string move = arrows ? Key(MoveLeft) + " / " + Key(MoveRight) + "  选择" : "点击按钮选择去向";
                Label(28,404,844,move + "     " + ResultKey(Interact) + "  确认     " + ResultKey(Pause) + "  退到门外",small,36);
                return;
            }
            bool defeat = game.Defeated;
            if (defeat && Button(26,347,414,ResultKey(Retry) + (game.InTrial ? "   从起拍重试" : "   重试本场"),true))
            { CloseResult(); game.Retry(); controls.Flush(); DrawStage(); return; }
            string verb = game.InTrial && !defeat ? game.Ended ? "回镇重读尾页" : "确认首胜并回镇" :
                world.AtQuay ? "退到门外" : "回暮铃镇";
            if (Button(defeat ? 460 : 26,347,defeat ? 414 : 848,ResultKey(Interact) + "   " + verb,!defeat))
            { CloseResult(); Confirm(); return; }
            Label(28,404,844,defeat ? "重试会恢复生命、蓝量与冷却；撤退保留已保存的进度。" :
                game.InTrial && !game.Ended ? "确认后才会写入首胜纪念。" : "点击按钮或使用标示的按键继续。",small,36);
        }

        void DrawResult(Rect area)
        {
            resultHeading ??= Style(22,Gold);
            if (resultOwner != game.P) { CloseResult(); resultOwner = game.P; }
            bool pending = game.Pending, defeat = game.Defeated, trial = game.InTrial;
            var fight = game.Battle;
            string node = fight?.EncounterId ?? game.P.echo.Pending?.Node;
            bool echo = game.Echo != null || game.EchoPending;
            bool paid = node != null && game.P.world.worldFlags.Contains("clear:" + node);
            string heading = pending ? game.EndingRetry ? "首胜尚未保存" : game.P.echo.Pending != null ? "回响待领取" : "结算待保存" :
                defeat ? "挑战失败" : trial ? game.Ended ? "再战告捷" : "战胜抹平者" : echo ? "回响已结算" : paid ? "战斗胜利" : "房间已变更";
            string room = trial ? "终局  /  双钟院" : echo ? "回响追件" : "暮铃镇";
            if (node != null) room = (echo ? "回响" : node) + "  /  " + game.Service.Catalog.Config.chapterRooms.FirstOrDefault(r => r.nodeId == node)?.name;
            Panel(0,0,area.width,area.height);
            GUI.DrawTexture(new Rect(28,13,40,40),TownGlyphs.Get(defeat ? "sword" : pending ? "book" : "bell"));
            ResultCaption(80,9,242,48,heading,31,Gold);
            ResultCaption(324,11,300,44,room,21,Ivory);
            ResultCaption(630,11,80,44,$"Lv.{game.P.level}",19,Jade);
            GUI.DrawTexture(new Rect(716,23,20,20),TownGlyphs.Get("coin"));
            ResultCaption(745,11,129,44,game.P.gold.ToString(),20,Gold);
            string stats = trial ? $"试炼用时 {game.Trial.Elapsed * CombatFrameClock.TickMs / 1000f:0.00} 秒     生命 {game.Trial.Hp:0.#}     蓝量 {game.Trial.Mp:0.#}" :
                fight == null ? "角色进度   /   首胜 " + game.P.encounterCounter + " 场" :
                $"用时 {fight.ElapsedMs / 1000f:0.0} 秒    最长 {battleReport.Best} 连击    受击 {battleReport.HitsTaken} 次    破招 {battleReport.Breaks} 次    精准防御 {battleReport.Perfect} 次";
            TrialLine(26,62,848,38,ResultSlate);
            ResultCaption(34,62,832,38,stats,19,ResultMist,true);
            TrialLine(26,107,848,140,Ink);
            TrialLine(26,107,3,140,defeat || pending ? Gold : Jade);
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
                ResultBlock("回响奖励",resultReceipt ??= game.Message,game.P.echo.Full ? "图样已齐，可在回响追件中切换装备正反面。" :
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
