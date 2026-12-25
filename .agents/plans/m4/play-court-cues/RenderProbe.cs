// Test-only capture of positions, pixels and resource lifetime. No Unity process or player.
using System;
using System.Collections.Generic;

namespace UnityEngine
{
    public class Object
    {
        public bool destroyed;
        public static implicit operator bool(Object o) => o != null && !o.destroyed;
        public static void Destroy(Object o)
        {
            if (!o) throw new Exception("duplicate release");
            o.destroyed = true;
        }
    }

    public class GameObject : Object
    {
        public readonly string name;
        public readonly Transform transform;
        public bool activeSelf = true;
        public GameObject(string name) { this.name = name; transform = new Transform { gameObject = this }; }
        public void SetActive(bool active) => activeSelf = active;
        public T AddComponent<T>() where T: SpriteRenderer, new() => new T { transform = transform };
    }

    public class Transform : Object
    {
        public GameObject gameObject;
        public Vector3 position;
        public Transform parent;
        public void SetParent(Transform p, bool world) => parent = p;
    }

    public class SpriteRenderer : Object
    {
        public static readonly List<SpriteRenderer> All = new List<SpriteRenderer>();
        public SpriteRenderer() => All.Add(this);
        public Transform transform;
        public Sprite sprite;
        public int sortingOrder;
        public Color color = Color.white;
        public bool flipX, enabled = true;
        public bool Visible => enabled && sprite && transform.parent.gameObject && transform.parent.gameObject.activeSelf;
    }

    public enum TextureFormat { RGBA32 }
    public enum TextureWrapMode { Clamp }
    public enum FilterMode { Point }
    public enum SpriteMeshType { FullRect }
    public class Texture2D : Object
    {
        public string name;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
        public int width, height;
        public Color32[] pixels;
        public Texture2D(int w, int h, TextureFormat format, bool mip)
        {
            if (w <= 0 || h <= 0 || mip) throw new Exception("invalid texture");
            width = w; height = h;
        }
        public void SetPixels32(Color32[] data) => pixels = data;
        public void Apply(bool mip, bool release) { }
    }

    public class Sprite : Object
    {
        public static readonly List<Sprite> All = new List<Sprite>();
        public Texture2D texture;
        public Vector2 pivot;
        public static Sprite Create(Texture2D tex, Rect rect, Vector2 pivot, int ppu, int edge, SpriteMeshType type)
        {
            if (ppu != 32 || tex.pixels.Length != tex.width * tex.height) throw new Exception("pixel grid");
            var sprite = new Sprite { texture = tex, pivot = pivot };
            All.Add(sprite);
            return sprite;
        }
    }

    public struct Rect { public Rect(int x, int y, int w, int h) {} }
    public struct Vector2
    {
        public float x, y;
        public Vector2(float x, float y) { this.x = x; this.y = y; }
    }
    public struct Vector3
    {
        public float x, y, z;
        public Vector3(float x, float y, float z) { this.x = x; this.y = y; this.z = z; }
    }
    public struct Color32
    {
        public byte r, g, b, a;
        public Color32(byte r, byte g, byte b, byte a) { this.r = r; this.g = g; this.b = b; this.a = a; }
    }
    public struct Color
    {
        public float r, g, b;
        public Color(float r, float g, float b) { this.r = r; this.g = g; this.b = b; }
        public static Color white => new Color(1, 1, 1);
        public static Color Lerp(Color a, Color b, float t) => new Color(a.r + t * (b.r - a.r),
            a.g + t * (b.g - a.g), a.b + t * (b.b - a.b));
    }
    public static class Mathf
    {
        public static float Round(float f) => MathF.Round(f);
        public static float Abs(float f) => MathF.Abs(f);
        public static float Sqrt(float f) => MathF.Sqrt(f);
        public static float Min(float a, float b) => MathF.Min(a, b);
        public static float Max(float a, float b) => MathF.Max(a, b);
        public static int FloorToInt(float f) => (int)MathF.Floor(f);
        public static int CeilToInt(float f) => (int)MathF.Ceiling(f);
    }
}
