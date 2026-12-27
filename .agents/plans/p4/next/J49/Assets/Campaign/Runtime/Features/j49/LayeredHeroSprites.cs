using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    // One view per actor. All layers consume the caller's already selected frame.
    internal sealed class LayeredHeroSprites : IDisposable
    {
        const string Folder = "P4/j49/";
        const int Body = 0, Back = 1, Weapon = 2, Front = 3, Hands = 4;
        static readonly string[] Names = { "Body", "SleeveBack", "Weapon", "SleeveFront", "Hands" };

        internal enum DrawStatus
        {
            Hidden, Drawn, UnarmedFallback, InvalidInput, MissingAtlas, MissingPose,
            MissingBodyOrSleeve, MissingView, Disposed
        }

        internal DrawStatus Status { get; private set; }

        [Serializable]
        sealed class Page
        {
            public int w = 0, h = 0;
            [NonSerialized] public Texture2D texture;
            [NonSerialized] public bool attempted;
        }

        [Serializable]
        sealed class Cell
        {
            public int page = 0, x = 0, y = 0, w = 0, h = 0, dx = 0, dy = 0;
            [NonSerialized] public Sprite sprite;
        }

        [Serializable]
        sealed class Pose
        {
            public string clip = null;
            public int frame = 0, side = 0, body = 0, hands = 0;
            public int[] back = null, front = null, weapon = null;
            public bool behind = false;
        }

        [Serializable]
        sealed class Atlas
        {
            public int version = 0;
            public string actor = null;
            public string[] weapons = null, sleeves = null;
            public Page[] pages = null;
            public Cell[] cells = null;
            public Pose[] frames = null;
            [NonSerialized] Dictionary<(string, int, int), Pose> poses;

            public static Atlas Load(string actor)
            {
                var asset = Resources.Load<TextAsset>(Folder + actor + "/index");
                if (!asset) return null;
                Atlas a;
                try { a = JsonUtility.FromJson<Atlas>(asset.text); }
                catch (ArgumentException) { return null; }
                if (a == null || a.version != 1 || a.actor != actor || a.frames == null ||
                    a.pages == null || a.cells == null || a.weapons == null || a.sleeves == null) return null;
                a.poses = new Dictionary<(string, int, int), Pose>();
                foreach (var p in a.frames)
                {
                    if (p == null || string.IsNullOrEmpty(p.clip)) return null;
                    var key = (p.clip, p.frame, p.side);
                    if (a.poses.ContainsKey(key)) return null;
                    a.poses.Add(key, p);
                }
                return a;
            }

            bool Resolve(int id, out Cell cell)
            {
                cell = null;
                if (id == -1) return true; // Explicitly transparent, not a missing sprite.
                if (id <= 0 || id > cells.Length) return false;
                cell = cells[id - 1];
                if (cell == null || cell.page < 0 || cell.page >= pages.Length) return false;
                var p = pages[cell.page];
                if (p == null || p.w <= 0 || p.h <= 0 || cell.w <= 0 || cell.h <= 0 ||
                    cell.x < 0 || cell.y < 0 || cell.x > p.w - cell.w || cell.y > p.h - cell.h) return false;
                if (!p.attempted)
                {
                    p.attempted = true;
                    p.texture = Resources.Load<Texture2D>(Folder + actor + "/page" + cell.page);
                }
                if (!p.texture || p.texture.width != p.w || p.texture.height != p.h) return false;
                if (!cell.sprite)
                    cell.sprite = Sprite.Create(p.texture, new Rect(cell.x, cell.y, cell.w, cell.h),
                        Vector2.zero, 32, 0, SpriteMeshType.FullRect);
                return cell.sprite;
            }

            public DrawStatus Prepare(string clip, int frame, int side, string weapon, string sleeve,
                Cell[] next, out bool behind)
            {
                behind = false;
                if (!poses.TryGetValue((clip, frame, side), out var p)) return DrawStatus.MissingPose;
                int w = Array.IndexOf(weapons, weapon), s = Array.IndexOf(sleeves, sleeve);
                if (s < 0 || p.back == null || s >= p.back.Length || p.front == null || s >= p.front.Length ||
                    p.body <= 0 || !Resolve(p.body, out next[Body]) || !Resolve(p.back[s], out next[Back]) ||
                    !Resolve(p.front[s], out next[Front]) || !Resolve(p.hands, out next[Hands]))
                    return DrawStatus.MissingBodyOrSleeve;
                behind = p.behind;
                next[Weapon] = null;
                if (weapon == "none") return DrawStatus.Drawn;
                if (w < 0 || p.weapon == null || w >= p.weapon.Length || p.weapon[w] <= 0 ||
                    !Resolve(p.weapon[w], out next[Weapon]))
                {
                    next[Weapon] = null;
                    return DrawStatus.UnarmedFallback;
                }
                return DrawStatus.Drawn;
            }

            public void Release()
            {
                foreach (var cell in cells)
                    if (cell != null && cell.sprite) Object.Destroy(cell.sprite);
                // Textures and text assets loaded by Resources can be shared by other seats.
            }
        }

        readonly Dictionary<string, Atlas> loaded = new Dictionary<string, Atlas>();
        readonly Cell[] next = new Cell[Names.Length];
        readonly SpriteRenderer[] layers = new SpriteRenderer[Names.Length];
        readonly SpriteRenderer fallback;
        readonly SortingGroup group;
        bool disposed, showing, claimed, restoreEnabled;

        internal LayeredHeroSprites(Transform heroRoot, SpriteRenderer fallback)
        {
            if (!heroRoot || !fallback) throw new ArgumentException("Missing hero root or complete sprite");
            this.fallback = fallback;
            var go = new GameObject("Hero layers");
            go.SetActive(false);
            go.transform.SetParent(heroRoot, false);
            group = go.AddComponent<SortingGroup>();
            for (int i = 0; i < layers.Length; ++i)
            {
                var part = new GameObject(Names[i]);
                part.transform.SetParent(go.transform, false);
                layers[i] = part.AddComponent<SpriteRenderer>();
            }
        }

        // Set the old renderer's full sprite, sort keys and tint first. The old view owns
        // the root's pose, jump and scale. Shadows and combat FX stay outside this group.
        internal bool TryDraw(string actor, string clip, int frame, int facing, string visual, string sleeve)
        {
            if (disposed) return false;
            if (!fallback || !group) return Fail(DrawStatus.MissingView);
            if (!claimed) restoreEnabled = fallback.enabled;
            claimed = true;
            fallback.enabled = false;
            if ((actor != "swordsman" && actor != "summoner") || (facing != -1 && facing != 1) ||
                frame < 0 || string.IsNullOrEmpty(clip) || string.IsNullOrEmpty(sleeve))
                return Fail(DrawStatus.InvalidInput);
            if (!loaded.TryGetValue(actor, out var atlas)) loaded.Add(actor, atlas = Atlas.Load(actor));
            bool sword = actor == "swordsman", flip = sword && facing < 0;
            if (atlas == null) return Fail(DrawStatus.MissingAtlas);
            Status = atlas.Prepare(clip, frame, sword ? 0 : facing, visual, sleeve, next, out bool behind);
            if (Status != DrawStatus.Drawn && Status != DrawStatus.UnarmedFallback) return Fail(Status);
            foreach (var layer in layers) if (!layer) return Fail(DrawStatus.MissingView);

            group.sortingLayerID = fallback.sortingLayerID;
            group.sortingOrder = fallback.sortingOrder;
            for (int i = 0; i < layers.Length; ++i)
            {
                var layer = layers[i];
                var cell = next[i];
                layer.enabled = cell != null;
                if (cell == null) { layer.sprite = null; continue; }
                layer.gameObject.layer = fallback.gameObject.layer;
                layer.sortingOrder = i == Weapon && behind ? -1 : i;
                layer.color = fallback.color;
                layer.flipX = flip;
                if (layer.sprite != cell.sprite) layer.sprite = cell.sprite;
                // Original bottom-left offset and the pixels both mirror around the planted foot.
                layer.transform.localPosition = new Vector3((flip ? -cell.dx : cell.dx) / 32f, cell.dy / 32f, 0);
            }
            if (!showing) group.gameObject.SetActive(true);
            return showing = true;
        }

        bool Fail(DrawStatus status)
        {
            if (showing && group) group.gameObject.SetActive(false);
            showing = false;
            Status = status;
            // An old composite may still show an unequipped weapon. The caller must
            // provide a compatible fallback before explicitly handing visibility back.
            return false;
        }

        internal void Hide()
        {
            if (disposed) return;
            Fail(DrawStatus.Hidden);
            if (claimed && fallback) fallback.enabled = restoreEnabled;
            claimed = false;
        }

        public void Dispose()
        {
            if (disposed) return;
            Hide();
            disposed = true;
            Status = DrawStatus.Disposed;
            if (group) Object.Destroy(group.gameObject);
            foreach (var atlas in loaded.Values) atlas?.Release();
            loaded.Clear();
            Array.Clear(next, 0, next.Length);
        }
    }
}
