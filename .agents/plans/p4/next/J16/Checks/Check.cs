using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Input
{
    // J07 replay keyboard boundary. No Unity input or display.
    public static class UnityKeyboardAdapter
    {
        internal static InputKey Down;
        internal static int X, Y;
        public static bool IsDown(InputKey key) => key != InputKey.None && key == Down;
        public static bool IsHeld(InputKey key) => key == InputKey.LeftArrow ? X < 0 : key == InputKey.RightArrow ? X > 0 :
            key == InputKey.UpArrow ? Y < 0 : key == InputKey.DownArrow && Y > 0;
    }
    internal static class MenuKeys
    {
        internal static InputActionId Key;
        internal static InputActionId Read(InputRouter keys) => Key;
    }
}

namespace DnfPixel.Adventure
{
    // As in J15, host the candidate's actual Homecoming.cs without an engine scene.
    public sealed partial class M4Game
    {
        enum AtlasPage { Closed, Roster, Residents }
        AtlasPage atlas;
        int storyIndex, rosterPage;
        bool rosterArchive, settingsOpen;
        string RosterId => throw new Exception("Unexpected roster transfer");
        void RosterPick(string id) => throw new Exception("Unexpected roster");
        void SetAtlas(AtlasPage page) => throw new Exception("Unexpected journal");
        void Fence() => world.Freeze();
        void SyncPanel() => throw new Exception("Unexpected panel");
        void DrawStage() => world.Sync();
        bool PreferencesFrame() => false;
        void ToggleSfx() => throw new Exception("Unexpected mute");
        void Shortcut(int id) => throw new Exception("Unexpected shortcut");
        partial void OpenEchoHunt() => throw new Exception("Unexpected echo");
        StoryBook ReadStory() => new StoryBook(P.claimedRewards, P.world.worldFlags, P.world.landmarkChoice,
            game.TownVisualState.LamplighterRescued, game.Ended);

        Campaign game;
        CampaignControls controls;
        InputRouter keys;
        WorldDriver world;
        CombatConfig config;
        string path;
        string[] operations;
        int rooms, reloads, firstEnd, rematches, crafts;
        GameProfile P => game.P;
        string Snapshot => ProfileCodec.Encode(P);
        static string Bytes(string file) => File.Exists(file) ? Convert.ToBase64String(File.ReadAllBytes(file)) : "-";
        string Receipt => Snapshot + "|" + Bytes(path) + "|" + Bytes(path + ".bak");
        const string Assets = "Project/Assets/";
        readonly byte[] broken = File.ReadAllBytes(Assets + "Resources/TownV02/broken.bytes");
        readonly byte[] repaired = File.ReadAllBytes(Assets + "Resources/TownV02/repaired.bytes");
        FileStream Block() => new FileStream(path+".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);

        void Check(bool ok, string error)
        {
            if (!ok) throw new Exception($"{error}: Lv{P.level}, {P.claimedRewards.Count} claims, {game.Objective}, {game.Message}");
        }

        void Load()
        {
            string before = game == null ? null : Receipt;
            game = new Campaign(config, path);
            game.ShowSummit = OpenSummit;
            game.ShowHomecoming = first => { if (first) ++firstEnd; else ++rematches; OpenHomecoming(first); };
            keys = new InputRouter(new InputSettingsStore(path+".input"));
            controls = new CampaignControls(game, keys);
            world = controls.OpenWorld(broken, repaired);
            visitPage = VisitPage.Closed;
            if (before != null)
            {
                var slot = new ProfileStorage(path).Load();
                Check(slot.Status == ProfileLoadStatus.Current && ProfileCodec.Encode(slot.Profile) == Snapshot && before == Receipt,
                      "Main save did not round-trip");
                ++reloads;
            }
            Check(game.Walking && world.Near == "gate" && !game.Pending && game.Selected == 0, "South gate spawn");
        }

        void Press(InputKey key = InputKey.Z, int x = 0, int y = 0)
        {
            Check(visitPage == VisitPage.Closed, "Menu owns input");
            UnityKeyboardAdapter.Down = key;
            UnityKeyboardAdapter.X = x;
            UnityKeyboardAdapter.Y = y;
            world.Frame(game.Trail.Active ? 40f : CombatFrameClock.TickMs, false);
        }

        void Play(CombatCommand c) => Press(c.BasicAttack ? InputKey.X : c.Guard ? InputKey.D :
            c.Break ? InputKey.S : c.Chase ? InputKey.A : c.Jump ? InputKey.C : InputKey.None, c.Horizontal, c.Depth);

        void SelectGate(string expected)
        {
            Check(game.Walking && world.Near == "gate", "Not at gate");
            Press();
            Check(game.SiteRoutes, "Gate did not open");
            for (int i = 0; i < game.SiteCount && !game.Objective.StartsWith(expected); ++i) Press(InputKey.DownArrow);
            Check(game.Objective.StartsWith(expected), "Missing option " + expected);
            Press();
        }

        void SelectVisit(string text)
        {
            int pos = visitChoices.FindIndex(c => c.text.Contains(text));
            Check(pos >= 0, "Missing menu choice " + text);
            MenuKeys.Key = InputActionId.MoveDown;
            for (int i = 0; i < visitChoices.Count && visitIndex != pos; ++i) Check(TickHomecoming(), "Menu lost");
            MenuKeys.Key = InputActionId.Interact;
            Check(visitIndex == pos && TickHomecoming(), "Menu input");
            MenuKeys.Key = InputActionId.None;
        }

        // J07 chase plan: craft the mail before C1-04 drops one. Equip it after chapter close.
        void Prepare(string node, bool preBoss = false)
        {
            var s = game.Service;
            foreach (var op in operations.Where(o => o.StartsWith(node+":")))
            {
                if (preBoss != (op == "C1-03:craft:ashguard_mail")) continue;
                var parts = op.Split(':');
                string id = parts[2];
                if (parts[1] == "craft") Check(s.Craft(id, op).Ok, op);
                else if (parts[1] == "equip") Check(s.Equip(P.inventory.First(i => i.itemId == id).instanceId, s.Catalog.Item(id).slot).Ok, op);
                else if (parts[1] == "ascend") Check(s.Ascend(CombatBuildFactory.ActivePreset(P).Get("shoulder"), id, op).Ok, op);
                else
                {
                    var slot = Enum.Parse<InputActionId>(parts[1]);
                    Check(game.SetSkill(slot, P.skillLoadout.Resolve(slot, s.CreateBuild()), id), op);
                }
                ++crafts;
            }
        }

        int ContinueRoute()
        {
            string next = game.Objective;
            bool fight = next.Contains("出发");
            string node = next.Split(' ')[0];
            if (fight && !node.StartsWith("C1-")) Prepare(node);
            if (fight && node == "C1-04") Prepare("C1-03", true);
            if (next.Contains("选路")) next = node.Substring(0, 3) + "A ";
            SelectGate(next);
            if (!fight) return 0;
            if (node == "C1-01")
            {
                Check(game.Trail.Active && !game.InRoom, "Missing white stone approach");
                for (int i=0; i<900 && game.Trail.Near != TrailStop.Stone; ++i) Press(InputKey.None, 1);
                Check(game.Trail.Near == TrailStop.Stone, "Stone out of reach");
                Press();
            }
            var battle = game.Battle;
            Check(game.Running && battle?.EncounterId == node, "Expected room " + node);
            if (!node.StartsWith("C1-") && (node.EndsWith("-03") || node.EndsWith("-04")))
                Check(battle.EncounterBranch == node.Substring(0, 3) + "A", "Wrong fork");
            bool charged = false;
            int ticks = 0;
            for (; ticks < 21600 && game.Running; ++ticks)
            {
                if (node == "C1-04" && battle.Enemies.Any(e => e.Definition.kind == "boss" && e.Phase >= 2 && e.IsAttacking))
                    charged = true;
                Play(BattlePilot.Next(battle,ticks));
            }
            Check(node != "C1-04" || charged, "Missing phase two attack");
            Check(game.Cleared && !game.Pending && P.world.worldFlags.Contains("clear:"+node), "Did not clear " + node);
            Press();
            ++rooms;
            return ticks;
        }

        void RunRoute(string[] grants, int[] levels, int[] xp)
        {
            Check(P.level == 1 && !game.Ended && P.claimedRewards.Count == 0 && P.encounterCounter == 0 && !game.ReadSummit().Ready,
                "Not a new profile");
            Check(game.Service.SwitchPreset("build_a").Ok, "Chase preset");
            for (int i=0; i<grants.Length; ++i)
            {
                int ticks = ContinueRoute();
                Check(game.Walking && !game.Pending && P.claimedRewards.Count == i+1 &&
                    grants.Take(i+1).All(id => P.claimedRewards.Contains(id)) && P.level == levels[i] && P.encounterCounter == rooms,
                    "Incorrect settlement " + grants[i]);
                int actual = config.progression.Where(r => r.level < P.level).Sum(r => r.expToNext) + P.experience;
                Check(actual == xp[i], "Incorrect cumulative XP " + actual);
                Load();
                Console.WriteLine($"STEP {i+1:00} {grants[i]} level={P.level} xp={actual} rooms={rooms} combatTicks={ticks}");
                if (i == 8) { Prepare("C1-02"); Prepare("C1-03"); }
            }
            Check(P.level == 90 && rooms == 16 && !game.Ended && P.world.landmarkChoice == "unselected" &&
                Enumerable.Range(2,3).All(n => P.world.worldFlags.Contains("choice:C" + n + "-A")) && game.ReadSummit().Ready &&
                CampaignTables.Ledger.Where(r => r.Required == 1).Select(r => r.RewardId).OrderBy(x => x)
                    .SequenceEqual(P.claimedRewards.OrderBy(x => x)), "Endgame gate or ledger");
            Prepare("ENDGAME_TRIAL");
            Check(crafts == operations.Length, "Skipped build operations");
            Load();
        }

        void Start()
        {
            SelectGate(game.Ended ? "已通关 · 再战" : "终局试炼");
            Check(visitPage == VisitPage.Summit && visitPass.Ready && visitPass.Rows.Length == 4 && visitPass.Rows.All(r => r.done),
                "Summit not ready");
            SelectVisit(game.Ended ? "再战抹平者" : "挑战抹平者");
            Check(game.InTrial && game.Running && game.Trial.PresetId == "build_a" && game.Trial.Elapsed == 0, "Not a new trial");
        }

        void ClearTrial()
        {
            int seen = 0, ticks = 0;
            var pilot = new TrialInputs("chase");
            for (; ticks<21600 && game.Running; ++ticks)
            {
                seen |= 1 << game.Trial.Step;
                Play(pilot.Next(game.Trial));
            }
            Check(game.Cleared && seen == 63 && game.Trial.BossHp == 0 && !game.Pending, "Trial " + game.LastSignal);
            Console.WriteLine($"TRIAL rematch={game.Ended} ticks={ticks} phases=6 hp={game.Trial.BossHp}");
        }

        void ExitTail()
        {
            var book = ReadStory();
            Check(game.Walking && !game.Pending && game.Ended && visitPage == VisitPage.SouthGate &&
                storyIndex == book.Pages.Count - 1 && book.Pages[storyIndex].title == "尾声 · 留门" && game.Rumors.EndingTitle == "留门",
                "Missing closing page");
            SelectVisit("返回街上");
            Check(visitPage == VisitPage.Closed && game.Walking, "Return to town");
            Press(InputKey.None); // First normal world frame after the menu's input fence.
            Check(world.Near == "gate", "Gate still frozen after returning to street");
        }

        void Finish()
        {
            string before = Receipt, original = Snapshot, main = Bytes(path);
            Start();
            for (int i=0; i<25; ++i) Press(InputKey.None);
            Check(game.Running && game.Trial.Elapsed > 0, "No progress before withdrawal");
            game.Leave(); // Same service as the pause-confirmation action.
            world.Sync();
            Check(game.Walking && !game.Ended && before == Receipt, "Withdrawal paid out");
            Load();
            Start();
            ClearTrial();
            var request = game.Trial.PendingEndingId;
            Check(!game.Ended && request != null && Receipt == before, "Unconfirmed win was saved");
            using (Block())
            {
                Press();
                Check(game.Pending && game.EndingRetry && game.InTrial && !game.Ended && game.Trial.PendingEndingId == request &&
                    firstEnd == 0 && Receipt == before, "Locked win did not preserve receipt");
            }
            Press();
            ExitTail();
            var copy = P.Clone();
            Check(firstEnd == 1 && copy.world.worldFlags.Remove(TrialGate.CompletionFlag) && ProfileCodec.Encode(copy) == original &&
                main == Bytes(path+".bak") && !game.Trial.TryRecordEnding(request, out _), "Unexpected settlement delta");
            var done = Receipt;
            Load();
            Check(game.Ended && game.Objective.Contains("再战"), "Lost ending");
            SelectGate("已通关 · 再战");
            SelectVisit("重读尾页");
            ExitTail();
            Start();
            ClearTrial();
            Check(game.Trial.PendingEndingId == null && done == Receipt, "Rematch generated a receipt");
            using (Block()) Press();
            ExitTail();
            Load();
            Check(firstEnd == 1 && rematches == 1 && game.Ended && P.level == 90 && P.claimedRewards.Count == 36 &&
                P.encounterCounter == 16 && Receipt == done, "Repeated grant or save changed");
            Console.WriteLine($"COMPLETE fresh-to-reload seed={P.seed} standard/chase/AAA rooms={rooms} grants={P.claimedRewards.Count} " +
                $"operations={crafts} reloads={reloads} withdrawal=unpaid locked=retry first=ending-only tail=留门 rematch=unchanged");
        }

        public static void CheckJourney(string folder, string[] operations, string[] grants, int[] levels, int[] xp)
        {
            var scene = new M4Game { path = Path.Combine(folder,"save.json"), operations = operations,
                config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(Assets+"Data/Campaign.json"),
                    new JsonSerializerOptions { IncludeFields = true }) };
            if (Directory.EnumerateFileSystemEntries(folder).Any()) throw new Exception("Needs empty synthetic directory");
            scene.Load();
            scene.RunRoute(grants, levels, xp);
            scene.Finish();
        }
    }
}
