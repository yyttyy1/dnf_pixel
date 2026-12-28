using UnityEngine;

namespace DnfPixel.Adventure
{
    // A session choice, independent of TownStyle's five saved town backgrounds.
    internal static class TownLook
    {
        internal static int Index { get; set; }
        internal static readonly string[] Names = { "铜铃青釉", "纸墨游记", "绯红战徽" };
    }

    public sealed partial class M4Game
    {
        bool TownAction(Rect rect, string text, bool selected, bool enabled)
        {
            if (enabled) return TownFrames.Button(rect,text,font,selected,null,17);
            // Disabled commerce actions must not allocate a mouse control or eat input.
            TownFrames.Plate(rect,dark:true);
            TownFrames.ButtonText(TownFrames.ButtonInset(rect),text,font,16,ForgeMuted,dark:true);
            return false;
        }

        bool DrawLookPicker()
        {
            TownFrames.Plate(new Rect(241,548,798,76),true);
            TownFrames.Text(new Rect(258,560,134,52),"界面",font,24,Gold,TextAnchor.MiddleCenter);
            for (int i = 0; i < TownLook.Names.Length; i++)
            {
                var rect = new Rect(402 + i * 197,561,186,50);
                if (!TownFrames.Button(rect,TownLook.Names[i],font,TownLook.Index == i)) continue;
                if (TownLook.Index != i)
                {
                    TownLook.Index = i;
                    game.Sound("UiConfirm");
                }
                return true;
            }
            return false;
        }

        // Reuse the same 40px pictograms as the street. Keep keyboard hints as text.
        void TownHeading(int x, int y, int width, string icon, string text)
        {
            GUI.DrawTexture(new Rect(x,y+4,40,40),TownGlyphs.Get(icon));
            TownFrames.Text(new Rect(x+52,y,width-52,48),text,font,28,Gold);
        }
    }
}
