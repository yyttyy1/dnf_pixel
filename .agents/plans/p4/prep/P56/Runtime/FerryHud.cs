using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas
    {
        // Keep the destination on the deck legible even when the caption sits above the roofline.
        static void DrawFerryPointer()
        {
            const int x = 2 * FerryBoard.X, y = 2 * FerryBoard.Y;
            var old = GUI.color;
            for (int pass = 0; pass < 2; pass++)
            {
                int edge = pass == 0 ? 2 : 0;
                GUI.color = pass == 0 ? new Color32(55,36,47,240) : new Color32(130,242,202,255);
                void Dot(int dx, int dy) => GUI.DrawTexture(new Rect(x+dx-3-edge,y+dy-3-edge,6+2*edge,6+2*edge),Texture2D.whiteTexture);
                for (int n = 0; n < 5; n++) Dot(0, -88 + 14*n);
                for (int n = -4; n <= 4; n++) Dot(n*4, -4 - 4*System.Math.Abs(n));
            }
            GUI.color = old;
        }
    }

    public sealed partial class M4Game
    {
        // Each release contributes one independent partial. A missing provider adds no menu row.
        partial void RegisterMist();
        partial void RegisterLantern();
        partial void RegisterMirror();
        partial void ReadLanternOrder(ref bool kiteFirst);
        void AttachFerries()
        {
            // Optional registration must never prevent the original quay from loading.
            try { RegisterMist(); } catch (System.Exception) { Debug.LogWarning("雾渡暂时停航。"); }
            try { RegisterLantern(); } catch (System.Exception) { Debug.LogWarning("巡灯街暂时停航。"); }
            try { RegisterMirror(); } catch (System.Exception) { Debug.LogWarning("双影馆暂时停航。"); }
            world.PreferKite = () => { bool kite = false; ReadLanternOrder(ref kite); return kite; };
        }

        void FerrySignHud()
        {
            // Above the walker; the only clickable sign is the near-field prompt in QuayHud.
            const int x = 2 * FerryBoard.X, y = 2 * FerryBoard.Y;
            Panel(x - 53, y - 147, 106, 40);
            Label(x - 35, y - 147, 90, "摆渡牌", world.Near == FerryBoard.Site ? small : body, 40);
        }

        void DrawFerryMenu()
        {
            var rows = world.Ferries;
            int selected = world.FerryRow;
            var route = rows[selected];
            Panel(164, 97, 952, 526);
            Label(210, 124, 680, "候钟埠   /   摆渡牌", title);
            for (int i = 0; i < rows.Count; i++)
                if (Button(210, 212 + 71*i, 286, rows[i].Label, selected == i))
                { world.PickFerry(i); return; }
            Label(538, 195, 518, route.Hint, body, 110);
            for (int i = 0; i < route.Options.Length; i++)
                if (Button(538 + 267*(i%2), 321 + 66*(i/2), 248, route.Options[i], world.FerryOption == i))
                { world.PickFerryOption(i); return; }
            if (Button(538, 477, 248, "确认前往", true)) { world.DecideFerry(true); return; }
            if (Button(805, 477, 248, "留在埠内")) { world.DecideFerry(false); return; }
            Label(210, 555, 868, Key(MoveUp)+" / "+Key(MoveDown)+" 换地点    "+
                Key(MoveLeft)+" / "+Key(MoveRight)+" 换选项    "+Key(Interact)+" 确认    "+Key(Pause)+" 返回", small);
        }
    }
}
