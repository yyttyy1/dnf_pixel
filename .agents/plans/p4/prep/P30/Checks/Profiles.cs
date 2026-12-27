using System;
using System.IO;
using System.Linq;
using System.Security.AccessControl;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static System.IO.Path;

static partial class Probe
{
    static CombatConfig config;
    static int checks;

    static void Check(bool pass, string reason)
    {
        if (!pass) throw new Exception(reason);
        checks++;
    }

    static void Blocked(Action run, string message)
    {
        try { run(); }
        catch (InvalidOperationException e) when (e.Message.Contains(message)) { checks++; return; }
        throw new Exception("expected rejection: " + message);
    }

    sealed class Example
    {
        internal readonly string install, data, legacy, user, live;
        internal Example(string name)
        {
            string root = GetFullPath(Combine("模拟读写", name));
            Check(!Directory.Exists(root), "isolated fixture");
            install = Combine(root, "只读 安装");
            data = Directory.CreateDirectory(Combine(install, "暮铃之旅_Data")).FullName;
            legacy = Combine(install, "CampaignProfile");
            user = Combine(root, "用户 甲", "暮铃镇");
            live = Combine(user, "CampaignProfile");
        }
        internal string Open() => CampaignDataFolder.Open(data, user, false);
        internal string[] Backups => Directory.GetDirectories(user, "CampaignProfile.backup-*");
        internal string Save(string folder) => Combine(folder, "save.json");
        internal Campaign Create(string folder) => new Campaign(config, Save(folder));
    }

    static string Tree(string root) => string.Join("\n", Directory.GetFileSystemEntries(root, "*", SearchOption.AllDirectories)
        .OrderBy(n => n, StringComparer.Ordinal).Select(n => GetRelativePath(root, n) + " " +
            (Directory.Exists(n) ? "dir" : Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(n))))));

    // Apply an actual deny ACL only to a new synthetic subtree and restore it in finally.
    static void Deny(string path, FileSystemRights rights, Action action)
    {
        var dir = new DirectoryInfo(path);
        Check(path.StartsWith(GetFullPath("模拟读写") + DirectorySeparatorChar) &&
              (dir.Attributes & FileAttributes.ReparsePoint) == 0, "private ACL target");
        var before = dir.GetAccessControl();
        var restricted = dir.GetAccessControl();
        using var identity = WindowsIdentity.GetCurrent();
        restricted.AddAccessRule(new FileSystemAccessRule(identity.User, rights,
            InheritanceFlags.ContainerInherit | InheritanceFlags.ObjectInherit, PropagationFlags.None, AccessControlType.Deny));
        try
        {
            dir.SetAccessControl(restricted);
            if (rights.HasFlag(FileSystemRights.WriteData))
            {
                bool denied = false;
                try { using var probe = File.Create(Combine(path, "must-not-write")); }
                catch (UnauthorizedAccessException) { denied = true; }
                Check(denied, "write ACL inactive");
            }
            action();
        }
        finally
        {
            var restore = new DirectorySecurity();
            restore.SetSecurityDescriptorBinaryForm(before.GetSecurityDescriptorBinaryForm(), AccessControlSections.Access);
            dir.SetAccessControl(restore);
        }
    }

    static void Profiles()
    {
        var s = new Example("双职迁入");
        string sword = CharacterRoster.Original;
        var first = s.Create(s.legacy);
        Check(first.Service.SaveNow(out string status), status);
        var roster = new CharacterRoster(s.legacy);
        roster.CreateCampaign("归档剑士", CharacterClassCatalog.Swordsman, config);
        string archived = roster.Selected;
        roster.CreateCampaign("雨声", CharacterClassCatalog.Summoner, config);
        string mage = roster.Selected;
        roster.Archive(archived, true);
        int look = 0;
        foreach (string id in new[] { sword, archived, mage })
        {
            string path = roster.SavePath(id);
            var closet = new WardrobeStore(path);
            closet.Save(0);
            closet.Save(++look);
            File.WriteAllBytes(path + ".bounties", new byte[] {66,84,78,49,0,0,0,0,255,255,255,255});
            File.WriteAllText(path + ".rejected-曾损坏", "留存");
        }
        var prefs = new PreferenceStore(s.legacy);
        var settings = Preferences.Default(new ScreenMode(1366, 768));
        Check(prefs.Save(settings, out status), status);
        settings.Sound.Master = 23;
        Check(prefs.Save(settings, out status), status);
        var keys = InputProfile.CreateDefault();
        Check(keys.Assign(InputActionId.BasicAttack, InputKey.C, BindingConflictResolution.Swap).Changed, "key swap");
        Check(new InputSettingsStore(Combine(s.legacy, "input.json")).Save(keys), "key store");
        Directory.CreateDirectory(Combine(s.legacy, "空目录"));
        File.WriteAllText(Combine(Directory.CreateDirectory(Combine(s.legacy, "recovery-拒绝")).FullName, "旧档"), "原件");
        foreach (var file in Directory.GetFiles(s.legacy, "*", SearchOption.AllDirectories))
            File.SetAttributes(file, File.GetAttributes(file) | FileAttributes.ReadOnly);

        string was = Tree(s.legacy);
        Deny(s.install, FileSystemRights.Write | FileSystemRights.Delete | FileSystemRights.DeleteSubdirectoriesAndFiles, () => {
            string live = CampaignDataFolder.Open(s.data, s.user, false, out string notice);
            Check(live == s.live && notice.Contains("已迁入"), "first open");
            Check(Tree(s.legacy) == was && Tree(live) == was && Tree(s.Backups.Single()) == was, "three byte-identical trees");
            var current = new CharacterRoster(live);
            Check(current.Selected == mage && current.Get(archived).Archived && current.Count == 2, "roster and archive");
            foreach (var slot in current.Slots)
            {
                Check(current.Preview(slot.Id, config).classId == slot.ClassId, "valid class");
                string path = current.SavePath(slot.Id);
                Check(new WardrobeStore(path).Load(out _) == (slot.Id == sword ? 1 : slot.Id == archived ? 2 : 3), "wardrobe");
                Check(new BountyBook(config, path, current.Preview(slot.Id, config)).Message == null, "medals");
                Check(!File.GetAttributes(path).HasFlag(FileAttributes.ReadOnly), "writable new copy");
            }
            Check(new InputSettingsStore(Combine(live, "input.json")).Load().Profile.GetKey(InputActionId.BasicAttack) == InputKey.C, "key reload");
            Check(new PreferenceStore(live).Load(default, out _).Equals(settings), "settings reload");
            var game = new Campaign(config, current.SavePath(mage), current.Get(mage).ClassId);
            Check(game.Service.SaveNow(out string result), result);
            current.Rename(mage, "新雨声");
            string changed = Tree(live);
            Check(changed != was && CampaignDataFolder.Open(s.data, s.user, false, out notice) == live && notice.Contains("未合并"), "prefer user");
            Check(Tree(live) == changed && new CharacterRoster(live).Get(mage).Name == "新雨声", "no refresh");
            Check(Tree(s.legacy) == was && Tree(s.Backups.Single()) == was, "independent original and backup");
        });
        Console.WriteLine("PASS read-only installation + three seats + archive + settings + input + wardrobe + medals + no refresh");
    }
}
