using System;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    // Candidate for the existing M2/M3 inventory panels. Keep selection by instance, not item type.
    internal sealed class InventoryPager
    {
        private const int Rows = 8;

        internal static string Draw(GameProfile profile, string selected, bool preferLast,
            float x, float headerY, float rowY, float width, GUIStyle text, GUIStyle button,
            Func<ItemInstance, string> describe)
        {
            var items = profile.inventory;
            int count = items.Count, limit = ProgressionService.InventoryCapacity;
            int index = items.FindIndex(i => i.instanceId == selected);
            if (index < 0) index = preferLast && count > 0 ? count - 1 : 0;
            int last = Math.Max(0, count - 1) / Rows;
            int page = index / Rows;
            string status = count > limit ? "超载" : count == limit ? "已满" : "背包";
            GUI.Label(new Rect(x, headerY, width - 194, 34), $"{status} {count}/{limit}", text);
            if (page > 0 && GUI.Button(new Rect(x + width - 194, headerY, 58, 34), "上页", button))
                index = --page * Rows;
            if (page < last && GUI.Button(new Rect(x + width - 58, headerY, 58, 34), "下页", button))
                index = ++page * Rows;
            GUI.Label(new Rect(x + width - 128, headerY, 68, 34), $"{page + 1}/{last + 1}", text);
            int start = page * Rows;
            for (int row = 0; row < Rows && start + row < count; row++)
            {
                var item = items[start + row];
                string prefix = start + row == index ? "▶ " : "";
                if (GUI.Button(new Rect(x, rowY + row * 38, width, 34), prefix + describe(item), button))
                    index = start + row;
            }
            return count == 0 ? null : items[index].instanceId;
        }
    }
}
