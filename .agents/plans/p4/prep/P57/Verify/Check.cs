using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using static DnfPixel.SideAdventures.SideActivity;
using static DnfPixel.SideAdventures.SideResult;
using static DnfPixel.SideAdventures.LanternScene;

static class Check
{
    static int checks;
    static CombatConfig config;
    static void Need(bool ok, string title)
    {
        if (!ok) throw new Exception(title);
        File.AppendAllText("checks.tsv", ++checks + "\tPASS\t" + title + "\n");
    }
    static void Reject(Action action, string title)
    {
        try { action(); }
        catch (Exception e) when (e is InvalidDataException || e is IOException || e is ArgumentException || e is InvalidOperationException)
        { Need(true, title); return; }
        throw new Exception(title);
    }
    static string Run() => Guid.NewGuid().ToString("N");
    static string PathOf(string root) => Path.GetFullPath(Path.Combine(root, "save.json"));
    static string Data(ProgressionService s) => File.ReadAllText(s.StorageDescription);
    static FileStream Block(string path) => new FileStream(path + ".writer", FileMode.CreateNew, FileAccess.ReadWrite,
        FileShare.None, 1, FileOptions.DeleteOnClose);
    static ProgressionService Open(string root) => ExpeditionFixture.Open(config, Path.GetFullPath(root),
        new ExpeditionOwner("owner", "default"), "swordsman");
    static SideStore Store(ProgressionService s, int version = 15) => new SideStore(s, "default", version);
    static string Upgrade(string root, int version) => CampaignDataFolder.UpgradeAdventures(Path.GetFullPath(root), config, version);
    static string Original(ProgressionService service)
    {
        var copy = service.Profile.Clone();
        copy.unlockedFeatures.RemoveAll(x => x.StartsWith(SideStore.Prefix, StringComparison.Ordinal));
        return ProfileCodec.Encode(copy);
    }
    static SideResult Win(SideStore s, SideActivity a) => s.FinishSolo(a, Run(), true, false);

    static void Locked()
    {
        foreach (SideActivity a in Enum.GetValues(typeof(SideActivity)))
        {
            string root = "锁档-" + a;
            var s = Open(root);
            string file = s.StorageDescription, journal = file + ".side.pending", original = Data(s);
            Upgrade(root, (int)a);
            var store = Store(s, (int)a);
            Need(store.FinishSolo(a, Run(), true, true) == Rejected && store.FinishSolo(a, Run(), false, false) == Rejected &&
                store.FinishSolo(a, "", true, false) == Rejected && !store.Pending && Data(s) == original, a + " practice/defeat/invalid");
            string run = Run(), request;
            using (Block(file))
            {
                Need(store.FinishSolo(a, run, true, false) == Retry && store.Pending && File.Exists(journal), a + " durable request before retry");
                request = File.ReadAllText(journal);
                Need(!store.State.FerryLamp && !store.State.LanternUnlocked && !store.State.MirrorBadge && Data(s) == original,
                    a + " no premature unlock");
                Need(Win(store, a) == Rejected && store.Choose(PaperKite, true) == Rejected && File.ReadAllText(journal) == request,
                    a + " cannot overwrite original request");
                for (int i = 0; i < 2; i++)
                {
                    store = Store(Open(root), (int)a);
                    Need(store.Pending && store.Retry() == Retry && Data(s) == original && File.ReadAllText(journal) == request,
                        a + " locked restart #" + i);
                }
            }
            var game = new Campaign(config, file);
            game.Sides = Store(game.Service, (int)a);
            game.Leave();
            Need(game.Pending && !game.Walking && !game.InRoom, a + " restart prevents abandoning or switching");
            game.Confirm();
            Need(!game.Pending && game.Walking && !File.Exists(journal) && Win(game.Sides, a) == AlreadyApplied,
                a + " campaign retry resolves exactly once");
            string paid = Data(s);
            File.WriteAllText(journal, request);
            store = Store(Open(root), (int)a);
            Need(store.Pending && store.Retry() == AlreadyApplied && !File.Exists(journal) && paid == Data(s),
                a + " interrupted after commit before request removal");
        }
    }

    static void Pair()
    {
        string B64(string v) => Convert.ToBase64String(Encoding.UTF8.GetBytes(v));
        string run = Run(), ticket = $"mirror.v1.{B64(run)}.{B64("player0")}.badge.default.{Run()}";
        bool Confirm(string r, string c, string t) => r == run && c == "default" && t == ticket;
        var s = Open("pair");
        string original = Original(s);
        var book = Store(s);
        foreach (string wrong in new[] { ticket.Replace("mirror", "expedition"), ticket.Replace("badge", "ending"),
            ticket.Replace("default", Run()), ticket.Replace(B64(run), B64(Run())), ticket + "extra" })
            Need(book.FinishPair(run, wrong, (_, _, _) => true) == Rejected && !book.Pending, "reject ticket type, seat, run, handle");
        Need(book.FinishPair(run, ticket, (_, _, _) => false) == Rejected && !book.Pending, "missing host evidence");
        using (Block(s.StorageDescription))
            Need(book.FinishPair(run, ticket, Confirm) == Retry && book.PairPending && !book.State.MirrorBadge, "pair write lock");
        book = Store(Open("pair"));
        Need(book.PairPending && book.Retry() == Retry && book.FinishPair(run, ticket, (_, _, _) => false) == Rejected &&
            !book.State.MirrorBadge && Win(book, MirrorHall) == Rejected, "pair retry requires original verified receipt");
        Need(book.FinishPair(run, ticket, Confirm) == Applied && book.State.MirrorBadge && !book.Pending, "pair complete");
        book = Store(Open("pair"));
        Need(book.FinishPair(run, ticket, Confirm) == AlreadyApplied && Win(book, MirrorHall) == AlreadyApplied &&
            Original(Open("pair")) == original, "pair to solo share grant without changing expedition");
        Need(Store(Open("old")).FinishPair(run, ticket, Confirm) == AlreadyApplied, "solo to pair shared grant");
    }

    static void Roster()
    {
        string root = Path.GetFullPath("同名");
        var sword = Open(root);
        var roster = new CharacterRoster(root);
        roster.Rename("default", "冬青");
        roster.CreateCampaign("青棠", "summoner", config);
        var id = roster.Selected;
        string file = roster.SavePath(id);
        var owner = new ExpeditionOwner("second", id);
        var seed = ExpeditionFixture.Open(config, "summonSeed", owner, "summoner");
        new ProfileStorage(file).Save(seed.Profile);
        var summon = ExpeditionFixture.Reload(config, root, owner, "summoner");
        Upgrade(root, 15);
        var other = new SideStore(summon, id);
        Need(!other.State.LanternUnlocked && Win(other, LanternWalk) == Applied && other.Choose(CopperLeaf, true) == Applied &&
            Win(other, MirrorHall) == Applied && !other.State.FerryLamp, "summoner direct v11 to v15 skips mist");
        Reject(() => new SideStore(summon, "default"), "reject swapped character path");
        roster.Select("default");
        roster.Rename(id, "夏叶");
        roster.Rename("default", "青棠");
        var self = Store(sword);
        Need(!self.State.QingTang06A && !self.State.MirrorBadge && Win(self, MistCrossing) == Applied, "reused display name inherits no state");
        roster.Select(id);
        other = new SideStore(ExpeditionFixture.Reload(config, root, owner, "summoner"), id);
        Need(other.State.QingTang06A && other.State.Scene == CopperLeaf && !other.State.MistSail &&
             other.State.MirrorBadge && Original(summon) == Original(seed), "switch back restores original stable character");
        using (Block(file))
        {
            Need(Win(other, MistCrossing) == Retry, "summoner pending on locked selected seat");
            Reject(() => roster.Select("default"), "roster cannot switch while terminal request is pending");
            Reject(() => roster.CreateCampaign("新旅人", "swordsman", config), "no new seat while pending");
        }
        Need(other.Retry() == Applied, "summoner first voyage after festival");
        roster.Select("default");
        Need(new CharacterRoster(root).Selected == "default", "switch after settlement");
    }

    static void Damage()
    {
        var s = Open("damage");
        string file = s.StorageDescription;
        var book = Store(s);
        Need(Win(book, MistCrossing) == Applied, "prepare paid state");
        File.WriteAllText(file, "broken");
        string archived = Upgrade("damage", 15);
        Need(File.ReadAllText(PathOf(archived)) == "broken", "damaged main retained before upgrade");
        var restored = new ProgressionService(config, new ProfileStorage(file));
        book = Store(restored);
        Need(book.State.FerryLamp && Win(book, MistCrossing) == AlreadyApplied &&
            new ProfileStorage(file).Load().Status == ProfileLoadStatus.Current, "backup restores paid copy without a second payout");
        File.WriteAllText(file, "broken");
        File.WriteAllText(file + ".bak", "broken2");
        Reject(() => new ProgressionService(config, new ProfileStorage(file)), "double damage blocks play");
        Need(File.ReadAllText(file) == "broken" && File.ReadAllText(file + ".bak") == "broken2", "double damage originals retained");
        foreach (var suffix in new[] { "", ".bak" })
        {
            string root = "future" + suffix;
            var fresh = Open(root);
            fresh.SaveNow(out _);
            string path = PathOf(root) + suffix;
            File.WriteAllText(path, "{\"version\":999}");
            Reject(() => Upgrade(root, 15), "reject unknown profile version " + suffix);
            Need(File.ReadAllText(path) == "{\"version\":999}", "preserve future file " + suffix);
        }
        var invalid = Open("stale");
        var obsolete = Store(invalid);
        Need(Win(Store(Open("stale")), LanternWalk) == Applied && Win(obsolete, MirrorHall) == Retry &&
             Store(Open("stale")).State.LanternUnlocked, "stale session cannot overwrite another win");
        var level1 = new ProgressionService(config, new ProfileStorage(PathOf("young")));
        level1.SaveNow(out _);
        Need(Win(Store(level1), MirrorHall) == Rejected, "unqualified character");
    }

    public static void Main()
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields = true });
        string fresh = Directory.CreateDirectory("初始建档").FullName;
        Need(Upgrade(fresh, 15) == null && Directory.GetFileSystemEntries(fresh).Length == 0,
            "empty directory is not a migration");
        var first = new Campaign(config, PathOf(fresh));
        CampaignDataFolder.MarkFirstCampaign(fresh, 15);
        Need(Upgrade(fresh, 15) == null && !Store(first.Service).State.MirrorBadge, "brand-new seat stamped before play");
        var s = Open("old");
        string old = Original(s);
        string bak = Upgrade("old", 13);
        Need(File.ReadAllText(PathOf(bak)) == Data(s), "v13 original intact");
        var book = Store(s, 13);
        Need(!book.State.MistSail && !book.State.FerryLamp && !book.State.MirrorBadge && !book.State.LanternUnlocked,
            "no inferred awards");
        Need(Win(book, MirrorHall) == Rejected && Win(book, LanternWalk) == Rejected, "future activities gated");
        Need(Win(book, MistCrossing) == Applied && book.State.FerryLamp, "first journey lights pier");
        Need(Original(s) == old && Win(book, MistCrossing) == AlreadyApplied, "second route idempotent");
        string file = s.StorageDescription;
        File.WriteAllText(file + ".wardrobe", "试衣");
        File.WriteAllText(file + ".bounties", "委托");
        string archived = Upgrade("old", 14);
        Need(File.ReadAllText(PathOf(archived) + ".wardrobe") == "试衣" &&
            File.ReadAllText(PathOf(archived) + ".bounties") == "委托" &&
            File.ReadAllText(PathOf(archived) + ".bak") == File.ReadAllText(file + ".bak"), "sidecars and backup preserved");
        Need(Upgrade("old", 14) == null, "idempotent migration");
        Need(Store(Open(archived), 13).State.FerryLamp, "v13 rollback via independent copy");
        Reject(() => Upgrade("old", 13), "do not downgrade live tree");
        book = Store(Open("old"), 14);
        Need(book.State.FerryLamp && !book.State.QingTang06A && book.State.Scene == Off &&
            book.Choose(CopperLeaf, true) == Rejected, "v14 migrated with dormant festival");
        Need(Win(book, LanternWalk) == Applied && book.State.LanternUnlocked && book.State.Scene == Off &&
            !book.State.QingTang06A, "lantern win unlocks without auto-equipping");
        foreach (var scene in new[] { CopperLeaf, PaperKite, Off })
        foreach (bool dress in new[] { true, false })
        {
            Need(book.Choose(scene, dress) == Applied, $"choose {scene} dress={dress}");
            book = Store(Open("old"), 14);
            Need(book.State.Scene == scene && book.State.QingTang06A == dress && book.State.FerryLamp,
                $"restart {scene} dress={dress}");
            string bytes = File.ReadAllText(file);
            using (Block(file))
                Need(book.Choose(scene, !dress) == Retry && book.State.QingTang06A == dress &&
                    !book.Pending && bytes == File.ReadAllText(file), $"write lock preserves outfit {scene} dress={dress}");
        }
        Need(book.Choose((LanternScene)88, true) == Rejected && Win(book, LanternWalk) == AlreadyApplied,
            "malformed choice and replay");
        book.Choose(PaperKite, true);
        archived = Upgrade("old", 15);
        Need(Store(Open(archived), 14).State.Scene == PaperKite, "v14 rollback retains festival");
        book = Store(Open("old"));
        Need(!book.State.MirrorBadge && Win(book, MirrorHall) == Applied && book.State.MirrorBadge &&
            book.State.QingTang06A && book.State.Scene == PaperKite, "v15 solo complete preserves town");
        Need(Original(Open("old")) == old, "all non-side profile fields unchanged");
        Locked(); Pair(); Roster(); Damage();
        Console.WriteLine("PASS " + checks + " character transaction checks");
    }
}
