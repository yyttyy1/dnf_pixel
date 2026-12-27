using System;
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
        GUIStyle resultText, resultHeading;

        void CloseResult()
        {
            resultOwner = null;
            resultNext = resultReceipt = null;
            resultReload = false;
        }

        string ResultKey(InputActionId action) => keys.Profile.GetKey(action) == InputKey.None ? "点击" : Key(action);

        // ChapterClaims puts fixed grants before the optional draw, then diagrams, coins and seals.
        // Use only the live paid summary for values, never a new roll or a quoted gold rate.
        string ResultFirst(string node, RewardSummary paid)
        {
            if (paid == null) return "本次回访没有新的首胜奖励。\n" + game.Message;
            var pack = game.Service.Catalog.Config.firstClears.Single(w => w.nodeId == node);
            int equipment = 0, materials = 0;
            foreach (var row in pack.grants)
                if (game.Service.Catalog.Item(row.itemId).kind == "equipment") equipment += row.quantity;
                else materials++;
            string fixedLoot = string.Join("、", paid.materials.Take(materials).Concat(paid.items.Take(equipment)));
            var extra = paid.materials.Skip(materials).Concat(paid.items.Skip(equipment)).ToArray();
            string draw = pack.optionalPool > 0 && extra.Length > 0 ? extra[0] : null;
            string growth = paid.experience > 0 ? "经验 +" + paid.experience : "经验已结算";
            if (paid.levelAfter > paid.levelBefore) growth += $"    Lv.{paid.levelBefore} → Lv.{paid.levelAfter}";
            string rest = string.Join("、", extra.Skip(draw == null ? 0 : 1));
            return growth + "\n固定   " + fixedLoot + (draw == null ? "" : "\n随机   " + draw) +
                (rest.Length == 0 ? "" : "\n" + rest);
        }

        string ResultDestination(string node)
        {
            var next = game.ReadJournal().Tasks.Find(t => t.Primary && t.CanTrack);
            if (next == null) return "回镇后可翻阅暮铃镇志，或前往候钟埠再战。";
            string forge = node == "C1-01" ? "，再去东北工坊查看暮铁长剑" : "";
            return next.Site == "notice_board" ? "回铃庭公告栏，找庄伯「" + next.Title + "」" + forge + "。" :
                next.Place + "   ·   " + next.Title;
        }

        void ResultBlock(string heading, string detail, string next)
        {
            Label(40,118,140,heading,resultHeading,119);
            Label(188,116,672,detail,resultText,124);
            Label(40,259,140,"下一步",resultHeading,70);
            Label(188,259,672,next,body,70);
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
            resultText ??= Style(20,Ivory);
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
            TrialLine(26,20,5,33,defeat || pending ? Gold : Jade);
            Label(46,13,315,heading,title,48);
            Label(367,15,507,room + $"     Lv.{game.P.level}    金币 {game.P.gold}",small,44);
            string stats = trial ? $"试炼用时 {game.Trial.Elapsed * CombatFrameClock.TickMs / 1000f:0.00} 秒     生命 {game.Trial.Hp:0.#}     蓝量 {game.Trial.Mp:0.#}" :
                fight == null ? "角色进度   /   首胜 " + game.P.encounterCounter + " 场" :
                $"用时 {fight.ElapsedMs / 1000f:0.0} 秒    最长 {battleReport.Best} 连击    受击 {battleReport.HitsTaken} 次    破招 {battleReport.Breaks} 次    精准防御 {battleReport.Perfect} 次";
            Label(28,63,844,stats,resultText,36);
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
                resultReceipt ??= first ? ResultFirst(node,game.First.LastReward) : game.ResultRegionReceipt;
                resultNext ??= ResultDestination(node);
                ResultBlock(first && game.First.LastReward == null ? "回访记录" : "首胜已入账", resultReceipt,resultNext);
            }
            else ResultBlock("未结算",game.Message,"回镇核对手记，重新选择路线。");
            ResultActions();
        }
    }
}
