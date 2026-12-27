using System;
using System.Collections.Generic;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal static class ResidentModView
    {
        static ResidentModStore store;
        internal static ResidentModStore Store => store ??= new ResidentModStore();
        // One live atlas per enabled slot plus a single, isolated preview. Never own a Resources texture.
        static readonly Dictionary<ResidentModPack, Texture2D> live = new Dictionary<ResidentModPack, Texture2D>();
        static ResidentModPack preview;
        static Texture2D sample;

        static Texture2D Upload(ResidentModPack pack)
        {
            Texture2D image = null;
            try
            {
                image = new Texture2D(ResidentModSlot.Width, ResidentModSlot.Size, TextureFormat.RGBA32, false);
                image.filterMode = FilterMode.Point;
                image.wrapMode = TextureWrapMode.Clamp;
                image.LoadRawTextureData(pack.Pixels);
                image.Apply(false, true);
                return image;
            }
            catch (Exception)
            {
                if (image) UnityEngine.Object.Destroy(image);
                return null;
            }
        }

        internal static Texture2D Resolve(string resident, string skin, Texture2D original, bool hasIdle)
        {
            if (!hasIdle || !original || original.width != ResidentModSlot.Width || original.height != ResidentModSlot.Size)
                return original;
            var pack = Store.Selected(ResidentModSlot.Find(resident, skin));
            if (pack == null) return original;
            if (!live.TryGetValue(pack, out var texture)) live.Add(pack, texture = Upload(pack));
            return texture ? texture : original;
        }

        internal static Texture2D Preview(ResidentModPack pack)
        {
            if (pack != preview)
            {
                ClosePreview();
                preview = pack;
                if (pack != null) sample = Upload(pack);
            }
            return sample;
        }

        internal static void ClosePreview()
        {
            if (sample) UnityEngine.Object.Destroy(sample);
            sample = null; preview = null;
        }

        internal static bool Choose(ResidentModSlot slot, ResidentModPack pack, out string error)
        {
            if (pack != null && (pack.Slot != slot || !Preview(pack)))
            { error = "无法显示这套外观，请刷新。"; return false; }
            var old = Store.Selected(slot);
            if (!Store.TrySelect(slot, pack?.Id, out error)) return false;
            if (old != null && live.TryGetValue(old, out var previous))
            {
                if (previous) UnityEngine.Object.Destroy(previous);
                live.Remove(old);
            }
            if (pack != null)
            {
                live.Add(pack, sample);
                preview = null; sample = null;
            }
            else ClosePreview();
            return true;
        }

        static void Clear()
        {
            ClosePreview();
            foreach (var texture in live.Values) if (texture) UnityEngine.Object.Destroy(texture);
            live.Clear();
        }

        internal static void Reload() { Clear(); Store.Reload(); }
        internal static void Release() { Clear(); store = null; }
    }
}
