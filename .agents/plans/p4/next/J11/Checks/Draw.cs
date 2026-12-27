// Offline recorder, not shipped. Execute the J11 IMGUI and sprite routines without Unity.
using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;
using System;
using System.Collections.Generic;
using System.Linq;

namespace UnityEngine
{
    public record struct Color(float r,float g,float b,float a=1)
    {
        public static Color white = new(1,1,1);
        public static Color operator *(Color a,Color b) => new(a.r*b.r,a.g*b.g,a.b*b.b,a.a*b.a);
        public int[] Bytes() => new[]{(int)(255*r),(int)(255*g),(int)(255*b),(int)(255*a)};
    }
    public readonly record struct Color32(byte R,byte G,byte B,byte A)
    {
        public static implicit operator Color(Color32 c) => new(c.R/255f,c.G/255f,c.B/255f,c.A/255f);
    }
    public record Rect(float x,float y,float w,float h);
    public record Vector2(float x,float y);
    public static class Screen { public const int height = 720; }
    public static class Mathf
    {
        public static float Abs(float v)=>Math.Abs(v);
        public static float Min(float a,float b)=>Math.Min(a,b);
        public static float Clamp(float v,float lo,float hi)=>Math.Clamp(v,lo,hi);
        public static float Clamp01(float v)=>Clamp(v,0,1);
        public static float Sqrt(float v)=>MathF.Sqrt(v);
        public static int CeilToInt(float v)=>(int)Math.Ceiling(v);
    }
    public class Object
    {
        public static implicit operator bool(Object a)=>a!=null;
        public static void Destroy(object a) {}
    }
    public class Transform : Object
    {
        public void SetParent(Transform t,bool b) {}
        public object gameObject;
        public Vector2 position;
    }
    public class GameObject
    {
        public Transform transform = new();
        public GameObject(string s) {}
        public T AddComponent<T>() where T : new() => new();
    }
    public class SpriteRenderer
    {
        public static List<SpriteRenderer> pool = new();
        public SpriteRenderer() { pool.Add(this); }
        public Sprite sprite;
        public int sortingOrder;
        public bool enabled,flipX;
        public Transform transform=new();
    }
    public enum SpriteMeshType { FullRect }
    public enum FilterMode { Point }
    public enum TextureFormat { RGBA32 }
    public enum TextureWrapMode { Clamp }
    public class Sprite : Object
    {
        public Texture2D texture;
        public static Sprite Create(Texture2D t, Rect r,Vector2 p,int a,int b,SpriteMeshType s) => new(){texture=t};
    }
    public class Texture2D
    {
        public static Texture2D whiteTexture;
        public int width,height;
        public string name;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
        public string data;
        public Texture2D(int w,int h,TextureFormat t,bool b){ width=w; height=h; }
        public void SetPixels32(Color32[] pixels)=>data=Convert.ToBase64String(pixels.SelectMany(c=>new[]{c.R,c.G,c.B,c.A}).ToArray());
        public void Apply(bool x,bool y) {}
    }
    public static class GUI
    {
        public static List<object> calls=new();
        public static Color color=Color.white;
        public record Matrix(float m00);
        public static Matrix matrix = new(1);
        public static void DrawTexture(Rect r,Texture2D t) => calls.Add(new {r,rgba=color.Bytes()});
    }
}

namespace DnfPixel.Adventure
{
    class CombatSliceView { public static Vector2 Position(float x,float y)=>new(MathF.Round(x)/32,MathF.Round(y)/32); }
    public sealed partial class M4Game
    {
        readonly MineCues cues = new(new Transform());
        readonly Color Gold=new Color32(255,214,126,255),Jade=new Color32(130,242,202,255),Ink=new Color32(29,28,43,241);
        readonly int body=23;
        readonly Camera stage=new();
        class Camera { public float orthographicSize=672f/64; }
        public string Hint;
        public bool Rebound;
        string Key(InputActionId id) => Rebound ? id switch {InputActionId.Jump=>"V",InputActionId.Guard=>"L",_=>"B"} : InputActionCatalog.Get(id).DefaultKey.ToString();
        void Panel(float x,float y,float w,float h)
        {
            GUI.color=Ink; GUI.DrawTexture(new Rect(x,y,w,h),null);
            GUI.color=Gold; GUI.DrawTexture(new Rect(x,y,w,2),null); GUI.color=Color.white;
        }
        void Label(int x,int y,int w,string text,int size,int h)
        {
            Hint=text;
            GUI.calls.Add(new {r=new Rect(x,y,w,h),text,size});
        }
        public object Capture(BattleSimulation b)
        {
            GUI.calls.Clear(); Hint=null;
            cues.Draw(b,false); ShowBoss2(b);
            var icons=SpriteRenderer.pool.Where(s=>s.enabled).OrderBy(s=>s.sortingOrder).Select(s=>new {
                x=s.transform.position.x*32,y=s.transform.position.y*32,s.flipX,s.sprite.texture.width,s.sprite.texture.height,s.sprite.texture.data,s.sprite.texture.name
            }).ToArray();
            return new {icons,calls=GUI.calls.ToArray()};
        }
    }
}
