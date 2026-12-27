using System;
using System.IO;
using System.Linq;
using System.Web.Script.Serialization;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;

// Inject combat outcomes, never grants, flags, money or lamp state.
namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal void TestFinishWave()
        {
            foreach (var e in Enemies) DamageEnemy(e, e.MaxHealth, "J04");
            CheckRoom();
        }
        internal void TestRescue() => Emit(CombatEventType.WallStunned, Enemies[0].InstanceId,
            null, 0, X, Y, "gate_wall_charge");
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        internal void TestEnter(string routeId, string node)
        {
            if (!First.EnterChapter(routeId, node, out string error)) throw new Exception(error);
            Battle = First.Battle;
            NewRound();
        }
    }

    static class Checks
    {
        static int checks, failures;
        static CombatConfig config;
        static ProgressionCatalog catalog;
        static string dir;
        static FileStream Lock(string path) => File.Open(path, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
        static string Snapshot(string file) => Convert.ToBase64String(File.ReadAllBytes(file));
        static void Check(bool ok, string label)
        {
            checks++;
            if (ok) return;
            failures++;
            Console.Error.WriteLine("FAIL: " + label);
        }
        static void Reject<T>(Action action, string label) where T : Exception
        {
            try { action(); }
            catch (T) { Check(true, label); return; }
            Check(false, label);
        }
        static void Group(string name, Action action)
        {
            int start = checks, before = failures;
            action();
            Console.WriteLine($"{name}: {checks - start} checks, {failures - before} failed");
        }

        static int Main(string[] args)
        {
            config = new JavaScriptSerializer().Deserialize<CombatConfig>(File.ReadAllText(args[0]));
            catalog = new ProgressionCatalog(config);
            dir = args[1];
            Group("M3 v2 -> new slots, archive and reload", Roster);
            Group("roster prepare failure, capacity, backups", RosterRecovery);
            Group("wardrobe and bounty locks, backups", Sidecars);
            Group("first clear, boss, gilt, recovery", () => Settlement(false));
            Group("rescue, retry and persistence", () => Settlement(true));
            Console.WriteLine($"J04: {checks} checks, {failures} failed");
            return failures == 0 ? 0 : 1;
        }

        static void Settlement(bool rescue)
        {
            string home = Path.Combine(dir, rescue ? "救援" : "普通胜利");
            string path = Path.Combine(home, "save.json"), marks = path + ".bounties";
            var game = new Campaign(config, path);
            var book = new BountyBook(config, path, game.P);
            game.Signal += e => book.Observe(e, game.Battle, game.P);
            void Block(Action outcome, string name)
            {
                string before = Snapshot(path), profile = ProfileCodec.Encode(game.P);
                string old = File.Exists(path + ".bak") ? Snapshot(path + ".bak") : null;
                using (Lock(path + ".writer"))
                {
                    outcome();
                    game.Tick(default);
                    game.Leave();
                    game.Confirm();
                    Check(game.InRoom && game.Pending && !game.Cleared, name + " cannot bypass");
                    Check(profile == ProfileCodec.Encode(game.P) && before == Snapshot(path)
                        && old == (File.Exists(path + ".bak") ? Snapshot(path + ".bak") : null), name + " disk + memory atomicity");
                    Check(!game.TownVisualState.GateLit && !game.TownVisualState.AllLit && !game.TownVisualState.LamplighterRescued,
                        name + " no lights");
                    Check(!book.Gilt(0) && !book.Ready(2) && !book.Save(2) && !File.Exists(marks), name + " no medal");
                }
            }
            game.TestEnter("standard", "C1-01");
            Block(game.Battle.TestFinishWave, "first clear");
            Check(!book.Ready(0) && !book.Save(0) && !game.P.claimedRewards.Contains("c1_c01_clear"), "no early kill or reward");
            game.Confirm();
            Check(!game.Pending && game.Cleared && book.Ready(0) && game.P.claimedRewards.Count(x => x == "c1_c01_clear") == 1
                && game.Service.MaterialCount(WorldService.KeyMaterial) == 1, "first clear retry once");
            game.Leave();
            Check(game.First.ClaimChapter("standard", "claim:patrol_report", "report").Ok, "deliver");
            var town = new WorldService(game.Service);
            using (Lock(path + ".writer"))
                Check(!town.Repair("bridge", "repair").Ok && !game.TownVisualState.BridgeOpen &&
                    game.Service.MaterialCount(WorldService.KeyMaterial) == 1, "locked repair preserves cord");
            Check(town.Repair("bridge", "repair").Ok && game.TownVisualState.BridgeOpen, "repair retry");
            Check(game.First.ClaimChapter("bridge", "claim:route_survey", "survey").Ok &&
                game.First.ClaimChapter("bridge", "claim:tower_briefing", "brief").Ok, "survey and briefing");
            book.Reconcile(game.P);
            Check(!book.Ready(1) && !book.Save(1), "survey is not a kill");
            game.TestEnter("bridge", "C1-04");
            if (rescue)
            {
                Block(game.Battle.TestRescue, "rescue");
                game.Confirm();
                Check(!game.Pending && game.TownVisualState.AllLit && game.TownVisualState.LamplighterRescued,
                    "rescue retry lights whole street");
                game.Battle.TestRescue();
                game.Tick(default);
                Check(game.P.claimedRewards.Count(x => x == "c1_h01_lamplighter") == 1 && new Campaign(config, path).TownVisualState.AllLit,
                    "rescue replay pays once and survives reopen");
                return;
            }
            Block(game.Battle.TestFinishWave, "boss");
            using (Lock(marks + ".lock"))
            {
                game.Confirm();
                Check(!game.Pending && game.Cleared && game.TownVisualState.GateLit && !game.TownVisualState.AllLit &&
                    game.P.claimedRewards.Count(x => x == "c1_c04_boss") == 1, "boss retry gate only");
                Check(book.Ready(2) && book.NeedsSave && !File.Exists(marks) && !book.Save(-1), "blocked gilding stays retryable");
                Check(!book.Gilt(0), "pending gilding is not awarded");
            }
            Check(book.Save(-1) && book.Gilt(0) && !book.NeedsSave && !book.Save(-1) && book.Save(2), "gilt confirmed once");
            game.Leave();
            var reloaded = new Campaign(config, path);
            var worn = new BountyBook(config, path, reloaded.P);
            Check(reloaded.TownVisualState.GateLit && !reloaded.TownVisualState.AllLit && worn.Gilt(0) && worn.Worn == 2,
                "gate and gilt survive reload");
            string backup = Snapshot(path + ".bak");
            File.WriteAllText(path, "corrupt");
            var recovered = new Campaign(config, path);
            var prior = new BountyBook(config, path, recovered.P);
            Check(!recovered.TownVisualState.GateLit && !recovered.P.claimedRewards.Contains("c1_c04_boss") && !prior.Ready(2), "main backup predates boss");
            Check(!prior.Gilt(0) && !prior.Claimed(2) && prior.Worn < 0, "older progress masks future sidecar awards");
            Check(recovered.Service.SaveNow(out _) && Snapshot(path + ".bak") == backup &&
                Directory.GetFiles(home, "save.json.rejected-*").Length == 1, "main repair retains good backup and corrupt original");
        }

        static void RosterRecovery()
        {
            string home = Path.Combine(dir, "失败回滚"), db = Path.Combine(home, "characters.json");
            var list = new CharacterRoster(home);
            Action<string> create = file => { new Campaign(config, file); };
            create(list.SavePath(list.Selected));
            list.Create("丙", create);
            string dbBefore = Snapshot(db), last = list.Selected, unpublished = null;
            Reject<IOException>(() => list.Create("未入册", file => {
                unpublished = file;
                create(file);
                throw new IOException("synthetic failure after profile write");
            }), "late failure");
            Check(unpublished != null && !File.Exists(unpublished) && !File.Exists(db + ".tmp"), "unpublished slot and temporary manifest cleaned");
            Check(list.Selected == last && list.Count == 2 && new CharacterRoster(home).Selected == last && Snapshot(db) == dbBefore,
                "failed commit preserves both copies of roster state");
            list.Select(CharacterRoster.Original);
            list.Archive(last, true);
            for (int i = list.Count; i < CharacterRoster.Capacity; i++) list.Create("新剑" + i, create);
            Reject<ArgumentException>(() => list.Archive(last, false), "no space for restore");
            Reject<ArgumentException>(() => list.Create("已满", create), "no space for creation");
            Check(list.Get(last).Archived && list.Count == CharacterRoster.Capacity, "capacity rollback");
            list.Rename(last, "丁");
            string bak = Snapshot(db + ".bak");
            File.WriteAllText(db, "broken");
            list = new CharacterRoster(home);
            Check(list.Notice != null && list.Count == CharacterRoster.Capacity && list.Get(last).Name == "丙", "roster backup");
            list.Rename(last, "戊");
            Check(new CharacterRoster(home).Get(last).Name == "戊" && Snapshot(db + ".bak") == bak
                && Directory.GetFiles(home, "characters.json.rejected-*").Length == 1, "roster repair and original retained");
            File.WriteAllText(db, "bad1"); File.WriteAllText(db + ".bak", "bad2");
            list = new CharacterRoster(home);
            Reject<InvalidOperationException>(() => list.Rename(list.Selected, "己"), "unreadable roster read-only");
            Check(File.ReadAllText(db) == "bad1" && File.ReadAllText(db + ".bak") == "bad2", "unreadable pair kept");
        }

        static void Sidecars()
        {
            string home = Path.Combine(dir, "旁档");
            var roster = new CharacterRoster(home);
            new LegacyImport(Path.Combine(dir, "bridge.json"), catalog).Publish(roster, "桥边");
            string path = roster.SavePath(roster.Selected), w = path + ".wardrobe", b = path + ".bounties";
            var game = new Campaign(config, path);
            string before = Snapshot(path);
            var looks = new WardrobeStore(path);
            BountyBook Open() => new BountyBook(config, path, game.P);
            var book = Open();
            looks.Save(2);
            using (Lock(w)) Reject<IOException>(() => looks.Save(3), "wardrobe writer lock");
            Check(looks.Load(out _) == 2 && !File.Exists(w + ".bak"), "look unchanged after blocked write");
            using (Lock(b + ".lock")) Check(!book.Save(0) && !book.Claimed(0) && book.Worn < 0 && !File.Exists(b), "blocked title issuance");
            Check(book.Save(0) && book.Save(2) && Open().Worn == 2, "retry and second title");
            looks.Save(3);
            string oldLook = Snapshot(w + ".bak"), oldBook = Snapshot(b + ".bak");
            File.WriteAllText(w, "corrupt"); File.WriteAllText(b, "corrupt");
            book = Open();
            Check(looks.Load(out string warning) == 2 && warning != null && book.Claimed(0) && book.Worn == 0 && !book.Claimed(2), "both sidecar backups");
            looks.Save(1);
            Check(book.Save(2) && Open().Worn == 2 && looks.Load(out _) == 1 && oldLook == Snapshot(w + ".bak")
                && oldBook == Snapshot(b + ".bak"), "repair without rotating damaged data over last backup");
            Check(before == Snapshot(path) && Directory.GetFiles(Path.GetDirectoryName(path), "*.invalid.*").Length == 1
                && Directory.GetFiles(Path.GetDirectoryName(path), "*.damaged").Length == 1, "preserve invalid and main files");
        }

        static void Roster()
        {
            string home = Path.Combine(dir, "名册"), db = Path.Combine(home, "characters.json");
            var list = new CharacterRoster(home);
            string original = list.SavePath(list.Selected);
            new Campaign(config, original);
            new WardrobeStore(original).Save(1);
            string current = Snapshot(original), remap = Snapshot(Path.Combine(dir, "input.json"));
            string bridge = Path.Combine(dir, "bridge.json"), clock = Path.Combine(dir, "clock.json");
            string bridgeRaw = Snapshot(bridge), clockRaw = Snapshot(clock);
            string copy = Path.Combine(dir, "复制档.json");
            File.Copy(bridge, copy);
            File.Copy(clock, copy + ".bak");
            var preview = new LegacyImport(copy, catalog);
            Check(!File.Exists(db) && !Directory.Exists(Path.Combine(home, "Characters")), "disk-free preview");
            Reject<ArgumentException>(() => preview.Publish(list, "初行剑士"), "duplicate original");
            File.WriteAllText(copy, "broken");
            Reject<InvalidOperationException>(() => preview.Publish(list, "改动"), "changed since preview");
            Reject<ArgumentException>(() => new LegacyImport(copy, catalog), "no implicit sibling fallback");
            File.Copy(bridge, copy, true);
            using (Lock(db + ".writer")) Reject<IOException>(() => preview.Publish(list, "锁定"), "roster busy");
            Check(list.Count == 1 && !File.Exists(db) && !Directory.Exists(Path.Combine(home, "Characters")), "no partial slot");
            var stale = new CharacterRoster(home);
            preview.Publish(list, "　雾桥·A　");
            string a = list.Selected, pathA = list.SavePath(a);
            Check(a != CharacterRoster.Original && list.Get(a).Name == "雾桥·A", "new normalized slot");
            Reject<InvalidOperationException>(() => preview.Publish(stale, "过期"), "stale roster");
            Reject<ArgumentException>(() => preview.Publish(list, "雾桥·ａ"), "case and width duplicate");
            Reject<ArgumentException>(() => list.Archive(a, true), "active slot protected");
            var backup = new LegacyImport(copy + ".bak", catalog);
            backup.Publish(list, "钟楼");
            string b = list.Selected, pathB = list.SavePath(b);
            Check(a != b && pathA != pathB && pathB != original && pathA != original, "distinct paths");
            Check(new CharacterRoster(home).Selected == b, "selection persists");
            CheckImported(pathA, preview, true);
            CheckImported(pathB, backup, false);
            string beforeA = Snapshot(pathA), beforeB = Snapshot(pathB);
            new WardrobeStore(pathA).Save(2);
            new WardrobeStore(pathB).Save(3);
            Check(new BountyBook(config, pathA, preview.After).Save(0), "bridge first title");
            Check(new BountyBook(config, pathB, backup.After).Save(2), "clock boss title");
            list.Archive(a, true);
            Reject<ArgumentException>(() => list.Select(a), "archived not selectable");
            Reject<ArgumentException>(() => preview.Publish(list, "雾桥·ａ"), "archived name reserved");
            Reject<ArgumentException>(() => list.Rename(b, "雾桥·A"), "cannot rename over archive");
            Reject<ArgumentException>(() => list.Archive(CharacterRoster.Original, true), "original protected");
            list = new CharacterRoster(home);
            Check(list.Count == 2 && list.Get(a).Archived && list.Selected == b, "archive survives reopen");
            list.Archive(a, false);
            list.Rename(a, "雾桥·B");
            foreach (string id in new[] { a, b, CharacterRoster.Original, a })
            {
                list.Select(id);
                list = new CharacterRoster(home);
                string path = list.SavePath(list.Selected);
                var game = new Campaign(config, path);
                var book = new BountyBook(config, path, game.P);
                Check(path == (id == a ? pathA : id == b ? pathB : original), "stable path on switch");
                Check(new WardrobeStore(path).Load(out _) == (id == a ? 2 : id == b ? 3 : 1), "isolated wardrobe");
                Check(book.Worn == (id == a ? 0 : id == b ? 2 : -1) && book.Claimed(0) == (id == a)
                    && book.Claimed(2) == (id == b), "isolated titles");
                Check(game.TownVisualState.AllLit == (id == a) && game.TownVisualState.GateLit == (id != CharacterRoster.Original), "isolated town");
            }
            Check(Snapshot(original) == current && Snapshot(pathA) == beforeA && Snapshot(pathB) == beforeB, "all progress byte-stable");
            Check(Snapshot(bridge) == bridgeRaw && Snapshot(clock) == clockRaw && Snapshot(copy) == bridgeRaw
                && Snapshot(copy + ".bak") == clockRaw && Snapshot(Path.Combine(dir, "input.json")) == remap, "source, explicit backup and remap intact");
        }

        static void CheckImported(string path, LegacyImport draft, bool bridge)
        {
            string prior = Snapshot(path);
            var game = new Campaign(config, path);
            var p = game.P;
            var state = game.TownVisualState;
            SaveEnvelope.Decode(File.ReadAllText(path), out int version, out _);
            Check(version == SaveEnvelope.CurrentVersion && draft.Before.presets.Count == 2 && p.presets.Count == 3, "version and presets");
            Check(draft.Before.presets.All(a => p.presets.Any(b => a.id == b.id && a.weapon == b.weapon)) &&
                draft.Before.inventory.All(a => p.inventory.Any(b => a.instanceId == b.instanceId && a.itemId == b.itemId)), "legacy slots and items");
            Check(state.BridgeOpen == bridge && state.ClockRinging != bridge && state.GateLit && state.AllLit == bridge
                && state.LamplighterRescued == bridge && p.claimedRewards.Contains("c1_h01_lamplighter") == bridge, "legacy town and receipt");
            Check(game.Service.MaterialCount(WorldService.KeyMaterial) == 0 && p.world.worldFlags.Contains("clear:C1-04")
                && p.claimedRewards.Count(x => x == "c1_c04_boss") == 1, "spent cord and single boss grant");
            Check(ProfileCodec.Encode(p) == ProfileCodec.Encode(draft.After) && prior == Snapshot(path), "idempotent import");
            Check(!File.Exists(path + ".wardrobe") && !File.Exists(path + ".bounties"), "no sidecar inheritance");
        }
    }
}
