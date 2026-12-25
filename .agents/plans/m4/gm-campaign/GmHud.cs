#if DEVELOPMENT_BUILD && !UNITY_EDITOR
using System;
using System.Linq;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        CampaignGm gm;
        bool gmOpen, gmRelease, gmRepeat;
        int gmRoom, gmItem, gmFlag;
        bool gmB;
        string gmLevel, gmCount = "1", gmSeed = "411", gmRolls = "10", gmNotice, gmPrompt;
        Func<bool> gmApply;
        GUIStyle gmField;

        void CancelGmAction() { gmPrompt = null; gmApply = null; }
        void OpenGm()
        {
            if (!focused || bindings.IsOpen || controls.Paused || !gm.Ready || world.Panel != 0 || gmOpen) return;
            CancelGmAction();
            world.Freeze();
            gmOpen = true;
            gmLevel = game.P.level.ToString();
            gmNotice = "跳关只练习。模拟使用独立样本，不会发放物品。";
        }

        void CloseGm()
        {
            CancelGmAction();
            gmOpen = false;
            gmRelease = true;
            world.Freeze();
            SyncPanel();
            DrawStage();
        }

        bool GmFrame()
        {
            if (!gmOpen && !gmRelease) return false;
            world.Freeze();
            if (!focused || bindings.IsOpen) return true;
            if (!gmOpen)
            {
                gmRelease = InputActionCatalog.All.Any(a => a.Listed && keys.IsHeld(a.Id));
                return true;
            }
            keys.Poll();
            var key = keys.Profile.GetKey(Pause);
            bool writing = gmApply == null && (key == InputKey.Minus || key == InputKey.Backspace ||
                key == InputKey.Delete || key >= InputKey.Digit0 && key <= InputKey.Digit9);
            bool back = keys.IsPressed(Pause) && !writing;
            keys.ClearUnconsumed();
            if (back)
            {
                if (gmApply != null) CancelGmAction();
                else CloseGm();
            }
            return true;
        }

        void ReviewGm(string text, Func<bool> apply)
        {
            gmPrompt = text;
            gmApply = apply;
        }

        bool ResetGm()
        {
            CampaignControls nextControls = null;
            WorldDriver nextWorld = null;
            if (!gm.Reset(game.Pending, candidate => {
                nextControls = new CampaignControls(candidate, keys);
                nextWorld = nextControls.OpenWorld(TownCanvas.Bytes("broken"), TownCanvas.Bytes("repaired"));
            })) return false;
            bindings.Opened -= controls.Flush;
            bindings.Opened -= world.Freeze;
            game = gm.Game;
            game.Signal = PlaySound;
            controls = nextControls;
            controls.ToggleSound = () => sound.Muted = !sound.Muted;
            bindings.Opened += controls.Flush;
            nextWorld.Look = world.Look;
            world = nextWorld;
            bindings.Opened += world.Freeze;
            DrawStage();
            gmLevel = gmCount = "1";
            gmSeed = "411"; gmRolls = "10";
            gmRoom = gmItem = gmFlag = tab = page = 0;
            gmRepeat = gmB = false;
            return true;
        }

        bool DrawGm()
        {
            if (!gmOpen)
            {
                // A full test bag can permanently block an ordinary reward. Keep retry intact and
                // expose only a deliberate discard, never the editor, in this stopped state.
                if (game.Pending && focused && !controls.Paused && Button(402,495,476,"GM  ·  放弃待结算并重置测试角色"))
                {
                    world.Freeze();
                    gmOpen = true;
                    ReviewGm("本场奖励尚未结算。将丢弃当前临时角色的全部进度，回到南门。取消可继续重试结算。",ResetGm);
                    return true;
                }
                return false;
            }
            if (game.Pending && gmApply == null) { CloseGm(); return true; }
            Panel(30,16,1220,688);
            Label(62,33,420,"GM 窗口    /    仅开发版",title);
            Label(495,34,530,$"临时角色  Lv.{game.P.level}     背包 {game.P.inventory.Count}/{game.P.inventoryCapacity}     退出即清空",small);
            if (!focused) { Label(360,298,600,"窗口已失焦，操作暂停。",title); return true; }
            if (gmApply != null)
            {
                Label(190,190,900,"核对操作",title);
                Label(190,252,900,gmPrompt,body,104);
                if (Button(190,403,360,Key(Pause)+"    取消",true)) CancelGmAction();
                else if (Button(729,403,172,"确认执行"))
                {
                    var action = gmApply;
                    CancelGmAction();
                    bool ok = action();
                    gmNotice = gm.Feedback;
                    if (!ok && game.Pending) { game.Message = gmNotice; CloseGm(); }
                    else if (ok && game.InRoom) CloseGm();
                    else world.Sync();
                }
                return true;
            }
            if (Button(1036,30,184,Key(Pause)+"    返回街上")) { CloseGm(); return true; }
            DrawGmActions();
            Label(65,574,1145,gmNotice,body,112);
            return true;
        }

        void GmNumber(int x, int y, int width, ref string value, int digits)
        {
            gmField ??= new GUIStyle(GUI.skin.textField) { font = font, fontSize = 23, alignment = TextAnchor.MiddleCenter };
            value = GUI.TextField(new Rect(x,y,width,50),value,digits,gmField);
        }

        void GmPick(string caption, int y, ref int index, int count)
        {
            Label(65,y+4,115,caption,small);
            if (Button(188,y,70,"上一")) index = (index + count - 1) % count;
            if (Button(265,y,70,"下一")) index = (index + 1) % count;
        }

        void DrawGmActions()
        {
            GmPick("战斗节点",110,ref gmRoom,config.chapterRooms.Length);
            var room = config.chapterRooms[gmRoom];
            string id = room.nodeId;
            Label(350,114,300,id+"  "+room.name);
            string fork = "";
            if (GmPreview.ForkRequired(id))
            {
                if (Button(660,110,167,gmB ? "支路 B" : "支路 A")) gmB = !gmB;
                fork = id.Substring(0,2) + (gmB ? "-B" : "-A");
            }
            else Label(674,114,160,"标准路线",small);
            if (Button(880,110,334,"进入练习   /   不结算",true))
                ReviewGm($"进入 {id}  {room.name}  {fork}。使用当前角色构筑，不改主线进度，不发奖励。", () => gm.Jump(id, fork));

            Label(65,182,115,"起始种子",small);
            GmNumber(188,178,310,ref gmSeed,20);
            Label(520,182,130,"次数 1–100",small);
            GmNumber(660,178,102,ref gmRolls,4);
            if (Button(780,178,167,gmRepeat ? "重复通关" : "首次通关")) gmRepeat = !gmRepeat;
            if (Button(963,178,251,"预览掉落"))
                gmNotice = long.TryParse(gmSeed, out long seed) && int.TryParse(gmRolls, out int rolls)
                    ? gm.Preview(id, fork, seed, rolls, gmRepeat) : "请输入整数种子与次数。";

            Label(65,250,115,"角色等级",small);
            GmNumber(188,246,147,ref gmLevel,3);
            Label(350,250,515,"1–90 级 · 换级归零当前经验，降级清空技能栏",small);
            if (Button(880,246,334,"设置等级"))
            {
                if (int.TryParse(gmLevel, out int level) && level > 0 && level <= config.progression.Length)
                    ReviewGm($"等级调整为 Lv.{level}。当前级经验归零。降级将清空技能栏，卸下两套预设中不符合条件的装备。", () => gm.SetLevel(level));
                else gmNotice = "请输入 1–90 的整数等级。";
            }

            GmPick("物品",314,ref gmItem,config.items.Length);
            var item = config.items[gmItem];
            bool gear = item.kind == "equipment";
            int held = gear ? game.P.inventory.Count(i => i.itemId == item.id) : game.Service.MaterialCount(item.id);
            Label(350,318,400,(gear ? "装备" : "材料")+"  /  "+item.name+"    持有 "+held);
            GmNumber(762,314,130,ref gmCount,5);
            if (Button(913,314,301,"发放物品"))
            {
                if (int.TryParse(gmCount, out int quantity) && quantity > 0 && quantity <= 9999)
                    ReviewGm($"向临时角色发放 {item.name} ×{quantity}。背包空间不足时，整批不发放。", () => gm.Give(item.id, quantity));
                else gmNotice = "请输入 1–9999 的发放数量。";
            }

            if (gm.Discoveries.Length > 0)
            {
                GmPick("事件标记",382,ref gmFlag,gm.Discoveries.Length);
                var clue = gm.Discoveries[gmFlag];
                bool found = game.P.world.discoveredEvents.Contains(clue.id);
                Label(350,386,545,clue.name+"  /  "+clue.id+(found ? "    已发现" : "    未发现"));
                string verb = found ? "取消发现" : "标为已发现";
                if (Button(913,382,301,verb))
                    ReviewGm($"{clue.name} · {verb}。只切换发现标记，不发奖励，不改任务或灯景。", () => gm.ToggleDiscovery(clue.id));
            }

            Label(65,472,790,"每次模拟使用独立样本，种子逐次加一。改动仅在本次运行有效。",small);
            if (Button(913,468,301,"重置测试角色"))
                ReviewGm("清空临时角色的等级、物品、任务和所有测试进度，回到南门。此操作无法撤销。",ResetGm);
            Label(65,535,450,"执行结果",small);
        }
    }
}
#endif
