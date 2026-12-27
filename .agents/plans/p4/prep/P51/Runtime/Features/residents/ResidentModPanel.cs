using System.Collections.Generic;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        bool residentModsOpen;
        ResidentModSlot residentSlot;
        readonly List<ResidentModPack> residentLooks = new List<ResidentModPack>();
        int residentLook, residentIssue;
        string residentNotice;

        void CloseResidentMods()
        {
            residentModsOpen = false;
            residentSlot = null;
            residentNotice = null;
            residentLooks.Clear();
            ResidentModView.ClosePreview();
        }

        void BrowseResidentMods(ResidentModSlot slot)
        {
            CloseResidentMods();
            residentModsOpen = true;
            residentSlot = slot;
            residentLook = residentIssue = 0;
            var store = ResidentModView.Store;
            foreach (var pack in store.Packs)
                if (pack.Slot == slot) residentLooks.Add(pack);
            residentLook = System.Math.Max(0, residentLooks.IndexOf(store.Selected(slot)));
        }

        bool DrawResidentMods(int index, string skin)
        {
            var npc = ResidentStories.People[index];
            var slot = ResidentModSlot.Find(npc.id, skin);
            if (slot == null) { if (residentModsOpen) CloseResidentMods(); return false; }
            if (!residentModsOpen) return false;
            if (residentSlot != slot) BrowseResidentMods(slot);
            var store = ResidentModView.Store;
            var active = store.Selected(slot);
            int count = residentLooks.Count;
            var pick = count == 0 ? null : residentLooks[residentLook];
            Panel(242, 5, 652, 438);
            Label(264, 15, 440, npc.name + "  /  " + (skin == "06A" ? "节装" : "常服"), title);
            if (Button(718, 15, 154, "回到交谈")) { CloseResidentMods(); return true; }
            Label(267, 69, 602, active == null ? "当前：原版" : "已启用：" + active.Name, small, 58);
            var image = ResidentModView.Preview(pick);
            if (image)
            {
                int frame = ((int)(Time.unscaledTimeAsDouble / .120) + index * 3) % 24;
                GUI.DrawTextureWithTexCoords(new Rect(258, 117, 192, 192), image, new Rect(frame / 24f, 0, 1f / 24, 1));
            }
            if (pick == null)
                Label(268, 134, 590, "还没有匹配的外观。把居民包放进本机 DnfPixel 的 Mods/Residents 目录，再点刷新。", body, 110);
            else
            {
                Label(468, 122, 394, $"预览   {residentLook + 1} / {count}", small);
                Label(468, 163, 396, image ? pick.Name : "帧图无法显示", body, 79);
                if (count > 1)
                {
                    int step = Button(468, 246, 118, "上一套") ? -1 : 0;
                    if (Button(601, 246, 118, "下一套")) step = 1;
                    if (step != 0) { residentLook = (residentLook + count + step) % count; residentNotice = null; return true; }
                }
                if (image && Button(734, 246, 136, active == pick ? "已启用" : "启用", active == pick) && active != pick)
                {
                    if (ResidentModView.Choose(slot, pick, out residentNotice)) residentNotice = "已应用到镇上。";
                    return true;
                }
            }
            if (Button(264, 312, 140, "恢复原版"))
            {
                if (ResidentModView.Choose(slot, null, out residentNotice)) residentNotice = "已停用此造型的外观包。";
                return true;
            }
            if (Button(417, 312, 124, "刷新"))
            {
                ResidentModView.Reload();
                BrowseResidentMods(slot);
                return true;
            }
            int errors = store.Issues.Count;
            if (errors > 0 && Button(558, 312, 312, $"查看提示   {residentIssue + 1}/{errors}"))
            {
                residentNotice = store.Issues[residentIssue];
                residentIssue = (residentIssue + 1) % errors;
            }
            Label(265, 365, 607, residentNotice ?? (errors > 0 ? store.Issues[0] : "预览不会更改镇上外观。仅在本机生效。"), small, 74);
            return true;
        }
    }
}
