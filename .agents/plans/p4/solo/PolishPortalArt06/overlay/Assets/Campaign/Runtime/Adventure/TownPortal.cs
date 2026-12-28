using System;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas
    {
        Texture2D gateImage;

        // Ground only: no text or vertical beam between the walker and the street.
        void DrawGate(TownWalkV02.Window f)
        {
            var r = new Rect(2 * (TownWalkV02.GateX - f.X - TownPortal.X),
                2 * (TownWalkV02.GateY - f.Y - TownPortal.Y), 2 * TownPortal.W, 2 * TownPortal.H);
            if (r.x >= 1280 || r.y >= 720 || r.xMax <= 0 || r.yMax <= 0) return;
            if (!gateImage)
            {
                gateImage = new Texture2D(TownPortal.W, TownPortal.H, TextureFormat.RGBA32, false)
                { name = "BellGate", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
                gateImage.SetPixels32(TownPortal.Paint());
                gateImage.Apply(false, true);
            }
            var tint = GUI.color;
            var glow = tint;
            glow.a *= TownPortal.Breath(Time.unscaledTimeAsDouble);
            GUI.color = glow;
            GUI.DrawTexture(r, gateImage);
            GUI.color = tint;
        }
    }

    internal static class TownPortal
    {
        const int Rx = TownWalkV02.GateRadiusX, Ry = TownWalkV02.GateRadiusY;
        internal const int X = Rx+10, Y = Ry+5, W = X*2+1, H = Y*2+1;

        // The ellipse never expands. Only the light breathes, on a slow three-second loop.
        internal static float Breath(double t) => .88f + .10f * (float)Math.Sin(t * (Math.PI*2/3));

        internal static Color32[] Paint()
        {
            var image = new Color32[W*H];
            for (int y = -Y; y <= Y; ++y)
            for (int x = -X; x <= X; ++x)
            {
                double d = Math.Sqrt(x*x/(double)(Rx*Rx) + y*y/(double)(Ry*Ry));
                if (d > 1.17) continue;
                image[(Y-y)*W+X+x] = d > 1.055 ? new Color32(46, 138, 150, (byte)((1.17-d)*740)) :
                    d > 1.012 ? new Color32(32, 108, 127, 162) :
                    d > .958 ? new Color32(199, 255, 248, 245) :
                    d > .891 ? new Color32(85, 226, 225, 171) :
                    new Color32(65, 205, 213, (byte)(35 + 90*d*d*d));
            }
            return image;
        }
    }
}
