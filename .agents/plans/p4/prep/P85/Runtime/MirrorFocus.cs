using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal interface IMirrorFence { void ClearEdges(); }

    public sealed partial class M4Game
    {
        sealed partial class MirrorVisit : IMirrorFence
        {
            bool backClick, retryWriteClick;

            void IMirrorFence.ClearEdges()
            {
                backClick = retryWriteClick = interact = attack = false;
                clock.Clear();
            }

            bool RetryWrite()
            {
                bool pressed = retryWriteClick || hud.keys.IsPressed(Interact);
                retryWriteClick = false;
                return pressed;
            }

            // A binding overwrite may leave a player with no Interact or Pause key.
            // Queue menu clicks for the next simulation step, never settle or exit during repaint.
            void DrawExitHelp(bool blocked)
            {
                bool missing = hud.keys.Profile.GetKey(Interact) == InputKey.None;
                if (blocked)
                {
                    if (hud.Button(506,646,268,"重试保存纪念",true)) retryWriteClick = true;
                    return;
                }
                if (!missing && hud.keys.Profile.GetKey(Pause) != InputKey.None) return;
                hud.Panel(18,112,1244,64);
                hud.Label(40,122,920,missing ? "交互键未绑定，请先返回并在设置中改键。" : "暂停键未绑定，可点击右侧按钮结束练习。",hud.small);
                if (hud.Button(1010,119,224,hud.world.Quay==null ? "返回道场" : "返埠")) backClick = true;
            }
        }
    }
}
