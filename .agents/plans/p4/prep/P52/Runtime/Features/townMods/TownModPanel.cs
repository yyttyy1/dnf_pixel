using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        int townModIndex, townIssue;
        string townModNote;

        void OpenTownMods()
        {
            world.Close();
            SyncPanel();
            SetAtlas(AtlasPage.TownMods);
            RefreshTownMods();
        }

        void RefreshTownMods()
        {
            canvas.ClearScenery();
            townModIndex = townIssue = 0;
            townModNote = null;
            var store = canvas.Scenery;
            if (store == null) return;
            store.Reload();
            for (int i = 0; i < store.Packs.Count; ++i)
                if (store.Packs[i] == store.Active) townModIndex = i;
        }

        void DrawTownMods()
        {
            var store = canvas.Scenery;
            if (store == null) { Label(32, 32, 820, "无法读取本机布景，正在显示原街景。"); return; }
            int n = store.Packs.Count;
            var pack = n == 0 ? null : store.Packs[townModIndex];
            bool ready = canvas.Sample.Prepare(pack);
            Label(18, 0, 380, "镇景 Mod   /   本机布景", title);
            if (n > 1 && Button(428, 0, 124, "上一套")) { townModIndex = (townModIndex+n-1)%n; townModNote = null; return; }
            if (n > 1 && Button(562, 0, 124, "下一套")) { townModIndex = (townModIndex+1)%n; townModNote = null; return; }
            if (Button(696, 0, 176, "重新读取")) { RefreshTownMods(); return; }
            Label(18, 58, 845, pack == null ? "把布景包放进 DnfPixel 的 Mods/Towns 目录，再重新读取。" :
                (townModIndex+1) + " / " + n + "    预览   ·   " + pack.Name, body);
            bool lamps = canvas.TownLampVisible(world);
            for (int i = 0; i < TownModSlot.Count; ++i)
            {
                var slot = TownModSlot.At(i);
                int x = 18 + i*216;
                canvas.SampleTile(i, new Rect(x, 112, 192, 96), lamps);
                string tag = pack?.Tiles[i] == null ? " · 原版" : slot.Visible(lamps) ? "" : " · 待点灯";
                Label(x, 210, 204, slot.Label + tag, small);
            }
            Label(18, 250, 846, canvas.SceneryFailed ? "布景纹理加载失败，暂用原街景。" : "当前   /   " + (store.Active?.Name ?? "原街景"), small);
            if (ready && pack != null && Button(18, 300, 180, "启用这套", pack == store.Active))
            {
                if (store.Select(pack, out townModNote)) townModNote = "已启用。灯会挂饰随镇里的花灯一起出现。";
                return;
            }
            if (Button(212, 300, 180, "恢复原街景", store.Active == null))
            {
                if (store.Select(null, out townModNote)) townModNote = "已停用布景，保留现有的镇内装饰。";
                return;
            }
            int count = store.Issues.Count;
            if (count > 0 && Button(664, 300, 208, "查看提示  " + (townIssue+1) + "/" + count))
            {
                if (townModNote == null) townIssue = (townIssue + 1) % count;
                townModNote = null;
            }
            Label(18, 356, 850, !ready ? "预览不可用，无法启用此套。" : townModNote ?? (count == 0 ?
                "预览不会更改街景。移除包后重新读取，即可恢复当前剧情的原貌。" : store.Issues[townIssue]), small, 88);
        }
    }
}
