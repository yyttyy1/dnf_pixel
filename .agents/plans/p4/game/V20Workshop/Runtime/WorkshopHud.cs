using DnfPixel.Input;
using DnfPixel.P106;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        StoneWorkshop stoneWorkshop;
        bool StoneButton => !danger && world.Party == null && !world.TravelOpen && (game.InRoom || !world.AtQuay)
            && game.Stones?.Available(RosterId) == true;

        void OpenStoneWorkshop()
        {
            if (!StoneButton) return;
            stoneWorkshop = game.Stones.Open(RosterId);
            if (stoneWorkshop == null) prefs.Message = "样品暂不可用，请检查另一个窗口是否正在使用。";
            pauseRow = 0;
            Fence();
        }

        void StoneFence()
        {
            if (stoneWorkshop.Closed || !StoneButton) stoneWorkshop = null;
            Fence();
        }

        bool StonePauseKey(InputActionId key, int delta)
        {
            if (stoneWorkshop != null)
            {
                if (!StoneButton) StoneFence();
                else if (key != InputActionId.None) { stoneWorkshop.Key(key); StoneFence(); }
                return true;
            }
            if (!StoneButton)
            {
                if (pauseRow >= PauseCount) pauseRow = 0;
                return false;
            }
            if (delta != 0)
            {
                int count = PauseCount + 1;
                pauseRow = (pauseRow + delta + count) % count;
                return true;
            }
            if (pauseRow != PauseCount) return false;
            if (key == InputActionId.Interact) OpenStoneWorkshop();
            // V15's unextended menu wraps the last row even on an idle frame.
            return key != InputActionId.Pause && key != InputActionId.Mute;
        }

        bool StonePauseHud()
        {
            if (!StoneButton) { stoneWorkshop = null; return false; }
            if (stoneWorkshop == null)
            {
                Panel(936,185,302,73);
                if (!Button(950,196,274,game.InRoom ? "切换护石 · 样品" : "护石工坊 · 样品",pauseRow == PauseCount)) return false;
                OpenStoneWorkshop();
                return true;
            }
            Panel(38,20,1204,678);
            foreach (var item in stoneWorkshop.Draw(NavHelp))
            {
                if (item.Id == null)
                    Label(item.X,item.Y,item.W,item.Text,item.Y == 39 ? title : small,50);
                else if (Button(item.X,item.Y,item.W,(item.Focus ? "› " : "") + item.Text,item.Selected || item.Focus))
                {
                    stoneWorkshop.Press(item.Id);
                    StoneFence();
                    return true;
                }
            }
            return true;
        }
    }
}
