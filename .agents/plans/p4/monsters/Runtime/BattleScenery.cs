using System;
using System.Collections.Generic;
using UnityEngine;
using Object = UnityEngine.Object;

namespace DnfPixel.Adventure
{
    internal sealed class BattleScenery : IDisposable
    {
        readonly Dictionary<string, Sprite> loaded = new Dictionary<string, Sprite>();

        public static string PathFor(string node, bool clock, bool available)
        {
            switch (node)
            {
                case "C1-02": return "P4/monsters/pair";
                case "C1-03": return "P4/monsters/sentry";
                case "C1-04": return !clock ? "P4/monsters/sentry" : available ? "P4/monsters/available" : "P4/monsters/used";
                case "C2-04": return "P4/mine/boss";
                case "C3-04": return "P4/rift/boss";
                case "C4-04": return "P4/court/boss";
                case "C2-01": case "C2-02": case "C2-03": return "P4/mine/field";
                case "C3-01": case "C3-02": case "C3-03": return "P4/rift/field";
                case "C4-01": case "C4-02": case "C4-03": return "P4/court/field";
                default: return "P4/monsters/field";
            }
        }

        public Sprite Resolve(string path)
        {
            if (loaded.TryGetValue(path, out var item)) return item;
            var map = Resources.Load<Texture2D>(path);
            if (map && map.width == 1194 && map.height == 672)
            {
                map.filterMode = FilterMode.Point;
                map.wrapMode = TextureWrapMode.Clamp;
                item = Sprite.Create(map, new Rect(0, 0, map.width, map.height), new Vector2(.5f, .5f),
                    32, 0, SpriteMeshType.FullRect);
            }
            else Debug.LogWarning("Invalid battlefield (check NPOT import): " + path);
            loaded.Add(path, item);
            return item;
        }

        public void Dispose()
        {
            foreach (var map in loaded.Values)
                if (map) Object.Destroy(map);
            loaded.Clear();
        }
    }
}
