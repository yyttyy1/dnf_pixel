using DnfPixel.LanternWalk;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        LanternTown lantern;
        int lanternNotice = -1;
        internal LanternTown Festival => Sides == null ? null : lantern != null && lantern.Owns(Sides)
            ? lantern : (lantern = new LanternTown(Sides));

        void OfferLantern()
        {
            if (Sides == null || Sides.Pending || !EchoLedger.Open(P)) return;
            lanternNotice = dialog.Count;
            dialog.Add((Festival.Accepted ? "百工灯会 · " + Festival.Target : "百工灯会 · 严砧和青棠的委托",
                "预览两种花灯。到南街阵，经候钟埠摆渡牌去巡灯街。", -1, 0));
        }

        void EndLantern()
        {
            lanternNotice = -1;
            lantern?.Close();
        }

        // The original site router handles rebinding, simultaneous buttons, pause and pointer selection.
        bool PickLantern(int index)
        {
            if (ActiveSite != "notice_board" || (lanternNotice != index && lantern?.Open != true)) return false;
            var f = Festival;
            if (f == null || Sides.Pending || !EchoLedger.Open(P)) { CloseSite(); return true; }
            void Done(string text)
            {
                Sound("UiConfirm");
                Refresh();
                Message = text;
            }
            if (!f.Open)
            {
                if (!f.Begin()) { CloseSite(); return true; }
                lanternNotice = -1;
                index = 0;
            }
            else if (f.Decorating)
            {
                switch (index)
                {
                    case 0: f.CycleScene(); break;
                    case 1: f.ToggleSuit(); break;
                    case 2:
                        if (f.Save()) { Done("暮铃镇 · " + f.Draft + "。随时可回公告栏更换。"); return true; }
                        break;
                    default: CloseSite(); return true;
                }
            }
            else
            {
                switch (index)
                {
                    case 0: f.ToggleOrder(); break;
                    case 1:
                        if (f.Accept()) Done("巡灯 · " + f.Target + "。经南街阵，到候钟埠摆渡牌出发。");
                        return true;
                    case 2: f.ToggleSuit(); break;
                    case 3 when f.Unlocked: f.Decorate(); index = 0; break;
                    default: CloseSite(); return true;
                }
            }
            dialog.Clear();
            void Row(string label, string hint) => dialog.Add((label, hint, -1, 0));
            if (f.Decorating)
            {
                Row("换花灯   /   " + LanternTown.Name(f.Scene), "关灯、铜叶、纸鸢依次切换。只换街饰，原来的路灯依旧。");
                Row("青棠   /   " + LanternTown.Outfit(f.Suit), "常装与节装可单独选。关掉花灯，也能穿节装。");
                Row((f.Failed ? "重试   /   " : "保存   /   ") + f.Draft, "确认后为当前角色保存。已接的巡灯顺序不变。");
            }
            else
            {
                Row(f.DraftKite ? "换顺序   /   纸鸢 → 铜叶" : "换顺序   /   铜叶 → 纸鸢",
                    f.DraftKite ? "纸鸢先亮：看风标找偷火的狸。" : "铜叶先亮：借侧光辨出狸的真身。");
                Row(f.Accepted ? "更新巡灯委托" : "接下巡灯委托", "只记下这次顺序。经南街阵去候钟埠，到摆渡牌前还能改选。");
                Row("试穿   /   青棠的" + LanternTown.Outfit(f.Suit), "这里只试穿。完成巡灯后可在公告栏保存节景。");
                if (f.Unlocked) Row("布置暮铃镇", "按已保存的花灯和衣装开始布置，两样都能随时换回。");
            }
            Row("返回街上", "放下预览，保留原来的街景和衣装。");
            dialogIndex = index;
            Sound("UiConfirm");
            return true;
        }
    }

    internal sealed partial class WorldDriver
    {
        internal LanternScene StreetLamps => game.Sides?.State.Scene ?? LanternScene.Off;
        internal bool GuardInFestivalDress => game.Sides?.State.QingTang06A == true;
    }

    public sealed partial class M4Game
    {
        partial void ReadLanternOrder(ref bool kiteFirst) => kiteFirst = game.Festival?.KiteFirst == true;

        partial void FinishLantern(LanternEnding ending, string runId, bool practice, ref bool saved, ref string message)
        {
            saved = false;
            if (game.Festival == null) { message = "巡灯记录暂不可用，请保留本局。"; return; }
            saved = game.Festival.Finish(ending, runId, practice, out message);
        }
    }
}
