// Mono-only test doubles. This file stays outside Assets; check.py also compiles the
// unmodified renderer with the real Unity player references, separately from this test.
using System;
using System.Collections.Generic;
using System.IO;
using System.Web.Script.Serialization;
using DnfPixel.Adventure;
using UnityEngine;
using UnityEngine.Rendering;
using Status = DnfPixel.Adventure.LayeredHeroSprites.DrawStatus;

namespace UnityEngine
{
    class Object
    {
        public bool destroyed;
        public static implicit operator bool(Object o) => o != null && !o.destroyed;
        public static void Destroy(Object o)
        {
            if (!o || o is Texture2D || o is TextAsset) throw new Exception("invalid destruction");
            o.destroyed = true;
            if (o is Sprite) Sprite.alive--;
        }
    }
    class Component : Object
    {
        public GameObject gameObject;
        public Transform transform => gameObject.transform;
    }
    class GameObject : Object
    {
        public static readonly List<Component> Created = new List<Component>();
        public bool active = true;
        public int layer;
        public readonly Transform transform = new Transform();
        public GameObject(string name) { transform.gameObject = this; }
        public T AddComponent<T>() where T : Component, new()
        {
            T value = new T { gameObject = this };
            Created.Add(value);
            return value;
        }
        public void SetActive(bool on) => active = on;
    }
    class Transform : Component
    {
        public Transform parent;
        public Vector3 localPosition;
        public void SetParent(Transform t, bool world) => parent = t;
    }
    struct Vector2 { public static Vector2 zero => default; }
    struct Vector3
    {
        public float x, y, z;
        public Vector3(float x, float y, float z) { this.x = x; this.y = y; this.z = z; }
    }
    struct Rect { public Rect(int x, int y, int w, int h) { } }
    enum SpriteMeshType { FullRect }
    class Sprite : Object
    {
        public static int alive;
        public static Sprite Create(Texture2D t, Rect r, Vector2 v, int ppu, int border, SpriteMeshType mesh)
        {
            if (!t || ppu != 32 || border != 0) throw new Exception("wrong pixel geometry");
            ++alive;
            return new Sprite();
        }
    }
    class SpriteRenderer : Component
    {
        public bool flipX, enabled = true;
        public int sortingLayerID, sortingOrder, color;
        public Sprite sprite;
    }
    class Texture2D : Object { public int width, height; }
    class TextAsset : Object { public string text; }
    static class JsonUtility
    {
        public static T FromJson<T>(string value) => new JavaScriptSerializer().Deserialize<T>(value);
    }
    static class Resources
    {
        public static string root;
        public static bool wrongSize;
        public static T Load<T>(string path) where T : Object
        {
            var file = Path.Combine(root, path.Substring("P4/j49/".Length));
            if (typeof(T) == typeof(TextAsset)) return new TextAsset { text = File.ReadAllText(file + ".json") } as T;
            var data = File.ReadAllBytes(file + ".png");
            return new Texture2D { width = wrongSize ? 1 : data[18]*256+data[19], height = data[22]*256+data[23] } as T;
        }
    }
}

namespace UnityEngine.Rendering
{
    class SortingGroup : Component { public int sortingLayerID, sortingOrder; }
}

class Replay
{
    static void Check(bool ok, string why) { if (!ok) throw new Exception(why); }
    static void Main(string[] args)
    {
        Resources.root = args[0];
        var body = new GameObject("hero").AddComponent<SpriteRenderer>();
        body.sortingOrder = 704;
        body.sortingLayerID = 5;
        body.color = 17;
        body.sprite = new Sprite();
        var old = body.sprite;
        using (var sprites = new LayeredHeroSprites(body.transform, body))
        {
            var g = (SortingGroup)GameObject.Created[1];
            var layers = GameObject.Created.GetRange(2, 5).ConvertAll(o => (SpriteRenderer)o);
            var torso = layers[0];
            var blade = layers[2];
            var fingers = layers[4];
            bool Slash(int frame, int face = 1, string visual = "worn_sword", string sleeve = "base") =>
                sprites.TryDraw("swordsman", "X", frame, face, visual, sleeve);
            Check(Slash(0) && blade.sortingOrder < torso.sortingOrder, "blade behind");
            Check(Slash(17) && !body.enabled && g.gameObject.active && g.sortingOrder == 704 &&
                  g.sortingLayerID == 5 && g.transform.parent == body.transform, "x249 sort group");
            Check(blade.sortingOrder > torso.sortingOrder && blade.sortingOrder < fingers.sortingOrder,
                  "blade in front under hands");
            var x = blade.transform.localPosition.x;
            var first = layers.ConvertAll(l => l.sprite);
            for (int i = 0; i < 20; ++i) Check(Slash(17, -1), "frozen");
            Check(layers.TrueForAll(l => !l.enabled || l.flipX && l.color == 17) &&
                  x == -blade.transform.localPosition.x && first[2] == blade.sprite, "frozen mirror");
            Check(Slash(17, -1, "tempered_blade"), "swap weapon");
            for (int i = 0; i < layers.Count; ++i)
                Check((layers[i].sprite == first[i]) == (i != 2), "weapon affected layer " + i);
            var second = blade.sprite;
            Check(Slash(17, -1, "tempered_blade", "sleeve") && first[0] == torso.sprite &&
                  second == blade.sprite && first[4] == fingers.sprite &&
                  (first[1] != layers[1].sprite || first[3] != layers[3].sprite), "sleeve swap");
            Check(Slash(17, 1, "none") && !blade.enabled && !blade.sprite && torso.enabled &&
                  sprites.Status == Status.Drawn, "empty hand");
            Check(!Slash(99) && !body.enabled && body.sprite == old && !g.gameObject.active &&
                  sprites.Status == Status.MissingPose, "missing pose must not resurrect previous sword");
            sprites.Hide();
            Check(body.enabled && !g.gameObject.active, "explicit compatible composite");
            Check(Slash(17) && Slash(17, 1, "worn_staff") && !body.enabled && g.gameObject.active &&
                  !blade.enabled && !blade.sprite && torso.sprite == first[0] &&
                  sprites.Status == Status.UnarmedFallback, "missing weapon keeps unarmed pose");
            Check(Slash(17) && !Slash(17, 1, "worn_sword", "unknown") && !body.enabled &&
                  sprites.Status == Status.MissingBodyOrSleeve && !g.gameObject.active, "unknown sleeve");
            bool Key(string clip, int side) => sprites.TryDraw("summoner", clip, 0, side, "worn_staff", "base");
            Check(Key("walk", 1), "right walk");
            var right = torso.sprite;
            Check(Key("walk", -1) && right != torso.sprite && !torso.flipX && !blade.flipX, "authored left");
            Check(Key("idle", 1), "right idle");
            var idle = torso.sprite;
            Check(Key("idle", -1) && idle == torso.sprite && !torso.flipX, "shared idle");
            sprites.Hide();
            Check(body.enabled && !g.gameObject.active, "hide");
            Check(Key("run", 1), "restore");
            sprites.Dispose();
            Check(!g.gameObject && body.enabled && !Slash(17) && Sprite.alive == 0, "dispose");
        }
        Resources.wrongSize = true;
        using (var bad = new LayeredHeroSprites(body.transform, body))
            Check(!bad.TryDraw("swordsman", "X", 17, 1, "worn_sword", "base") && !body.enabled &&
                  body.sprite == old && Sprite.alive == 0, "bad texture");
        Console.WriteLine("PASS Mono doubles: group, layer order, freeze, swaps, empty, fallback, sides, disposal");
    }
}
