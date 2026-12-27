// Headless rendering sink. All simulation, move selection, timings and cues use the actual C#.
using System;
using System.Collections.Generic;
using System.Text.Json;
namespace UnityEngine
{
    public class Object
    {
        public static implicit operator bool(Object value) => value != null;
        public static void Destroy(Object value) { }
    }
    public class GameObject : Object
    {
        public readonly Transform transform = new Transform();
        public GameObject(string name) { transform.gameObject = this; }
        public T AddComponent<T>() where T:new() => new T();
    }
    public class Transform : Object
    {
        public GameObject gameObject;
        public Vector3 position;
        public void SetParent(Transform parent, bool world) { }
    }
    public class SpriteRenderer
    {
        public readonly static List<SpriteRenderer> All = new List<SpriteRenderer>();
        public SpriteRenderer() { All.Add(this); }
        public Transform transform = new Transform();
        public bool enabled, flipX;
        public int sortingOrder;
        public Sprite sprite;
    }
    public class Sprite : Object
    {
        public Rect rect;
        public static Sprite Create(Texture2D atlas, Rect r, Vector2 p, int unit, int ex, SpriteMeshType m) => new Sprite { rect=r };
    }
    public record struct Vector2(float x, float y);
    public record struct Vector3(float x, float y, float z);
    public record struct Rect(float x, float y, float width, float height);
    public enum FilterMode { Point }
    public enum SpriteMeshType { FullRect }
    public enum TextureWrapMode { Clamp }
    public class Texture2D : Object
    {
        public int width=2048, height=1024;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
    }
    public class TextAsset : Object { public string text = Resources.json; }
    static class Resources
    {
        public static string json;
        public static T Load<T>(string path) where T:new() => new T();
    }
    static class JsonUtility
    {
        public static T FromJson<T>(string json) => JsonSerializer.Deserialize<T>(json,new JsonSerializerOptions { IncludeFields=true });
    }
    static class Mathf
    {
        public static int RoundToInt(float x) => (int)Math.Round(x);
        public static float Lerp(float a,float b,float x) => a+(b-a)*Math.Clamp(x,0,1);
        public static float Max(float a,float b) => Math.Max(a,b);
    }
}
