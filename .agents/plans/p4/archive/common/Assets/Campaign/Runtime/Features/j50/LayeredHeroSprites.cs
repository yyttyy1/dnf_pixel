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
        static readonly string[] Names = { "RearFX", "Body", "SleeveBack", "Weapon", "SleeveFront", "Hands", "FrontFX", "TrailSilhouette", "UnderBladeFX", "TipLight" };
        readonly WornBook book = new WornBook();
        readonly Dictionary<WardrobeMirror.Cell,Sprite> sprites = new Dictionary<WardrobeMirror.Cell,Sprite>();
        readonly SpriteRenderer[] layers = new SpriteRenderer[WornBook.Count];
        readonly SpriteRenderer fallback;
        readonly SortingGroup group;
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

        internal bool Draw(WornAppearance worn, string clip, int slot, int face)
        {
            if (disposed || !group) return false;
            if (fallback) { fallback.enabled = false; fallback.sprite = null; }
            if (!fallback || !book.Prepare(worn,clip,slot,face)) return Hide();
            group.sortingLayerID = fallback.sortingLayerID;
            group.sortingOrder = fallback.sortingOrder;
            for (int i = 0; i < layers.Length; ++i)
            {
                var layer = layers[i];
                if (!layer) return Hide();
                int id = book.Id[i];
                if (id < 1) { layer.enabled = false; layer.sprite = null; continue; }
                var cell = book.Source.cells[id - 1];
                if (!sprites.TryGetValue(cell,out var sprite) || !sprite)
                {
                    var texture = book.Source.pages[cell.page].texture;
                    sprite = Sprite.Create(texture,new Rect(cell.x,cell.y,cell.w,cell.h),Vector2.zero,32,0,SpriteMeshType.FullRect);
                    if (!sprite) return Hide();
                    sprites[cell] = sprite;
                }
                layer.gameObject.layer = fallback.gameObject.layer;
                layer.sortingOrder = book.Order(i);
                layer.color = WornBook.IsLight(i) ? Color.white : fallback.color;
                layer.flipX = book.Flip;
                layer.sprite = sprite;
                layer.enabled = true;
                layer.transform.localPosition = new Vector3((book.Flip ? -cell.dx : cell.dx) / 32f, cell.dy / 32f, 0);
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
            sprites.Clear();
        }
    }
}
