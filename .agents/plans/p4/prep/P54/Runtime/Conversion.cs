using System;
using System.Collections.Generic;

namespace DnfPixel.P54
{
    public readonly struct Stone
    {
        public readonly string InstanceId, StoneId;
        public Stone(string instanceId, string stoneId) { InstanceId = instanceId; StoneId = stoneId; }
    }

    // Read-only snapshot. The caller supplies just this character's compatible pool and
    // the union of references in every preset. Empty slots may be null or empty strings.
    public sealed class ConversionView
    {
        readonly Dictionary<string, string> items = new Dictionary<string, string>(StringComparer.Ordinal);
        readonly HashSet<string> pool = new HashSet<string>(StringComparer.Ordinal);
        readonly HashSet<string> equipped = new HashSet<string>(StringComparer.Ordinal);
        readonly HashSet<string> referenced = new HashSet<string>(StringComparer.Ordinal);
        readonly int balance;
        readonly string blocked;

        public ConversionView(string[] allowedStoneIds, Stone[] inventory, int sand, string[] equippedIds,
            string[] referencedIds, bool locked)
        {
            balance = sand;
            blocked = "invalid";
            if (sand < 0 || inventory == null || allowedStoneIds == null) return;
            foreach (var id in allowedStoneIds)
                if (string.IsNullOrWhiteSpace(id) || !pool.Add(id)) return;
            foreach (var stone in inventory)
            {
                if (string.IsNullOrWhiteSpace(stone.InstanceId) || string.IsNullOrWhiteSpace(stone.StoneId)
                    || items.ContainsKey(stone.InstanceId)) return;
                items.Add(stone.InstanceId, stone.StoneId);
            }
            if (!References(equippedIds, equipped) || !References(referencedIds, referenced)) return;
            blocked = locked ? "locked" : null;
        }

        bool References(string[] slots, HashSet<string> result)
        {
            if (slots == null) return false;
            foreach (var id in slots)
            {
                if (string.IsNullOrEmpty(id)) continue;
                if (!items.ContainsKey(id)) return false;
                result.Add(id);
            }
            return true;
        }

        public string PreviewSalvage(string instanceId)
        {
            if (blocked != null) return blocked;
            if (string.IsNullOrWhiteSpace(instanceId) || !items.TryGetValue(instanceId, out var id)) return "missing";
            if (equipped.Contains(instanceId)) return "equipped";
            if (referenced.Contains(instanceId)) return "referenced";
            if (!pool.Contains(id)) return "incompatible";
            return balance == int.MaxValue ? "invalid" : "ok";
        }

        public string PreviewRedeem(string stoneId)
        {
            if (blocked != null) return blocked;
            if (!pool.Contains(stoneId)) return "incompatible";
            return balance == 0 ? "no_sand" : "ok";
        }
    }
}
