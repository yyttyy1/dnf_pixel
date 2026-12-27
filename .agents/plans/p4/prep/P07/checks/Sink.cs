using System;
using System.Collections.Generic;
using System.Text.Json;

namespace UnityEngine
{
    public class Object
    {
        bool gone;
        public static implicit operator bool(Object o) => o != null && !o.gone;
        public static void Destroy(Object o) => o.gone = true;
    }
    public class GameObject : Object
    {
        public readonly Transform transform = new Transform();
        public GameObject(string name) { transform.gameObject = this; }
        public T AddComponent<T>() where T : new() => new T();
    }
    public class Transform : Object
    {
        public GameObject gameObject;
        public Vector3 position;
        public void SetParent(Transform t, bool world) { }
    }
    public class SpriteRenderer
    {
        public static readonly List<SpriteRenderer> All = new List<SpriteRenderer>();
        public SpriteRenderer() { All.Add(this); }
        public Transform transform = new Transform();
        public bool enabled, flipX;
        public int sortingOrder;
        public Sprite sprite;
    }
    public class Sprite : Object
    {
        public static readonly List<Sprite> Created = new List<Sprite>();
        public Rect rect;
        public Vector2 pivot;
        public string key;
        public static Sprite Create(Texture2D t, Rect r, Vector2 p, int unit, int ex, SpriteMeshType mesh)
        {
            if (unit != 32 || r.x < 0 || r.y < 0 || r.x + r.width > t.width || r.y + r.height > t.height)
                throw new Exception("Bad slice");
            var sprite = new Sprite { rect = r, pivot = p, key = t.key };
            Created.Add(sprite);
            return sprite;
        }
    }
    public record struct Vector2(float x, float y);
    public record struct Vector3(float x, float y, float z = 0);
    public record struct Rect(float x, float y, float width, float height);
    public enum FilterMode { Point }
    public enum SpriteMeshType { FullRect }
    public enum TextureWrapMode { Clamp }
    public class Texture2D : Object
    {
        public string key;
        public int width, height;
        public FilterMode filterMode;
        public TextureWrapMode wrapMode;
    }
    public class TextAsset : Object { public string text; }
    static class Resources
    {
        public static readonly Dictionary<string, Object> Files = new Dictionary<string, Object>();
        public static T Load<T>(string path) where T : Object => Files.GetValueOrDefault(path) as T;
    }
    static class JsonUtility
    {
        public static T FromJson<T>(string json)
        {
            try { return JsonSerializer.Deserialize<T>(json, new JsonSerializerOptions { IncludeFields = true }); }
            catch (JsonException e) { throw new ArgumentException("Missing JSON", e); }
        }
    }
}

namespace DnfPixel.Adventure
{
    static class CombatSliceView
    {
        // Capture the logical coordinates immediately before the real view's world conversion.
        public static UnityEngine.Vector3 Position(float x, float y) => new UnityEngine.Vector3(x, y);
    }
}
