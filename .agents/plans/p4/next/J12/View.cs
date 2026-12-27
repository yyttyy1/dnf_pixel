// Headless renderer probe: execute the actual TideHud / RiftCues against an in-memory
// texture sink; this does not simulate font metrics, blending or Unity's draw order.
using System;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Input;
using DnfPixel.Combat;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        readonly Color Jade = Color.white, Gold = Color.white;
        readonly int small = 1, body = 2;
        string hint;
        string Key(InputActionId action) => action == InputActionId.Break ? "V" : throw new Exception("unexpected binding");
        void Panel(int x,int y,int w,int h) { if(y<142 || y+h>205) throw new Exception("HUD overlap"); }
        void Label(int x,int y,int w,string text,int style) { hint = text; }
        public string Read(BattleSimulation b) { hint=""; ShowBoss3(b); return hint; }
    }
}

namespace UnityEngine
{
    public class Object
    {
        bool removed;
        public static implicit operator bool(Object o) => o != null && !o.removed;
        public static void Destroy(Object o) { o.removed=true; }
    }
    public class Component : Object
    {
        public GameObject gameObject;
        public Transform transform => gameObject.transform;
        public T GetComponent<T>() where T:Component,new() => gameObject.AddComponent<T>();
    }
    public class GameObject : Object
    {
        public readonly string name;
        public Transform transform;
        bool active=true;
        public bool Visible => this && active && (transform.parent == null || transform.parent.gameObject.Visible);
        public GameObject(string n) { name=n; transform=AddComponent<Transform>(); }
        public void SetActive(bool value) { active=value; }
        public T AddComponent<T>() where T:Component,new() => new T { gameObject=this };
    }
    public class Transform : Component
    {
        public Transform parent;
        public Vector3 position,localScale;
        public void SetParent(Transform p,bool world) { parent=p; }
    }
    public class SpriteRenderer : Component
    {
        public static readonly List<SpriteRenderer> All = new();
        public static IEnumerable<SpriteRenderer> Seen(string name) => All.Where(r=>r.enabled && r.gameObject.name==name && r.gameObject.Visible);
        public SpriteRenderer() { All.Add(this); }
        public Sprite sprite;
        public bool enabled=true;
        public Color color;
        public int sortingOrder;
    }
    public class TextMesh : Component
    {
        public Font font;
        public int fontSize;
        public float characterSize;
        public TextAnchor anchor;
        public TextAlignment alignment;
        public string text;
        public Color color;
    }
    public enum TextAnchor { MiddleCenter }
    public enum TextAlignment { Center }
    public class Font : Object { public object material; public static Font CreateDynamicFontFromOSFont(string[] names,int size)=>new(); }
    public class MeshRenderer : Component { public int sortingOrder; public object sharedMaterial; }
    public enum FilterMode { Point }
    public enum TextureWrapMode { Clamp }
    public enum TextureFormat { RGBA32 }
    public enum SpriteMeshType { FullRect }
    public class Resources
    {
        public static T Load<T>(string path) where T:class
        {
            byte[] raw=System.IO.File.ReadAllBytes("Assets/Resources/"+path+".png");
            int size(int n)=>System.Buffers.Binary.BinaryPrimitives.ReadInt32BigEndian(raw.AsSpan(n,4));
            return new Texture2D(size(16),size(20),TextureFormat.RGBA32,false) as T;
        }
    }
    public class Texture2D : Object
    {
        public static Texture2D whiteTexture;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
        public readonly int width,height;
        public Color32[] Pixels;
        public Texture2D(int w,int h,TextureFormat f,bool mip) { width=w; height=h; }
        public void SetPixels32(Color32[] data) { Pixels=data; }
        public void Apply(bool update,bool read) { }
    }
    public class Sprite : Object
    {
        public Texture2D texture;
        public Rect rect;
        public static Sprite Create(Texture2D t,Rect r,Vector2 pivot,float ppu,uint ext,SpriteMeshType mesh)
        {
            if (ppu!=32 || r.x<0 || r.y<0 || r.x+r.width>t.width || r.y+r.height>t.height) throw new Exception("sprite crop");
            return new Sprite {texture=t,rect=r};
        }
    }
    public readonly record struct Rect(float x,float y,float width,float height);
    public readonly record struct Vector2(float x,float y);
    public readonly record struct Vector3(float x,float y,float z);
    public readonly record struct Color32(byte r,byte g,byte b,byte a);
    public readonly record struct Color(float r,float g,float b,float a=1)
    {
        public static Color white=>new(1,1,1);
        public static implicit operator Color(Color32 c)=>new(c.r/255f,c.g/255f,c.b/255f,c.a/255f);
        public static Color Lerp(Color a,Color b,float t)=>new(a.r+(b.r-a.r)*t,a.g+(b.g-a.g)*t,a.b+(b.b-a.b)*t);
    }
    public static class GUI { public static Color color; public static void DrawTexture(Rect r,Texture2D t) { } }
    public static class Mathf
    {
        public static float Min(float x,float y)=>Math.Min(x,y);
        public static float Max(float x,float y)=>Math.Max(x,y);
        public static float Clamp(float x,float a,float b)=>Math.Clamp(x,a,b);
        public static float Clamp01(float x)=>Clamp(x,0,1);
        public static float Round(float x)=>MathF.Round(x);
        public static float Sqrt(float x)=>MathF.Sqrt(x);
        public static int CeilToInt(float x)=>(int)MathF.Ceiling(x);
        public static int FloorToInt(float x)=>(int)MathF.Floor(x);
    }
}
