using System;
using System.IO;
using System.Linq;
using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        enum RosterForm { Browse, Create, Rename, ConfirmCreate, ConfirmArchive }
        CharacterRoster roster;
        RosterForm rosterForm;
        GUIStyle rosterAction, rosterText, rosterHeading, rosterHint, rosterField, rosterAlert;
        string rosterTarget, rosterDraft = "", rosterNote;
        bool rosterArchive, rosterFocusField, rosterConfirm;
        int rosterPage, rosterCursor, rosterIndex, rosterButtonCount;
        GameProfile rosterPreview;

        string RosterId => roster?.Selected ?? CharacterRoster.Original;
        string RosterName => roster?.Get(RosterId).Name ?? "初行剑士";
        string RosterSavePath()
        {
            if (roster != null) return roster.SavePath(RosterId);
            roster = new CharacterRoster(DataFolder);
            roster.UseSwordSeat();
            rosterTarget = RosterId;
            rosterNote = roster.Notice;
            string path = roster.SavePath(RosterId);
            if (!roster.Locked && roster.Preview(RosterId, config) == null)
            {
                recovery = ProfileRecovery.Capture(path, roster.CatalogFor(RosterId, config));
                if (recovery != null) throw new InvalidDataException("该角色没有可用的存档或备份。");
                if (RosterId != CharacterRoster.Original || File.Exists(path) || File.Exists(path + ".bak"))
                    throw new InvalidDataException("该角色档案缺失或版本不兼容，原件已保留。");
            }
            return path;
        }

        void RosterPick(string id)
        {
            rosterForm = RosterForm.Browse;
            rosterTarget = id;
            rosterNote = null;
            rosterPreview = null;
            rosterCursor = 0;
            GUI.FocusControl(null);
            if (id == null || id == RosterId || roster.Get(id).ClassId != CharacterClassCatalog.Swordsman) return;
            try { rosterPreview = roster.Preview(id, config); }
            catch (Exception) { rosterPreview = null; }
            if (rosterPreview == null) rosterNote = "这个角色的档案和备份无法读取，原件已保留。";
        }

        void RosterEdit(bool create)
        {
            rosterForm = create ? RosterForm.Create : RosterForm.Rename;
            rosterDraft = create ? "" : roster.Get(rosterTarget).Name;
            rosterFocusField = true;
            rosterCursor = 0;
            rosterNote = null;
        }

        void RosterRun(Action action)
        {
            if (game.InRoom || game.Pending) { rosterNote = "请先结算并回镇。"; return; }
            try { action(); }
            catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException)
            { rosterNote = "无法写入名册。请检查剩余空间与文件占用后重试。"; }
            catch (Exception ex) when (ex is ArgumentException || ex is InvalidOperationException)
            { rosterNote = ex.Message; }
        }

        void RosterNavigate()
        {
            rosterIndex = 0;
            rosterConfirm = false;
            var e = Event.current;
            if (e.type != EventType.KeyDown || UnityEngine.Input.compositionString.Length != 0) return;
            InputKey key = UnityKeyboardAdapter.FromKeyCode(e.keyCode);
            bool editing = rosterForm == RosterForm.Create || rosterForm == RosterForm.Rename;
            if (key == InputKey.Tab || (!editing && (key == InputKey.UpArrow || key == InputKey.DownArrow)))
            {
                int count = Math.Max(1, rosterButtonCount);
                int direction = e.shift || key == InputKey.UpArrow ? -1 : 1;
                rosterCursor = (rosterCursor + direction + count) % count;
                e.Use();
            }
            else if (key == InputKey.Enter) { rosterConfirm = true; e.Use(); }
        }

        bool RosterButton(int x, int y, int width, string label, bool marked = false)
        {
            bool focus = rosterIndex++ == rosterCursor;
            var bg = GUI.backgroundColor;
            GUI.backgroundColor = marked ? new Color(.31f, .87f, .78f) : focus ? Gold : new Color(.62f, .6f, .79f);
            bool clicked = GUI.Button(new Rect(x, y, width, 42), (focus ? "› " : "") + label, rosterAction);
            GUI.backgroundColor = bg;
            if (!clicked && !(focus && rosterConfirm)) return false;
            rosterConfirm = false;
            return true;
        }

        void DrawRoster(Rect area)
        {
            if (roster == null) RosterSavePath();
            if (rosterAction == null)
            {
                rosterAction = new GUIStyle(GUI.skin.button) { font = font, fontSize = 18, wordWrap = false };
                rosterText = Style(18, Ivory);
                rosterHeading = Style(24, Gold);
                rosterHint = Style(16, Jade);
                rosterAlert = Style(17, Gold);
                rosterField = new GUIStyle(GUI.skin.textField) { font = font, fontSize = 21, alignment = TextAnchor.MiddleLeft };
            }
            RosterNavigate();
            Panel(6, 4, 370, 394);
            Panel(386, 4, 508, 394);
            try
            {
                var list = roster.Slots.Where(x => x.Archived == rosterArchive).ToArray();
                int size = CharacterRoster.Capacity;
                int pages = Math.Max(1, (list.Length + size - 1) / size);
                rosterPage = Math.Min(rosterPage, pages - 1);
                bool browsing = rosterForm == RosterForm.Browse;
                Label(20, 10, 335, rosterArchive ? $"归档室   {rosterPage + 1} / {pages}" :
                    $"角色名册   {roster.Count} / {size}", rosterHeading);
                for (int i = 0; i < size; i++)
                {
                    int pos = rosterPage * size + i;
                    int y = 54 + 47 * i;
                    if (pos >= list.Length) { Label(38, y, 304, rosterArchive ? "" : "—  空席", rosterHint); continue; }
                    var slot = list[pos];
                    string text = (slot.Id == RosterId ? "出战  ·  " : slot.ClassId == CharacterClassCatalog.Swordsman ? "" : "保留  ·  ") + slot.Name;
                    if (!browsing) Label(38, y, 314, text, rosterText);
                    else if (RosterButton(19, y, 344, text, slot.Id == rosterTarget))
                    {
                        RosterPick(slot.Id);
                        int rows = Math.Min(list.Length - rosterPage * size, size);
                        rosterCursor = rows + 1 + ((rosterArchive ? pages > 1 : roster.Count < size) ? 1 : 0);
                        return;
                    }
                }
                if (browsing)
                {
                    if (RosterButton(19, 343, 168, rosterArchive ? "返回名册" : "查看归档"))
                    {
                        rosterArchive = !rosterArchive;
                        rosterPage = 0;
                        RosterPick(rosterArchive ? roster.Slots.FirstOrDefault(x => x.Archived)?.Id : RosterId);
                        return;
                    }
                    if (rosterArchive && pages > 1 && RosterButton(195, 343, 168, "下一页"))
                    { rosterPage = (rosterPage + 1) % pages; RosterPick(list[rosterPage * size].Id); return; }
                    if (!rosterArchive && roster.Count < size && RosterButton(195, 343, 168, "新建剑士"))
                    { RosterEdit(true); return; }
                }
                if (browsing) RosterDetails();
                else RosterFormPanel();
            }
            finally
            {
                if (Event.current.type == EventType.Repaint)
                {
                    rosterButtonCount = rosterIndex;
                    if (rosterCursor >= rosterIndex) rosterCursor = 0;
                }
                Label(18, 401, 865, rosterNote ?? "Tab  选择操作    Enter  确认    Esc  返回      剑士进度独立，声音、按键与显示设置共用。",
                    rosterNote == null ? rosterHint : rosterAlert, 46);
            }
        }

        void RosterDetails()
        {
            if (rosterTarget == null) { Label(412, 145, 445, "还没有归档角色。", rosterText); return; }
            bool active = rosterTarget == RosterId;
            var profile = active ? game.P : rosterPreview;
            Label(412, 14, 458, roster.Get(rosterTarget).Name, rosterHeading);
            string classId = roster.Get(rosterTarget).ClassId;
            if (classId != CharacterClassCatalog.Swordsman)
            {
                Label(412, 105, 450, "其他职业的存档已保留。本版仅开放剑士，无法使用这位角色出战。", rosterText, 96);
                if (!rosterArchive && RosterButton(412, 319, 320, "归档保留角色，腾出空席"))
                { rosterForm = RosterForm.ConfirmArchive; rosterCursor = 0; rosterNote = null; }
                return;
            }
            RosterAppearance(active,profile,classId);
            Label(540, 62, 324, CharacterClassCatalog.Name(classId) +
                (profile == null ? "   /   档案异常" : $"   /   Lv.{profile.level}"), rosterHeading);
            if (profile != null)
            {
                Label(540, 111, 324, $"金币   {profile.gold}", rosterText);
                Label(540, 153, 324, $"已完成战斗   {profile.encounterCounter}", rosterText);
            }
            Label(412, 212, 465, rosterArchive ? "恢复后会回到原有进度，角色名和物品保留。" : active ?
                "正在出战。返回街上继续冒险，或新建剑士开始独立旅程。" : "切换出战后，将读取这位剑士的进度并回到暮铃镇。", rosterHint, 60);
            if (rosterArchive)
            {
                if (RosterButton(412, 319, 220, "恢复到名册")) RosterRun(() => {
                    roster.Archive(rosterTarget, false); rosterArchive = false; rosterPage = 0; RosterPick(rosterTarget);
                });
                return;
            }
            if (!active && profile != null && RosterButton(412, 278, 454, "切换出战"))
            {
                RosterRun(() => {
                    if (roster.Preview(rosterTarget, config) == null) throw new InvalidOperationException("进度档无法读取。");
                    roster.Select(rosterTarget);
                    ReloadRoster();
                });
                return;
            }
            if (RosterButton(412, 336, 220, "修改名字")) { RosterEdit(false); return; }
            if (!active && rosterTarget != CharacterRoster.Original && RosterButton(646, 336, 220, "归档角色"))
            { rosterForm = RosterForm.ConfirmArchive; rosterCursor = 0; rosterNote = null; }
        }

        void RosterFormPanel()
        {
            if (rosterForm == RosterForm.ConfirmArchive)
            {
                Label(412, 26, 456, "将这位角色转入归档室？", rosterHeading);
                Label(412, 82, 456, roster.Get(rosterTarget).Name, rosterText);
                Label(412, 154, 450, "进度、名字和装备都会保留。请在支持该职业的版本中从归档室恢复。", rosterText, 90);
                if (RosterButton(412, 324, 216, "取消")) { RosterPick(rosterTarget); return; }
                if (RosterButton(646, 324, 216, "确认归档")) RosterRun(() => {
                    roster.Archive(rosterTarget, true); RosterPick(RosterId); rosterNote = "已归档，可在归档室恢复。";
                });
                return;
            }
            if (rosterForm == RosterForm.ConfirmCreate)
            {
                Label(412, 24, 455, "新旅程   /   剑士 Lv.1", rosterHeading);
                Label(412, 87, 455, rosterDraft, rosterText);
                Label(412, 142, 455, "确认后切换到新剑士，从暮铃镇南门开始。原角色的进度会保留，随时可在名册切换。", rosterText, 120);
                if (RosterButton(412, 324, 216, "确认创建"))
                {
                    RosterRun(() => {
                        roster.CreateCampaign(rosterDraft, CharacterClassCatalog.Swordsman, config);
                        ReloadRoster();
                    });
                    return;
                }
                if (RosterButton(646, 324, 216, "返回修改")) { rosterForm = RosterForm.Create; rosterFocusField = true; rosterCursor = 0; }
                return;
            }
            bool create = rosterForm == RosterForm.Create;
            Label(412, 24, 455, create ? "新建剑士   /   单人旅程" : "修改角色名", rosterHeading);
            Label(412, 84, 455, "角色名   /   1–12 个字", rosterText);
            GUI.SetNextControlName("P4RosterName");
            rosterDraft = GUI.TextField(new Rect(412, 132, 448, 48), rosterDraft, 40, rosterField);
            if (rosterFocusField) { GUI.FocusControl("P4RosterName"); rosterFocusField = false; }
            Label(412, 185, 455, "可用汉字、字母、数字、下划线、中点和短横线。名字不区分大小写与全半角。", rosterHint, 64);
            if (create) Label(412, 257, 455, "近战剑士   ·   追斩接近，破势进攻，回风守防御。", rosterHint, 54);
            if (RosterButton(412, 324, 216, create ? "下一步" : "保存名字"))
            {
                RosterRun(() => {
                    if (create)
                    {
                        rosterDraft = roster.CheckName(rosterDraft);
                        rosterForm = RosterForm.ConfirmCreate;
                        GUI.FocusControl(null); rosterCursor = 0; rosterNote = null;
                    }
                    else { roster.Rename(rosterTarget, rosterDraft); RosterPick(rosterTarget); rosterNote = "名字已保存。"; }
                });
                return;
            }
            if (RosterButton(646, 324, 216, "取消")) RosterPick(rosterTarget);
        }
    }
}
