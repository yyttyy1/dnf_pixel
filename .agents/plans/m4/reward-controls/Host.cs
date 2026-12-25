// Test-only boundaries. No native Unity, OS input, player files, audio, views or rendering.
using System;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Input
{
    public static class UnityKeyboardAdapter
    {
        public static InputKey Down;
        public static InputKey FromKeyCode(InputKey key) => key;
        public static bool IsDown(InputKey key) => Down == key;
        public static bool IsHeld(InputKey key) => false;
    }
}
namespace DnfPixel.Audio
{
    public class CombatAudio
    {
        public bool Muted;
        public void StopAll() {} public void Swing() {} public void Hit() {} public void Hurt() {}
        public void PerfectCheer() {} public void Interrupt() {} public void WarningCue() {}
        public void ClearRoom() {} public void Defeat() {}
    }
}
namespace DnfPixel.Adventure
{
    public class CombatSliceView
    {
        public CombatSliceView(GameObject g, Sprite a, Sprite b) {}
        public void Draw(BattleSimulation battle, bool paused) {} public void Dispose() {}
        public void SetVisible(bool active) {} public void SetBackdrop(Sprite s) {}
    }
}
namespace UnityEngine
{
    public enum EventType { Repaint, KeyDown }
    public class Event { public static Event current=new Event(); public EventType type; public InputKey keyCode; public void Use() {} }
    public class SerializeField : Attribute {}
    public class DefaultExecutionOrder : Attribute { public DefaultExecutionOrder(int n) {} }
    public class MonoBehaviour
    {
        public GameObject gameObject = new GameObject();
        public T GetComponent<T>() where T:new() => new T();
        public GameObject Instantiate(GameObject g, Transform t) => new GameObject();
        public void StartCoroutine(System.Collections.IEnumerator i) => throw new NotSupportedException();
        public void Destroy(object o) {}
    }
    public class TextAsset { public string text; }
    public class Sprite {}
    public class Camera { public float orthographicSize, aspect=16f/9f; }
    public class SpriteRenderer { public Sprite sprite; public int sortingOrder; public bool enabled; }
    public class Transform { public Vector3 localScale,localPosition; public void SetParent(Transform t,bool b) {} public T[] GetComponentsInChildren<T>(bool b) => Array.Empty<T>(); }
    public class GameObject
    {
        public Transform transform = new Transform();
        public GameObject(string s=null) {} public void SetActive(bool b) {}
        public T AddComponent<T>() where T:new() => new T();
        public T[] GetComponentsInChildren<T>(bool b) => Array.Empty<T>();
    }
    public static class JsonUtility { public static T FromJson<T>(string s) => throw new NotSupportedException(); }
    public static class Debug { public static void LogWarning(string s) {} public static void Log(string s) {} }
    public class WaitForEndOfFrame {}
    public class WaitForSecondsRealtime { public WaitForSecondsRealtime(float s) {} }
    public static class Application { public static void Quit(int n=0) => throw new NotSupportedException(); }
    public static class ScreenCapture { public static void CaptureScreenshot(string s) => throw new NotSupportedException(); }
    public static class Screen { public static int width=1280,height=720; }
    public static class Time { public static float unscaledDeltaTime=1f/60f; public static int frameCount; }
    public static class Mathf { public static float Min(float a,float b)=>Math.Min(a,b); public static float Max(float a,float b)=>Math.Max(a,b); }
    public struct Color { public Color(float r,float g,float b,float a) {} public static Color white=>default; }
    public struct Color32 { public Color32(int r,int g,int b,int a) {} public static implicit operator Color(Color32 c)=>default; }
    public class Font { public static Font CreateDynamicFontFromOSFont(string[] names,int n)=>new Font(); public static implicit operator bool(Font f)=>f!=null; }
    public enum TextureFormat { RGBA32 } public enum FilterMode { Point }
    public enum FontStyle { Normal,Bold } public enum TextAnchor { MiddleCenter }
    public class Texture2D
    {
        public static implicit operator bool(Texture2D t)=>t!=null;
        public FilterMode filterMode;
        public Texture2D(int w,int h,TextureFormat f,bool b) {} public void SetPixel(int x,int y,Color c) {} public void Apply(bool b,bool c) {}
    }
    public struct RectOffset { public RectOffset(int a,int b,int c,int d) {} }
    public struct Rect
    {
        public float x,y,w,h;
        public Rect(float x,float y,float w,float h) { this.x=x; this.y=y; this.w=w; this.h=h; }
        public bool Hit(float px,float py)=>px>=x&&px<x+w&&py>=y&&py<y+h;
        public bool Cross(Rect b)=>x<b.x+b.w&&x+w>b.x&&y<b.y+b.h&&y+h>b.y;
        public override string ToString()=>$"({x},{y},{w},{h})";
    }
    public struct Vector2 {}
    public struct Vector3 { public float x,y; public Vector3(float x,float y,float z) { this.x=x; this.y=y; } }
    public struct Quaternion { public static Quaternion identity=>default; }
    public struct Matrix4x4
    {
        public Vector3 offset,scale;
        public static Matrix4x4 TRS(Vector3 p,Quaternion q,Vector3 s)=>new Matrix4x4 {offset=p,scale=s};
        public Rect Project(Rect r)=>new Rect(offset.x+scale.x*r.x,offset.y+scale.y*r.y,scale.x*r.w,scale.y*r.h);
    }
    public class GUIStyleState { public Color textColor; public Texture2D background; }
    public class GUIStyle
    {
        public int fontSize; public Font font; public FontStyle fontStyle; public bool wordWrap,richText;
        public GUIStyleState normal=new GUIStyleState(),hover=new GUIStyleState(),active=new GUIStyleState();
        public TextAnchor alignment; public RectOffset padding;
        public GUIStyle() {} public GUIStyle(GUIStyle src) {}
    }
    public static class GUI
    {
        public static Matrix4x4 matrix; public static Color color,backgroundColor;
        public static readonly List<(string text,Rect rect)> Buttons=new List<(string,Rect)>(), Labels=new List<(string,Rect)>();
        static float px,py; static int nth;
        public static void Begin(float x=-1,float y=-1,int match=1) { Buttons.Clear(); Labels.Clear(); px=x; py=y; nth=match; }
        public static bool Button(Rect r,string text,GUIStyle s)
        {
            Rect rect=matrix.Project(r);
            Buttons.Add((text,rect));
            return rect.Hit(px,py) && --nth==0;
        }
        public static void Label(Rect r,string text,GUIStyle s) => Labels.Add((text,matrix.Project(r)));
        public static void Box(Rect r,string t,GUIStyle s) {} public static void DrawTexture(Rect r,Texture2D t) {}
        public static Vector2 BeginScrollView(Rect r,Vector2 p,Rect content)=>p; public static void EndScrollView() {}
    }
}
