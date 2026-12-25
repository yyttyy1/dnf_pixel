using System;
using System.Collections.Generic;

// Test-only drawing sink; contains no enemy, clock, positioning, or battle logic.
namespace UnityEngine
{
    public class Object
    {
        public bool destroyed;
        public static implicit operator bool(Object o) => o != null && !o.destroyed;
        public static void Destroy(Object o) => o.destroyed = true;
    }
    public class Transform : Object
    {
        public Vector3 position;
        public GameObject gameObject;
        public Transform parent;
        public void SetParent(Transform value, bool _) => parent = value;
    }
    public class GameObject : Object
    {
        public Transform transform;
        public GameObject(string _) => transform = new Transform { gameObject = this };
        public T AddComponent<T>() where T : SpriteRenderer,new() => new T { transform = transform };
    }
    public class SpriteRenderer : Object
    {
        public static List<SpriteRenderer> all = new List<SpriteRenderer>();
        public SpriteRenderer() { all.Add(this); }
        public Sprite sprite;
        public Transform transform;
        public int sortingOrder;
        public bool flipX, enabled;
    }
    public class Sprite : Object
    {
        public static List<Sprite> all = new List<Sprite>();
        public Texture2D texture;
        public static Sprite Create(Texture2D texture, Rect rect, Vector2 pivot, float ppu, uint extrude, SpriteMeshType mode)
        {
            if (ppu != 32 || pivot.x != .5f || pivot.y != .5f) throw new Exception("Not centered at 32 PPU");
            var sprite = new Sprite { texture = texture };
            all.Add(sprite);
            return sprite;
        }
    }
    public class Texture2D : Object
    {
        public string name;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
        public int width,height;
        public Color32[] colors;
        public Texture2D(int w, int h, TextureFormat _, bool mipmap) { width = w; height = h; }
        public void SetPixels32(Color32[] data) { colors = data; }
        public void Apply(bool mipmap, bool release) {}
    }
    public enum TextureFormat { RGBA32 }
    public enum SpriteMeshType { FullRect }
    public enum FilterMode { Point }
    public enum TextureWrapMode { Clamp }
    public struct Rect { public Rect(float x, float y, float w, float h) {} }
    public struct Color32
    {
        public byte r,g,b,a;
        public Color32(byte r,byte g,byte b,byte a) { this.r=r; this.g=g; this.b=b; this.a=a; }
    }
    public struct Vector2 { public float x,y; public Vector2(float x,float y) { this.x=x; this.y=y; } }
    public struct Vector3
    {
        public float x,y,z;
        public Vector3(float x,float y,float z) { this.x=x; this.y=y; this.z=z; }
    }
    public static class Mathf
    {
        public static float Abs(float value) => Math.Abs(value);
        public static float Round(float value) => (float)Math.Round(value);
        public static float Sqrt(float value) => (float)Math.Sqrt(value);
        public static int CeilToInt(float value) => (int)Math.Ceiling(value);
    }
}
