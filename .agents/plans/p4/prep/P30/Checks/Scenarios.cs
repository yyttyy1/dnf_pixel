using System;
using System.IO;
using System.Linq;
using System.Security.AccessControl;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using static System.IO.Path;

static partial class Probe
{
    public static void Main()
    {
        Check(!Directory.Exists("模拟读写") && new DirectoryInfo(".").Parent.Name == "p4-prep-p30", "private sandbox");
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        Clean();
        Profiles();
        Older();
        Failures();
        Paths();
        Redirects();
        Recovery();
        Console.WriteLine("PASS " + checks + " checks");
    }

    static void Clean()
    {
        var s = new Example("新档");
        Deny(s.install, FileSystemRights.Write, () => {
            string root = s.Open();
            Check(root == s.live && s.Create(root).Service.SaveNow(out _), "fresh game");
            Check(s.Open() == root && new ProfileStorage(s.Save(root)).Load().Profile != null, "fresh reopen");
            Check(!Directory.Exists(s.legacy) && !s.Backups.Any(), "no install writes");
        });
        var editor = new Example("编辑器");
        string assets = Directory.CreateDirectory(Combine(editor.install, "Assets")).FullName;
        string debug = CampaignDataFolder.Open(assets, null, true);
        Check(debug == Combine(editor.install, ".agents", "tmp", "campaign-editor-save"), "isolated editor");
        Check(!Directory.Exists(editor.user) && !Directory.Exists(editor.legacy), "no external save");
        Console.WriteLine("PASS fresh save + reload, Chinese paths, isolated editor");
    }

    static void Older()
    {
        var s = new Example("v5升级");
        Directory.CreateDirectory(s.legacy);
        string old = s.Save(s.legacy);
        File.Copy("seed.v5.json", old);
        string root = s.Open();
        Check(Tree(s.legacy) == Tree(root), "v5 unchanged before J20");
        var game = s.Create(root);
        Check(game.Service.SaveNow(out string reason), reason);
        Check(File.ReadAllBytes(s.Save(root) + ".v5.original").SequenceEqual(File.ReadAllBytes(old)), "J20 v5 original");
        Check(Tree(s.legacy) == Tree(s.Backups.Single()) && s.Create(s.Open()).P.level == game.P.level, "v6 reload");
        Console.WriteLine("PASS P21 v5 seed + J20 version upgrade and reread");
    }

    static void Failures()
    {
        var s = new Example("读写失败");
        s.Create(s.legacy);
        string original = Tree(s.legacy);
        Directory.CreateDirectory(s.user);
        Deny(s.user, FileSystemRights.Write, () => Blocked(() => s.Open(), "不可写"));
        Deny(s.legacy, FileSystemRights.ListDirectory, () => Blocked(() => s.Open(), "旧档"));
        using (File.Open(s.Save(s.legacy), FileMode.Open, FileAccess.ReadWrite, FileShare.None))
            Blocked(() => s.Open(), "迁入未完成");
        Check(!Directory.Exists(s.live) && Tree(s.legacy) == original && !s.Backups.Any(), "no empty publish");
        using (new FileStream(Combine(s.user, "CampaignProfile.opening"), FileMode.CreateNew, FileAccess.Write,
                              FileShare.None, 1, FileOptions.DeleteOnClose))
            Blocked(() => s.Open(), "占用");
        Check(!Directory.Exists(s.live), "migration serialized");
        Check(Tree(s.Open()) == original && Tree(s.Backups.Single()) == original, "recovered after lock");
        Deny(s.live, FileSystemRights.Write, () => Blocked(() => s.Open(), "不可写"));
        File.SetAttributes(s.Save(s.live), FileAttributes.ReadOnly);
        Blocked(() => s.Open(), "只读");
        File.SetAttributes(s.Save(s.live), FileAttributes.Normal);
        Check(Tree(s.Open()) == original, "live write recovered");
        var f = new Example("名册冲突");
        f.Create(f.legacy);
        string list = Combine(f.legacy, "characters.json");
        File.WriteAllText(list, "损坏");
        string source = Tree(f.legacy);
        Blocked(() => f.Open(), "名册");
        Check(Tree(f.legacy) == source && !Directory.Exists(f.live) && !f.Backups.Any(), "blocked incomplete migration");
        string preserved = f.legacy + "-现场";
        Directory.Move(f.legacy, preserved);
        Blocked(() => f.Open(), "未完成");
        Check(!Directory.Exists(f.live), "pending ignored, no new default");
        Directory.Move(preserved, f.legacy);
        File.Move(list, list + ".rejected");
        Check(Tree(f.Open()) == Tree(f.legacy) && f.Backups.Length == 1, "repair and retry");
        Directory.Move(f.live, f.live + "-保留");
        Blocked(() => f.Open(), "旧档备份");
        Directory.Move(f.legacy, preserved);
        Blocked(() => f.Open(), "旧档备份");
        Check(!Directory.Exists(f.live), "missing live must not reset");
        Console.WriteLine("PASS ACL denial, exclusive locks, mid-import failure, quarantine and retry");
    }

    static void Paths()
    {
        var s = new Example("路径冲突");
        s.Create(s.legacy);
        foreach (var user in new[] { "", "relative", "D:folder", @"\rooted", Combine(s.user, "..", "误入") })
            Blocked(() => CampaignDataFolder.Open(s.data, user, false), "用户存档目录不可用");
        foreach (var user in new[] { s.install, s.legacy, Combine(s.legacy, "误入") })
            Blocked(() => CampaignDataFolder.Open(s.data, user, false), "重叠");
        Directory.CreateDirectory(s.user);
        File.WriteAllText(s.live, "冲突文件");
        Blocked(() => s.Open(), "重名");
        Check(File.ReadAllText(s.live) == "冲突文件", "file target untouched");
        File.Move(s.live, s.live + "-冲突");
        Directory.CreateDirectory(s.live);
        Blocked(() => s.Open(), "为空");
        File.WriteAllText(Combine(s.live, "preferences.json"), "只有设置");
        Blocked(() => s.Open(), "不完整");
        Check(!File.Exists(s.Save(s.live)) && !s.Backups.Any(), "partial target never filled");
        Directory.Move(s.live, s.live + "-残留");
        Check(Tree(s.Open()) == Tree(s.legacy), "target conflict recoverable");
        Console.WriteLine("PASS path overlap, invalid absolute paths, existing empty/partial/conflicting targets");
    }

    static void Redirects()
    {
        var s = new Example("改向");
        s.Create(s.legacy);
        string other = Directory.CreateDirectory(Combine(GetDirectoryName(s.install), "不可触及")).FullName;
        string target = Combine(other, "测试档");
        File.WriteAllText(target, "保留");
        string was = Tree(other);
        string parent = GetDirectoryName(s.user);
        Directory.CreateSymbolicLink(parent, other);
        Blocked(() => s.Open(), "重定向");
        Directory.Delete(parent);
        Directory.CreateDirectory(s.user);
        Directory.CreateSymbolicLink(s.live, other);
        Blocked(() => s.Open(), "重定向");
        Directory.Delete(s.live);
        string leaf = s.Save(s.legacy) + ".wardrobe";
        File.CreateSymbolicLink(leaf, target);
        Blocked(() => s.Open(), "重定向");
        File.Delete(leaf);
        string branch = Combine(s.legacy, "Characters");
        Directory.CreateSymbolicLink(branch, other);
        Blocked(() => s.Open(), "重定向");
        Directory.Delete(branch);
        Check(!Directory.Exists(s.live) && !s.Backups.Any(), "no publish through links");
        s.Open();
        File.CreateSymbolicLink(Combine(s.live, "input.json"), target);
        Blocked(() => s.Open(), "重定向");
        File.Delete(Combine(s.live, "input.json"));
        Check(s.Open() == s.live && Tree(other) == was, "redirects untouched");
        Console.WriteLine("PASS actual symbolic links in parent, destination, source, subtree and live input");
    }

    static void Recovery()
    {
        var s = new Example("双损");
        Directory.CreateDirectory(s.legacy);
        File.WriteAllText(s.Save(s.legacy), "损坏 的主档");
        File.WriteAllText(s.Save(s.legacy) + ".bak", "损坏 的备份");
        var roster = new CharacterRoster(s.Open());
        Check(roster.Preview(roster.Selected, config) == null, "no fictitious profile");
        var recovery = ProfileRecovery.Capture(s.Save(s.live), roster.CatalogFor(roster.Selected, config));
        Check(recovery != null && Tree(s.live) == Tree(s.legacy), "J20 recovery offered");
        recovery.Confirm(() => roster.CreateCampaign("新旅途", CharacterClassCatalog.Summoner, config));
        Check(new CharacterRoster(s.Open()).Selected != CharacterRoster.Original &&
              Tree(s.legacy) == Tree(s.Backups.Single()) && Tree(s.legacy) == Tree(recovery.ArchiveDirectory), "new seat without erasure");

        var f = new Example("发布中断");
        f.Create(f.legacy);
        string id = Guid.NewGuid().ToString("N");
        var backup = Directory.CreateDirectory(Combine(f.user, "CampaignProfile.backup-" + id)).FullName;
        File.Copy(f.Save(f.legacy), f.Save(backup));
        var interrupted = Directory.CreateDirectory(Combine(f.user, "CampaignProfile.pending-" + id + "-working")).FullName;
        File.WriteAllText(f.Save(interrupted), "中断后不能信任此目录");
        Check(Tree(f.Open()) == Tree(f.legacy) && Tree(backup) == Tree(f.legacy), "interrupted rename reimports from source");
        string input = Combine(f.live, "input.json");
        File.WriteAllText(input, "保留现有配置");
        using (File.Open(input, FileMode.Open, FileAccess.ReadWrite, FileShare.None))
            Blocked(() => f.Open(), "占用");
        Check(f.Open() == f.live && File.ReadAllText(input) == "保留现有配置", "locked keys not reset");
        Console.WriteLine("PASS dual corruption and J20 recovery, interrupted rename, no reset under key file lock");
    }
}
