using System;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    // The enemy shades its own opaque pixels, so the player's exposed pixels never get redrawn.
    // One GPU mask per intersecting frame, independent of enemy count. No atlas readback.
    internal sealed class CombatSilhouette : IDisposable
    {
        const int Side = 512;
        static readonly int MainTex = Shader.PropertyToID("_MainTex");
        static readonly int Tile = Shader.PropertyToID("_HeroTile");
        static readonly int Box = Shader.PropertyToID("_HeroBox");
        readonly Renderer[] parts = new Renderer[WornBook.Count];
        readonly float ppu;
        int count, order;
        bool ready, unavailable;
        Bounds bounds;
        Mesh quad;
        RenderTexture mask;
        Material write, cover;
        MaterialPropertyBlock properties;
        CommandBuffer commands;

        internal CombatSilhouette(int pixelsPerUnit) { ppu = pixelsPerUnit; }

        internal void Begin(LayeredHeroSprites hero, int footOrder)
        {
            ready = false;
            order = footOrder;
            count = 0;
            if (unavailable) return;
            for (int i = 0; i < parts.Length; ++i)
            {
                var part = hero.SilhouettePart(i);
                if (!part) continue;
                if (count == 0) bounds = part.bounds;
                else bounds.Encapsulate(part.bounds);
                parts[count++] = part;
            }
        }

        internal void Apply(SpriteRenderer enemy, Material original)
        {
            var material = original;
            if (count > 0 && enemy.enabled && enemy.sprite && enemy.sortingOrder > order &&
                bounds.Intersects(enemy.bounds) && (ready || RenderMask()))
                material = cover;
            if (enemy.sharedMaterial != material) enemy.sharedMaterial = material;
        }

        bool Allocate()
        {
            if (unavailable) return false;
            if (!mask)
            {
                var shader = Resources.Load<Shader>("CombatSilhouette");
                if (!shader || !shader.isSupported || SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null)
                {
                    unavailable = true;
                    if (SystemInfo.graphicsDeviceType != GraphicsDeviceType.Null)
                        Debug.LogWarning("CombatSilhouette shader unavailable; using normal actor depth.");
                    return false;
                }
                var format = SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.R8)
                    ? RenderTextureFormat.R8 : RenderTextureFormat.ARGB32;
                mask = new RenderTexture(Side, Side, 0, format, RenderTextureReadWrite.Linear) {
                    name = "Hero solid layers", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp
                };
                write = new Material(shader);
                write.EnableKeyword("HERO_MASK_WRITE");
                cover = new Material(shader);
                cover.SetTexture("_HeroMask", mask);
                commands = new CommandBuffer { name = "Hero occlusion" };
                properties = new MaterialPropertyBlock();
                quad = new Mesh {
                    name = "Equipment tile",
                    vertices = new[] { Vector3.zero, Vector3.right, Vector3.up, new Vector3(1, 1, 0) },
                    uv = new[] { Vector2.zero, Vector2.right, Vector2.up, Vector2.one },
                    triangles = new[] { 0, 2, 1, 1, 2, 3 }
                };
            }
            return mask.IsCreated() || mask.Create();
        }

        bool RenderMask()
        {
            if (!Allocate()) return false;
            // World-aligned, normally two samples per logical pixel. Leave a blank border for Clamp.
            int radius = Mathf.Max(Side / 4, 3 + Mathf.CeilToInt(Mathf.Max(bounds.extents.x, bounds.extents.y) * ppu));
            var box = new Vector4((Mathf.Round(bounds.center.x * ppu) - radius) / ppu,
                (Mathf.Round(bounds.center.y * ppu) - radius) / ppu, ppu / (2 * radius), .5f / radius);
            write.SetVector(Box, box);
            cover.SetVector(Box, box);
            commands.Clear();
            commands.SetRenderTarget(mask);
            commands.ClearRenderTarget(false, true, Color.clear);
            for (int i = 0; i < count; ++i)
            {
                var part = parts[i];
                if (part is SpriteRenderer sprite) DrawTile(sprite);
                else if (part.TryGetComponent<MeshFilter>(out var filter) && filter.sharedMesh)
                {
                    // Use the live bent geometry and the atlas assigned to this particular sleeve/body.
                    part.GetPropertyBlock(properties);
                    if (!properties.GetTexture(MainTex)) continue;
                    properties.SetVector(Tile, new Vector4(0, 0, 1, 1));
                    commands.DrawMesh(filter.sharedMesh, part.localToWorldMatrix, write, 0, 0, properties);
                }
            }
            Graphics.ExecuteCommandBuffer(commands);
            ready = true;
            return true;
        }

        void DrawTile(SpriteRenderer part)
        {
            // WornBook creates unrotated FullRect sprites. Their pivots and crop offsets vary per pose.
            var sprite = part.sprite;
            if (!sprite) return;
            var texture = sprite.texture;
            var rect = sprite.rect;
            float sx = (part.flipX ? -1 : 1) / sprite.pixelsPerUnit;
            float sy = (part.flipY ? -1 : 1) / sprite.pixelsPerUnit;
            var tile = Matrix4x4.TRS(new Vector3(-sprite.pivot.x * sx, -sprite.pivot.y * sy, 0),
                Quaternion.identity, new Vector3(rect.width * sx, rect.height * sy, 1));
            properties.Clear();
            properties.SetTexture(MainTex, texture);
            properties.SetVector(Tile, new Vector4(rect.x / texture.width, rect.y / texture.height,
                rect.width / texture.width, rect.height / texture.height));
            commands.DrawMesh(quad, part.transform.localToWorldMatrix * tile, write, 0, 0, properties);
        }

        public void Dispose()
        {
            commands?.Release();
            if (mask) { mask.Release(); Object.Destroy(mask); }
            if (write) Object.Destroy(write);
            if (cover) Object.Destroy(cover);
            if (quad) Object.Destroy(quad);
        }
    }
}
