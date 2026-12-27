using System;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        readonly SkinCloth skinCloth = new SkinCloth(SkinModView.Read);
        SkinModStore skinMods;
        SkinModView wornMod, draftMod;
        bool modPage;
        bool ModLocked => wardrobeSeat != RosterId || game.InRoom || game.Pending || game.Trail.Active;

        void ReleaseSkinMods()
        {
            CancelMod();
            wornMod?.Dispose();
            wornMod = draftMod = null;
            skinMods = null;
            skinCloth.Release();
        }

        // Explicit rescan: files, settings and texture ownership are replaced together. No
        // polling inside a room or while painting. Missing packs fall back to the stock look.
        void LoadSkinMods()
        {
            ReleaseSkinMods();
            try
            {
                skinMods = new SkinModStore(validate:skinCloth.Validate);
                var pack = skinMods.Selected(game.P.classId);
                if (pack != null) wornMod = draftMod = new SkinModView(skinCloth,pack);
                wardrobeNotice = skinMods.Issues.Count > 0 ? skinMods.Issues[0] : wardrobeNotice;
            }
            catch (Exception)
            {
                ReleaseSkinMods();
                wardrobeNotice = "本机皮肤读取失败，已恢复原装。";
            }
        }

        void SwitchModPage(bool open)
        {
            CancelMod();
            TryWardrobe(wardrobeWorn);
            modPage = open;
        }

        void CancelMod()
        {
            if (draftMod != wornMod) draftMod?.Dispose();
            draftMod = wornMod;
            if (wornMod == null) skinCloth.Release();
            previewReady = false;
        }

        void TryMod(SkinModPack pack)
        {
            if (ModLocked || (pack != null && pack.Actor != game.P.classId)) return;
            CancelMod();
            if (pack != wornMod?.Pack) draftMod = pack == null ? null : new SkinModView(skinCloth,pack);
            wardrobeNotice = null;
        }

        void WearMod()
        {
            if (ModLocked || !modPage || !previewReady || skinMods == null || draftMod?.Failed == true) return;
            if (!skinMods.TrySelect(game.P.classId,draftMod?.Pack.Id ?? "",out var error))
            {
                CancelMod();
                wardrobeNotice = error;
                return;
            }
            if (wornMod != draftMod) wornMod?.Dispose();
            wornMod = draftMod;
            if (wornMod == null) skinCloth.Release();
            wardrobeNotice = wornMod == null ? "已卸下皮肤 Mod。" : "已为本机当前职业穿戴。";
        }

        void DrawSkinMods()
        {
            bool previous = GUI.enabled;
            try
            {
                GUI.enabled = previous && !ModLocked;
                var choices = skinMods?.ForActor(game.P.classId);
                int count = choices?.Count ?? 0, current = 0;
                for (int i=0;i<count;++i) if (choices[i] == draftMod?.Pack) current = i+1;
                Label(438,68,440,"已穿戴："+(wornMod?.Pack.Name ?? "原装"),small,56);
                void Select(int step)
                {
                    int next = (current+step+count+1) % (count+1);
                    TryMod(next == 0 ? null : choices[next-1]);
                }
                if (Button(438,129,62,"◀")) Select(-1);
                Label(514,121,290,draftMod?.Pack.Name ?? "原装 · 不使用 Mod",small,74);
                if (Button(816,129,62,"▶")) Select(1);
                Label(438,192,440,count == 0 ? "此职业尚未安装皮肤，放入后刷新。" :
                    $"试穿 {current}/{count}   ·   仅本机同职业生效",small,42);
                if (Button(438,238,138,"试穿原装")) TryMod(null);
                if (Button(588,238,138,"打开目录") && !ModLocked && skinMods != null)
                {
                    if (skinMods.TryCreateModsFolder(out var message))
                    {
                        try { Application.OpenURL(new Uri(skinMods.ModsPath).AbsoluteUri); }
                        catch (Exception) { message = "无法打开目录，请检查本机文件设置。"; }
                    }
                    wardrobeNotice = message;
                }
                if (Button(738,238,140,"刷新列表") && !ModLocked)
                {
                    wardrobeNotice = null;
                    LoadSkinMods();
                }
                string hint = skinMods != null && skinMods.Issues.Count > 0 ? skinMods.Issues[0] :
                    draftMod != wornMod ? "试穿中，切换分栏或退出将取消试穿。" : "选好皮肤后确认穿戴，原有肤色不变。";
                Label(438,290,440,ModLocked ? "战斗与出行期间不能更换皮肤。" : wardrobeNotice ?? hint,small,70);
                if (Button(438,366,214,"取消试穿")) { CancelMod(); wardrobeNotice = null; }
                GUI.enabled = GUI.enabled && previewReady && skinMods != null;
                if (Button(664,366,214,draftMod == null ? "确认卸下" : "确认穿戴",true)) WearMod();
            }
            finally { GUI.enabled = previous; }
        }
    }
}
