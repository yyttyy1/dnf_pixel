using System;
using System.IO;
using System.Linq;
using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        ProfileRecovery recovery;
        bool recoveryCreate;
        string recoveryArchive, recoveryNotice;

        // Startup has no controls, world, sound or input settings yet. Reload directly,
        // without invoking the town's input fence or saving a partial session.
        void RecoveryRun(Action action)
        {
            try { action(); }
            catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException)
            { recoveryNotice = "无法读写文件，请检查文件占用与剩余空间。原档已保留。"; }
            catch (Exception ex) when (ex is ArgumentException || ex is InvalidOperationException)
            { recoveryNotice = ex.Message; }
        }

        void DrawStartupError()
        {
            Panel(130, 55, 1020, 610);
            Label(165, 74, 920, recovery == null ? "无法打开战役" : "角色档案暂时无法打开", title, 55);
            Label(165, 130, 930, error, body, 76);
            if (recovery != null)
            {
                Label(165, 205, 935, "可从备份恢复文件后重试，或切换到其他角色。新建时会先另存并核对现有文件，原件留在原处。", small, 72);
                if (recoveryCreate || recoveryArchive != null)
                {
                    if (recoveryArchive != null)
                    {
                        Label(165, 290, 905, "将「" + roster.Get(recoveryArchive).Name + "」归档以腾出席位？进度保留，之后可从名册恢复。", body, 95);
                        if (Button(743, 445, 340, "确认归档")) RecoveryRun(() => {
                            roster.Archive(recoveryArchive, true);
                            recoveryArchive = recoveryNotice = null;
                        });
                    }
                    else
                    {
                        Label(165, 293, 210, "新角色名", body);
                        rosterDraft = GUI.TextField(new Rect(365, 290, 650, 48), rosterDraft, 40,
                            new GUIStyle(GUI.skin.textField) { font = font, fontSize = 22 });
                        if (Button(365, 357, 310, "剑士", rosterClass == CharacterClassCatalog.Swordsman))
                            rosterClass = CharacterClassCatalog.Swordsman;
                        if (Button(705, 357, 310, "召唤师 · 单人测试", rosterClass == CharacterClassCatalog.Summoner))
                            rosterClass = CharacterClassCatalog.Summoner;
                        if (Button(743, 445, 340, "确认留档并新建角色")) RecoveryRun(() => {
                            string name = roster.CheckName(rosterDraft);
                            recovery.Confirm(() => roster.CreateCampaign(name, rosterClass, config));
                            SceneManager.LoadScene(gameObject.scene.name);
                        });
                    }
                    if (Button(165, 445, 230, "取消") || Event.current.type == EventType.KeyDown &&
                        UnityKeyboardAdapter.FromKeyCode(Event.current.keyCode) == InputKey.Escape)
                    {
                        recoveryCreate = false;
                        recoveryArchive = recoveryNotice = null;
                        GUI.FocusControl(null);
                    }
                    Label(165, 553, 930, recoveryNotice ?? "取消不会更改任何文件。", small, 78);
                    return;
                }
                bool full = roster.Count >= CharacterRoster.Capacity;
                int i = 0;
                foreach (var slot in roster.Slots.Where(s => !s.Archived && s.Id != RosterId))
                {
                    int x = 165 + i % 2 * 480, y = 290 + i / 2 * 70;
                    bool archive = full && slot.Id != CharacterRoster.Original;
                    if (Button(x, y, archive ? 329 : 450, "切换 · " + slot.Name))
                    {
                        RecoveryRun(() => {
                            if (roster.Preview(slot.Id, config) == null) throw new InvalidOperationException("该角色也没有可读档案。");
                            roster.Select(slot.Id);
                            SceneManager.LoadScene(gameObject.scene.name);
                        });
                        return;
                    }
                    if (archive && Button(x + 339, y, 111, "归档"))
                    { recoveryArchive = slot.Id; recoveryNotice = null; return; }
                    i++;
                }
                if (!full && Button(740, 582, 355, "留档并新建角色"))
                { recoveryCreate = true; recoveryNotice = null; return; }
                Label(165, 500, 925, recoveryNotice ?? (full ? "席位已满，可先归档另一位角色。" : "原角色保留在名册中，修复后仍可切回。"), small, 70);
            }
            if (Button(165, 582, 245, "重新读取")) SceneManager.LoadScene(gameObject.scene.name);
        }
    }
}
