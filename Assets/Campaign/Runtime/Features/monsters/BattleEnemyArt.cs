using System;
using System.Collections.Generic;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    // Only slice the frames that have actually been shown. Atlas textures remain
    // owned by Resources; a bestiary may be displaying the same texture.
    internal sealed class BattleEnemyArt : IDisposable
    {
        sealed class Atlas
        {
            public readonly Texture2D Texture;
            public readonly Sprite[] Frames = new Sprite[48];
            public Atlas(Texture2D texture) { Texture = texture; }
        }

        readonly Dictionary<string, Atlas> sheets = new Dictionary<string, Atlas>();

        Atlas Resolve(string path, bool boss)
        {
            if (sheets.TryGetValue(path, out var sheet)) return sheet;
            var texture = Resources.Load<Texture2D>(path);
            if (!texture || texture.width != (boss ? 2048 : 1024) || texture.height != (boss ? 1344 : 768))
                Debug.LogWarning("Invalid monster atlas (check NPOT import): " + path);
            else
            {
                texture.filterMode = FilterMode.Point;
                texture.wrapMode = TextureWrapMode.Clamp;
                sheet = new Atlas(texture);
            }
            // Cache failed lookups too: one warning per asset instead of one per frame.
            sheets.Add(path, sheet);
            return sheet;
        }

        public Sprite Frame(EnemyPose pose)
        {
            var sheet = Resolve(pose.Path, pose.Boss) ?? Resolve(pose.BasePath, pose.Boss);
            if (sheet == null) return null;
            int index = pose.Row * 8 + pose.Column;
            if (!sheet.Frames[index])
            {
                var texture = sheet.Texture;
                int w = texture.width / 8, h = texture.height / 6;
                var rect = new Rect(w * pose.Column, h * (5 - pose.Row), w, h);
                sheet.Frames[index] = Sprite.Create(texture, rect, new Vector2(.5f, 12f / h),
                    32, 0, SpriteMeshType.FullRect);
            }
            return sheet.Frames[index];
        }

        public void Dispose()
        {
            foreach (var sheet in sheets.Values)
                if (sheet != null)
                    foreach (var frame in sheet.Frames)
                        if (frame) Object.Destroy(frame);
            sheets.Clear();
        }
    }
}
