#if DEVELOPMENT_BUILD && P106_STONE_SAMPLES
using DnfPixel.P106;
using DnfPixel.Input;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        StoneWorkshop stoneWorkshop;
        bool StoneButton => !danger && !game.InRoom && !game.Pending && !game.Cleared && world.Party == null
            && !world.Departing && !game.Trail.Active;

        bool StonePauseKey(InputActionId key, int delta)
        {
            if (stoneWorkshop != null)
            {
                if (key != InputActionId.None)
                {
                    stoneWorkshop.Key(key);
                    if (stoneWorkshop.Closed) stoneWorkshop = null;
                    Fence();
                }
                return true;
            }
            if (!StoneButton) return false;
            if (delta != 0)
            {
                int count = PauseCount + 1;
                pauseRow = (pauseRow + delta + count) % count;
                return true;
            }
            if (key != InputActionId.Interact || pauseRow != PauseCount) return false;
            OpenStoneWorkshop();
            return true;
        }

        void OpenStoneWorkshop()
        {
            stoneWorkshop = new StoneWorkshop(samples:true);
            pauseRow = 0;
            Fence();
        }

        bool StonePauseHud()
        {
            if (stoneWorkshop == null)
            {
                if (!StoneButton) return false;
                Panel(936,185,302,73);
                if (!Button(950,196,274,"护石工坊 · 样品",pauseRow == PauseCount)) return false;
                OpenStoneWorkshop();
                return true;
            }
            Panel(38,20,1204,678);
            foreach (var item in stoneWorkshop.Draw(NavHelp))
            {
                if (item.Id == null)
                {
                    Label(item.X,item.Y,item.W,item.Text,item.Y == 39 ? title : small,50);
                    continue;
                }
                if (!Button(item.X,item.Y,item.W,(item.Focus ? "› " : "") + item.Text,item.Selected || item.Focus)) continue;
                stoneWorkshop.Press(item.Id);
                if (stoneWorkshop.Closed) stoneWorkshop = null;
                Fence();
                return true;
            }
            return true;
        }
    }
}

#if UNITY_2022_3 && !NET5_0_OR_GREATER
// The Windows64 candidate profile predates the C# 9 record marker used by P104.
namespace System.Runtime.CompilerServices { internal static class IsExternalInit { } }
#endif
#endif
