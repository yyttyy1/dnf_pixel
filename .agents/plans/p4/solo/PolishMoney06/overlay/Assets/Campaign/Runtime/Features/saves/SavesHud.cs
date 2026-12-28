using System;
using System.IO;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        string savesPath = "", savesName = "", savesNote;
        bool savesConfirm;
        LegacyImport savesPreview;
        GUIStyle savesEntry, savesHint, savesLine;

        void DrawSaves(Rect area)
        {
            if (roster == null) RosterSavePath();
            if (savesEntry == null)
            {
                savesEntry = new GUIStyle(GUI.skin.textField) { font = font, fontSize = 19, alignment = TextAnchor.MiddleLeft };
                savesHint = Style(17, Jade);
                savesLine = Style(19, Ivory);
            }
            Panel(6, 4, 888, 395);
            Label(25, 12, 652, "旧档继承  /  暮铃镇剑士", body);
            Label(689, 12, 184, $"可用空席  {CharacterRoster.Capacity - roster.Count} / {CharacterRoster.Capacity}", savesHint);
            if (savesPreview == null)
            {
                Label(25, 63, 842, "粘贴旧存档的完整路径。只读取指定文件，若要使用备份，请选择 save.json.bak。", savesLine);
                GUI.SetNextControlName("P4SavesFile");
                savesPath = GUI.TextField(new Rect(25, 113, 844, 45), savesPath, 512, savesEntry);
                Label(25, 167, 844, @"可在资源管理器地址栏输入 %LOCALAPPDATA%\DnfPixel\profiles，选中 save.json 后复制文件地址。", savesHint, 62);
                Label(25, 240, 841, "检查时不写入。确认后会创建一位独立剑士，保留旧版进度与现有名册。", savesLine, 55);
                if (Button(545, 326, 324, "检查旧档", true)) SavesRun(() => {
                    savesPreview = new LegacyImport(savesPath, roster.CatalogFor(CharacterRoster.Original, config));
                    savesConfirm = false;
                    GUI.FocusControl(null);
                });
            }
            else
            {
                var before = savesPreview.Before;
                var after = savesPreview.After;
                string route = before.world.landmarkChoice == "bridge" ? "断桥已修" : before.world.landmarkChoice == "clock" ? "钟楼已修" : "尚未修复";
                Label(25, 61, 840, $"原档     Lv.{before.level}    金币  {GoldText.Format(before.gold)}    装备  {before.inventory.Count} 件    {route}", savesLine);
                Label(25, 102, 840, $"继承     Lv.{after.level}    金币  {GoldText.Format(after.gold)}    装备  {after.inventory.Count} 件    已核对首通奖励与进度", savesHint);
                if (!savesConfirm)
                {
                    Label(25, 166, 220, "新剑士的名字", savesLine);
                    GUI.SetNextControlName("P4SavesName");
                    savesName = GUI.TextField(new Rect(218, 164, 524, 45), savesName, 40, savesEntry);
                    Label(25, 226, 843, "名字限定 1–12 字，不能与现有或已归档的剑士重名。空席不足时，请先到名册归档。", savesHint, 59);
                    if (Button(25, 326, 229, "重选文件")) { savesPreview = null; savesNote = null; return; }
                    if (Button(545, 326, 324, "使用新席位", true)) SavesRun(() => {
                        if (roster.Count >= CharacterRoster.Capacity) throw new InvalidOperationException("没有空席，请先归档一位剑士。");
                        savesName = roster.CheckName(savesName);
                        savesConfirm = true;
                        GUI.FocusControl(null);
                    });
                }
                else
                {
                    Label(25, 161, 840, $"将创建「{savesName}」，并从「{RosterName}」切换至新剑士。", savesLine, 64);
                    Label(25, 226, 840, "继承后的进度单独保存。想回到之前的角色，可从名册切回，再将新剑士归档。", savesHint, 60);
                    if (Button(25, 326, 229, "返回修改")) { savesConfirm = false; savesNote = null; return; }
                    if (Button(545, 326, 324, "确认继承并出战", true))
                    {
                        bool imported = SavesRun(() => savesPreview.Publish(roster, savesName));
                        savesConfirm = false;
                        savesPreview = null;
                        if (imported) ReloadRoster();
                    }
                }
            }
            Label(20, 402, 864, savesNote ?? "旧版文件保持原样。继承只带入角色进度，不改动声音、显示和按键设置。", savesNote == null ? savesHint : savesLine, 45);
        }

        bool SavesRun(Action action)
        {
            if (game.InRoom || game.Pending) { savesNote = "请结算并回镇后再继承。"; return false; }
            try { action(); savesNote = null; return true; }
            catch (InvalidOperationException ex) { savesNote = ex.Message; }
            catch (InvalidDataException) { savesNote = "文件为空、过大或结构异常，请确认是旧版存档。"; }
            catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException || ex is NotSupportedException)
            { savesNote = "无法读写，请检查文件路径、文件占用和可用空间。"; }
            catch (ArgumentException ex) when (savesPreview != null && !savesConfirm) { savesNote = ex.Message; }
            catch (Exception) { savesNote = "旧档校验未通过，请检查文件或手动选择备份。"; }
            return false;
        }
    }
}
