// J49's SortingGroup view, adapted for J56 cells and independent F1 back/front light.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    internal sealed class LayeredHeroSprites : IDisposable
    {
        // Combat sprite pixels only. The hero root stays at the combat foot anchor.
        internal const float SwordsmanScale = .68f;
        static readonly string[] Names = { "RearFX", "Body", "SleeveBack", "Weapon", "SleeveFront", "Hands", "FrontFX", "TrailSilhouette", "UnderBladeFX", "TipLight" };
        readonly WornBook book = new WornBook();
        readonly Dictionary<WardrobeMirror.Cell,Sprite> sprites = new Dictionary<WardrobeMirror.Cell,Sprite>();
        readonly SpriteRenderer[] layers = new SpriteRenderer[WornBook.Count];
        readonly SpriteRenderer fallback;
        readonly SortingGroup group;
        readonly BladeMesh[] blade = new BladeMesh[WornBook.Count];
        bool disposed;
        internal string Issue => book.Status == WornBook.Result.Unarmed ? "武器图像缺失" :
            book.Status == WornBook.Result.Missing ? "角色图像缺失" : null;

        internal LayeredHeroSprites(Transform heroRoot, SpriteRenderer fallback)
        {
            if (!heroRoot || !fallback) throw new ArgumentException("Missing hero root or complete sprite");
            this.fallback = fallback;
            fallback.enabled = false;
            fallback.sprite = null;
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

        // The occlusion pass must use exactly the visible pose (including bent sleeves).
        internal Renderer SilhouettePart(int i)
        {
            if (disposed || !group || !group.gameObject.activeSelf || WornBook.IsLight(i)) return null;
            if (layers[i] && layers[i].enabled) return layers[i];
            var mesh = blade[i]?.Renderer;
            return mesh && mesh.enabled ? mesh : null;
        }

        internal bool Draw(WornAppearance worn, string clip, int slot, int face)
        {
            if (disposed || !group) return false;
            if (fallback) { fallback.enabled = false; fallback.sprite = null; }
            if (!fallback || !book.Prepare(worn,clip,slot,face)) return Hide();
            group.sortingLayerID = fallback.sortingLayerID;
            group.sortingOrder = fallback.sortingOrder;
            bool swordsman = worn.Hand.Class == "swordsman";
            bool bend = swordsman && clip != "idle" && clip != "combatIdle" && clip != "town" &&
                book.Status != WornBook.Result.Standing && layers[WornBook.Body] && layers[WornBook.Body].sharedMaterial;
            group.transform.localScale = swordsman ? Vector3.one * SwordsmanScale : Vector3.one;
            var body = book.Source.cells[book.Id[WornBook.Body] - 1];
            var pose = bend ? new BladePose(clip, slot, body) : default;
            // Use the actual hand crop as a shared hinge: hands, equipped blade and both
            // light passes rotate together. Rear-facing foreshortened cuts have no hinge.
            var turn = Quaternion.identity;
            Vector3 hinge = Vector3.zero;
            if (pose.Wrist != 0 && book.Id[5] > 0)
            {
                var hand = book.Source.cells[book.Id[5] - 1];
                float gx = hand.dx + hand.w * .5f;
                hinge = new Vector3(book.Flip ? -gx : gx, hand.dy + hand.h * .5f, 0);
                turn = Quaternion.AngleAxis(book.Flip ? -pose.Wrist : pose.Wrist, Vector3.forward);
            }
            for (int i = 0; i < layers.Length; ++i)
            {
                var layer = layers[i];
                if (!layer) return Hide();
                int id = book.Id[i];
                if (blade[i] != null && (!bend || id < 1)) blade[i].Renderer.enabled = false;
                if (id < 1) { layer.enabled = false; layer.sprite = null; continue; }
                var cell = book.Source.cells[id - 1];
                var texture = book.Source.pages[cell.page].texture;
                int order = book.Order(i);
                Color tint = WornBook.IsLight(i) ? Color.white : fallback.color;
                if (bend && (i == WornBook.Body || i == 2 || i == 4))
                {
                    layer.enabled = false;
                    layer.sprite = null;
                    if (blade[i] == null) blade[i] = new BladeMesh(group.transform, Names[i], layer.sharedMaterial);
                    blade[i].Draw(cell, texture, pose, book.Flip, tint, order, fallback.gameObject.layer, clip, slot);
                    continue;
                }
                if (!sprites.TryGetValue(cell,out var sprite) || !sprite)
                {
                    sprite = Sprite.Create(texture,new Rect(cell.x,cell.y,cell.w,cell.h),Vector2.zero,32,0,SpriteMeshType.FullRect);
                    if (!sprite) return Hide();
                    sprites[cell] = sprite;
                }
                layer.gameObject.layer = fallback.gameObject.layer;
                layer.sortingOrder = order;
                layer.color = tint;
                layer.flipX = book.Flip;
                layer.sprite = sprite;
                layer.enabled = true;
                // Keep the actual atlas tiles (including two-handed grips and weapon variants).
                // Guard glints and the basic slash trail follow the grip; large traversal FX stay at the foot.
                bool held = bend && (i == WornBook.Weapon || i == 5 || clip != "cut" && WornBook.IsLight(i));
                Vector3 origin = new Vector3(book.Flip ? -cell.dx : cell.dx, cell.dy, 0);
                if (held)
                {
                    Vector2 offset = pose.GripMove;
                    origin = hinge + turn * (origin - hinge) + new Vector3(book.Flip ? -offset.x : offset.x, offset.y, 0);
                }
                layer.transform.localRotation = held ? turn : Quaternion.identity;
                layer.transform.localPosition = origin / 32f;
            }
            if (!group.gameObject.activeSelf) group.gameObject.SetActive(true);
            return true;
        }

        // A deliberate star-gate transit must not trigger a fallback to the equipped idle.
        internal void Conceal()
        {
            if (disposed) return;
            if (fallback) { fallback.enabled = false; fallback.sprite = null; }
            foreach (var layer in layers) if (layer) { layer.enabled = false; layer.sprite = null; }
            Hide();
        }

        bool Hide()
        {
            if (group) group.gameObject.SetActive(false);
            return false;
        }

        public void Dispose()
        {
            if (disposed) return;
            disposed = true;
            Hide();
            if (group) Object.Destroy(group.gameObject);
            foreach (var sprite in sprites.Values) if (sprite) Object.Destroy(sprite);
            foreach (var part in blade) if (part != null && part.Mesh) Object.Destroy(part.Mesh);
            sprites.Clear();
        }

        // All separated body pieces sample the same 2D deformation. The atlas keeps the
        // occlusion masks, sleeves, skin tones and weapon variants; no baked composite replaces them.
        readonly struct BladePose
        {
            // Axis landmarks in pixels above the planted foot; the jaw and crown move with the source frame.
            const float Ankle = 9;
            internal const float RearEdge = 3, FrontEdge = 9;
            readonly float hip, neck, headCenter, step, lift, crouch, lean, pitch, waist;
            internal readonly float Wrist;
            internal Vector2 GripMove => new Vector2(Mathf.Round(lean * .68f), Mathf.Round(-crouch));

            // Keys are drawn-pose slots, so paused hit frames and modified segment timings stay in sync.
            // X: coil, transfer to leading foot on 17, blade follow-through, then settle.
            static readonly float[] Basic = {
                0,0,0,0,0, 7,-4,1,3,-2, 10,-7,0,4,-4, 13,-2,5,4,0,
                17,9,15,0,5, 20,9,17,0,8, 25,5,15,0,3, 30,2,6,2,1, 34,0,0,0,0
            };
            // A: load the rear boot, drive a long step into a rising cut and roll back off the heel.
            static readonly float[] Chase = {
                0,0,0,0,0, 4,6,2,5,-4, 6,6,9,6,4, 8,6,23,3,13, 11,5,29,0,17,
                14,2,29,0,14, 17,0,24,0,8, 20,2,14,4,1, 24,0,1,0,0
            };
            // S: hold the raised guard on the rear leg, then stamp and linger on the heavy finish.
            static readonly float[] Break = {
                0,0,0,0,0, 4,5,-2,1,-5, 9,-3,0,3,-15, 12,-4,1,6,-16,
                14,-2,8,7,-9, 16,1,21,4,4, 17,6,27,0,12, 21,7,28,0,15,
                23,5,26,0,13, 25,3,19,1,6, 27,1,6,3,0, 28,0,0,0,0
            };
            static readonly float[] Guard = {
                0,0,0,0,0, 4,4,5,0,-4, 7,5,6,0,-4, 12,4,6,0,-3, 16,0,0,0,0
            };
            static readonly float[] Cross = {
                0,0,0,0,0, 1,2,2,2,0, 3,2,6,3,3, 4,1,8,0,3, 7,1,3,0,0,
                8,3,0,0,-4, 10,5,6,4,2, 12,6,13,0,8, 15,0,2,0,0,
                16,1,2,0,0, 18,2,5,0,-1, 19,2,7,2,2, 20,2,10,0,5,
                22,3,10,0,4, 23,1,4,0,2
            };
            static readonly float[] Equipped = {
                0,0,0,0,0, 2,5,-2,1,-6, 5,3,10,2,5, 7,4,12,0,8,
                9,6,4,2,-4, 11,5,12,0,6, 15,0,0,0,0,
                16,1,0,0,-2, 18,4,4,4,-2, 20,5,15,0,7, 22,3,13,0,6, 25,0,0,0,0,
                26,0,0,0,0, 29,2,2,2,-6, 32,-3,4,3,-7, 34,0,9,5,1,
                35,3,14,3,8, 36,6,19,0,10, 39,5,13,0,6, 42,0,0,0,0,
                43,0,0,0,0, 46,5,2,2,-5, 49,4,13,0,7, 51,6,5,2,-1,
                53,3,14,0,6, 55,6,5,2,-1, 57,5,16,0,8, 62,0,0,0,0
            };

            internal BladePose(string clip, int slot, WardrobeMirror.Cell body)
            {
                float crown = body.dy + body.h;
                bool accent = clip == "A" || clip == "S";
                // Keep low cuffs (y=26) rigid with the wrist; the turn starts at the belt below.
                hip = accent || clip == "cut" ? 26 : 30;
                neck = crown - (accent || clip == "cut" ? 68 : 74);
                // Side-view hair occupies the top 81 px even when the boots extend past it.
                headCenter = clip == "run" ? 27 : body.dx + 40.5f;
                float[] keys = clip == "X" ? Basic : clip == "A" ? Chase : clip == "S" ? Break :
                    clip == "D" ? Guard : clip == "cut" ? Cross : clip == "j14" ? Equipped : null;
                crouch = step = lift = lean = pitch = waist = Wrist = 0;
                if (keys == null) return;
                int i = 0;
                while (i + 5 < keys.Length && keys[i + 5] <= slot) i += 5;
                int next = Mathf.Min(i + 5, keys.Length - 5);
                float t = i == next ? 0 : Mathf.SmoothStep(0, 1, Mathf.InverseLerp(keys[i], keys[next], slot));
                // The low, hand-drawn follow-through already has almost no clearance over the rear boot.
                float deep = Mathf.InverseLerp(124, 116, crown);
                crouch = Mathf.Lerp(keys[i + 1], keys[next + 1], t) * Mathf.Lerp(.8f, -.14f, deep);
                step = Mathf.Lerp(keys[i + 2], keys[next + 2], t) * Mathf.Lerp(.75f, .5f, deep);
                lift = Mathf.Lerp(keys[i + 3], keys[next + 3], t);
                lean = Mathf.Lerp(keys[i + 4], keys[next + 4], t);
                pitch = lean * -.007f;
                // Counter-rotation at the belt keeps the torso from sliding as one block.
                if (accent) waist = -lean * .25f;
                if (clip == "A")
                    Wrist = 21 * Mathf.SmoothStep(0, 1, Mathf.InverseLerp(7, 13, slot)) *
                        Mathf.SmoothStep(0, 1, Mathf.InverseLerp(22, 16, slot));
                if (clip == "S")
                {
                    Wrist = -16 * Mathf.SmoothStep(0, 1, Mathf.InverseLerp(4, 9, slot)) *
                        Mathf.SmoothStep(0, 1, Mathf.InverseLerp(16, 12, slot));
                    // Longest equipped tips dip 2–3 atlas pixels below the foot during follow-through.
                    if (slot >= 18 && slot <= 23)
                        crouch = Mathf.Min(crouch, slot == 18 || slot == 23 ? 0 : slot == 19 || slot == 22 ? -2 : -3);
                }
            }

            internal Vector2 Map(float x, float y)
            {
                if (y >= neck)
                {
                    float head = Mathf.Clamp01((y - neck) / 6);
                    float dx = x - headCenter;
                    return new Vector2(x + GripMove.x + head * (-.15f * dx + lean * .45f),
                        y + GripMove.y + head * (pitch * dx - (y - neck) * .07f));
                }
                if (y >= hip) return new Vector2(x + GripMove.x, y + GripMove.y);
                float floorT = Mathf.InverseLerp(hip, Ankle, y);
                float front = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(RearEdge, FrontEdge, x));
                float footDx = step * front;
                float kneePush = (Mathf.Max(crouch, 0) * .33f + waist) * (1 - Mathf.Abs(floorT * 2 - 1));
                return new Vector2(x + Mathf.Lerp(GripMove.x, footDx, floorT) + kneePush,
                    y + Mathf.Lerp(GripMove.y, lift * front, floorT));
            }

            internal float Seam(int row) => row == 1 ? Ankle : row == 2 ? (Ankle + hip) * .5f :
                row == 3 ? hip : row == 4 ? neck : neck + 6;
        }

        sealed class BladeMesh
        {
            // Vertices are at identical atlas-space landmarks across torso and sleeves.
            // Duplicate positions where a seam falls outside the crop produce degenerate triangles only.
            const int Columns = 4, Rows = 7;
            static readonly int MainTex = Shader.PropertyToID("_MainTex");
            internal readonly Mesh Mesh = new Mesh();
            internal readonly MeshRenderer Renderer;
            readonly MaterialPropertyBlock block = new MaterialPropertyBlock();
            readonly Vector3[] points = new Vector3[Columns * Rows];
            readonly Vector2[] uvs = new Vector2[Columns * Rows];
            readonly Color32[] colors = new Color32[Columns * Rows];
            readonly int[] triangles = new int[(Columns - 1) * (Rows - 1) * 6];
            WardrobeMirror.Cell oldCell;
            Texture2D oldTexture;
            bool oldFlip;
            Color oldTint;
            int oldSlot;
            string oldClip;

            internal BladeMesh(Transform parent, string name, Material material)
            {
                var go = new GameObject(name + " deformed");
                go.transform.SetParent(parent, false);
                Mesh.name = name + " combat mesh";
                Mesh.MarkDynamic();
                go.AddComponent<MeshFilter>().sharedMesh = Mesh;
                Renderer = go.AddComponent<MeshRenderer>();
                Renderer.sharedMaterial = material;
                Renderer.shadowCastingMode = ShadowCastingMode.Off;
                Renderer.receiveShadows = false;
                Renderer.lightProbeUsage = LightProbeUsage.Off;
                Renderer.reflectionProbeUsage = ReflectionProbeUsage.Off;
                for (int y = 0, i = 0; y < Rows - 1; y++)
                    for (int x = 0; x < Columns - 1; x++)
                    {
                        int a = y * Columns + x;
                        triangles[i++] = a; triangles[i++] = a + Columns; triangles[i++] = a + 1;
                        triangles[i++] = a + 1; triangles[i++] = a + Columns; triangles[i++] = a + Columns + 1;
                    }
            }

            internal void Draw(WardrobeMirror.Cell cell, Texture2D texture, BladePose pose, bool flip,
                Color tint, int order, int objectLayer, string clip, int slot)
            {
                Renderer.gameObject.layer = objectLayer;
                Renderer.sortingOrder = order;
                Renderer.enabled = true;
                if (oldCell == cell && oldFlip == flip && oldTint == tint && oldClip == clip && oldSlot == slot) return;
                if (oldTexture != texture)
                {
                    block.SetTexture(MainTex, texture);
                    block.SetColor("_RendererColor", Color.white);
                    block.SetVector("_Flip", Vector4.one);
                    Renderer.SetPropertyBlock(block);
                    oldTexture = texture;
                }
                // Positions can change for a repeated body cell if the action key advances.
                float xMin = cell.dx, xMax = cell.dx + cell.w, yMin = cell.dy, yMax = cell.dy + cell.h;
                for (int y = 0; y < Rows; y++)
                {
                    float sy = y == 0 ? yMin : y == Rows - 1 ? yMax : Mathf.Clamp(pose.Seam(y), yMin, yMax);
                    for (int x = 0; x < Columns; x++)
                    {
                        int n = y * Columns + x;
                        float sx = x == 0 ? xMin : x == Columns - 1 ? xMax :
                            Mathf.Clamp(x == 1 ? BladePose.RearEdge : BladePose.FrontEdge, xMin, xMax);
                        Vector2 p = pose.Map(sx, sy);
                        points[n] = new Vector3((flip ? -p.x : p.x) / 32, p.y / 32, 0);
                        uvs[n] = new Vector2((cell.x + sx - xMin) / texture.width, (cell.y + sy - yMin) / texture.height);
                        colors[n] = tint;
                    }
                }
                Mesh.vertices = points;
                Mesh.uv = uvs;
                Mesh.colors32 = colors;
                if (oldCell == null) Mesh.SetTriangles(triangles, 0, false);
                Mesh.RecalculateBounds();
                oldCell = cell;
                oldSlot = slot;
                oldClip = clip;
                oldFlip = flip;
                oldTint = tint;
            }
        }
    }
}
