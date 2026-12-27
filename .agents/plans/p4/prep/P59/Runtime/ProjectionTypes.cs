using System;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;

namespace DnfPixel.Adventure
{
    // Small value adapters for the extracted DrawWarning math. No scene, textures or Unity runtime.
    internal static partial class ReplayProbe
    {
        static class Mathf
        {
            internal static float Min(float a,float b) => Math.Min(a,b);
            internal static float Max(float a,float b) => Math.Max(a,b);
            internal static float Clamp(float v,float a,float b) => Math.Clamp(v,a,b);
            internal static float Abs(float v) => Math.Abs(v);
            internal static float Sqrt(float v) => (float)Math.Sqrt(v);
            internal static int FloorToInt(float v) => (int)Math.Floor(v);
            internal static int CeilToInt(float v) => (int)Math.Ceiling(v);
        }

        readonly struct Color32
        {
            internal readonly byte R,G,B,A;
            internal Color32(byte r,byte g,byte b,byte a) => (R,G,B,A)=(r,g,b,a);
        }

        struct Rect
        {
            internal float xMin,yMin,width,height;
            internal float xMax => xMin+width;
            internal float yMax => yMin+height;
            internal (float x,float y) center => (xMin+width*.5f,yMin+height*.5f);
            internal static Rect MinMaxRect(float x,float y,float x2,float y2) =>
                new Rect { xMin=x, yMin=y, width=x2-x, height=y2-y };
        }

        sealed class Mask
        {
            internal readonly Rect Bounds;
            internal readonly string Geometry, Digest;
            internal readonly bool Ellipse;
            internal Mask(Rect bounds,int direction,bool ellipse,int left,int top,int width,int height,
                Color32[] pixels,Color32[] outline)
            {
                Bounds=bounds;
                Ellipse=ellipse;
                Require(pixels.Any(x=>x.A>0) && outline.Any(x=>x.A>0),"empty ground mask");
                string shape = ellipse ? "ellipse" : direction==0 ? "rectangle" : "line";
                Geometry=$"{shape}:{direction}:{bounds.xMin}:{bounds.yMin}:{bounds.xMax}:{bounds.yMax}|crop:{left}:{top}:{width}:{height}";
                Digest=Convert.ToHexString(SHA256.HashData(MemoryMarshal.AsBytes(pixels.Concat(outline).ToArray().AsSpan())));
            }

            // A warning is the entire projected path, never a claim of contact on a particular tick.
            internal bool Covers(float x,float y)
            {
                float u=(x-Bounds.center.x)/(Bounds.width*.5f), v=(y-Bounds.center.y)/(Bounds.height*.5f);
                return Ellipse ? u*u+v*v<=1 : Math.Max(Math.Abs(u),Math.Abs(v))<=1;
            }
        }
    }
}
