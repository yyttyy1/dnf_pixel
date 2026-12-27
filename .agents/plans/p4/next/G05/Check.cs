using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Nodes;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using static DnfPixel.Adventure.CampaignTables;

static class Check
{
    static int assertions;
    static CombatConfig config;
    static Campaign game;
    static GameProfile P => game.P;
    static EchoLedger E => P.echo;
    static string path;
    static string Key(int i) => EchoPattern.All[i].Item;
    static FileStream Lock() => new FileStream(path + ".writer", FileMode.OpenOrCreate, FileAccess.Write, FileShare.None);
    static void Must(bool pass, string test)
    {
        if (!pass) throw new Exception(test + " | " + game?.Message);
        assertions++;
    }
    static void Load() => game = new Campaign(config,path);
    static void Create(string name, bool direct, bool gear = true)
    {
        path = Path.GetFullPath(name + ".json");
        Load();
        Must(!game.CanEcho && !game.EnterEcho(0) && !game.PinEcho(Key(0)), "fresh account");
        Must(game.Service.TryCommitAtomic(p => {
            game.Service.AddExperience(p, 76433);
            foreach (var row in Ledger.Where(r => r.Required == 1))
            {
                p.claimedRewards.Add(row.RewardId);
                if (row.Kind == "encounter") p.world.worldFlags.Add(row.Trigger);
            }
            p.encounterCounter = 16;
            p.world.worldFlags.AddRange(new[] {"choice:C2-B", "choice:C3-A", "choice:C4-B"});
            if (gear)
            {
                var preset = CombatBuildFactory.ActivePreset(p);
                p.inventory.Add(new ItemInstance { instanceId = "gear_weapon", itemId = "gatebreaker_edge" });
                p.inventory.Add(new ItemInstance { instanceId = "gear_top", itemId = "ashguard_mail" });
                p.inventory.Add(new ItemInstance { instanceId = "gear_shoulder", itemId = "rail_shoulders", rank = 2 });
                foreach (var row in EchoPattern.All)
                {
                    var item = new ItemInstance { instanceId = "gear_" + row.Slot, itemId = row.Item };
                    p.inventory.Add(item);
                    preset.Set(row.Slot,item.instanceId);
                }
            }
            // Search real deterministic seeds, never change the game's drop probability.
            p.weaponForge.salt = 0;
            for (p.seed = 100; ; ++p.seed)
            {
                bool Early(int n) => DeterministicRng.Chance(EchoReceipt.SeedFor(p,n),.10f);
                if (direct ? !Early(1) && Early(2) : !Enumerable.Range(1,14).Any(Early)) break;
            }
            return null;
        }, out string error),error);
        Load();
        Must(game.CanEcho, "gate");
        bool shown = false;
        game.ShowEchoBoard = () => shown = true;
        Must(game.OpenSite("gate"),"route board");
        int index = game.Options.FindIndex(row => row.name.StartsWith("回响追件"));
        game.PickSiteRow(index);
        Must(shown && game.Walking,"route to board");
        Must(game.Trial.Enter((ulong)P.seed),"trial with empty ledger");
        game.Leave();
        Must(game.CanEcho && E.Wins == 0,"trial exit");
        Console.WriteLine($"PASS {name} seed={P.seed} / gate / trial without patterns");
    }

    static CombatCommand Input(BattleSimulation b)
    {
        var e = b.Enemies.FirstOrDefault(x => x.IsAlive && x.Definition.kind == "boss");
        if (e == null) return default;
        float x = e.X - b.X, y = e.Y - b.Y;
        bool range = Math.Abs(x) < 83 && Math.Abs(y) < 22;
        int dx = Math.Abs(x) > 53 || Math.Sign(x) != b.Facing ? Math.Sign(x) : 0;
        int dy = Math.Abs(y) > 7 ? Math.Sign(y) : 0;
        bool smash = b.BreakCooldownMs <= 0 && e.IsInterruptible && range;
        bool guard = e.IsWarning && !e.IsInterruptible && e.WarningProgress > .86f && b.GuardCooldownMs <= 0;
        return new CombatCommand(dx,dy,range && !smash && !guard,b.CanChase && !smash,smash,guard);
    }

    static CombatCommand Counter(BattleSimulation b)
    {
        static int To(float a,float z, int near=2) => Math.Abs(a-z) <= near ? 0 : Math.Sign(z-a);
        var e = b.Enemies.First(x => x.Definition.kind == "boss");
        if (e.Phase < 2 || !e.IsAlive || game.Echo.Counter) return Input(b);
        switch (b.EncounterId)
        {
            case "C1-04":
                if (b.BellStep == GateBellStep.Locked) return new CombatCommand(depth:e.Y>503 ? -1 : 1);
                return new CombatCommand(depth:b.BellStep == GateBellStep.Lure ? To(b.Y,b.BellY) : 0);
            case "C2-04":
                return new CombatCommand(jump:b.MineVenting && e.IsWarning && e.StateDurationMs-e.StateMs < 225);
            case "C3-04":
                if (b.RiftStamp && b.RiftSealed) return new CombatCommand(b.RiftAimX>600 ? -1 : 1);
                if (e.CurrentAttack?.id=="rift_flash" && e.IsWarning) return new CombatCommand(depth:e.TargetY>503 ? -1 : 1);
                return new CombatCommand(To(b.X,e.X,45),To(b.Y,e.Y,6));
            default:
                if (!b.CourtEchoPending) return default;
                if (b.CourtWall != null && !b.CourtWall.Active) return new CombatCommand(depth:To(b.Y,b.CourtWall.GapTop + 28));
                return new CombatCommand(To(b.X,b.CourtDialX),To(b.Y,b.CourtDialY));
        }
    }

    static void Fight(int i, bool counter = false)
    {
        Must(game.EnterEcho(i) && game.Running && !game.Cleared, "enter " + i);
        var b = game.Battle;
        Must(!game.PinEcho(Key(6)) && !game.Service.SwitchPreset("build_b").Ok && !game.EnterEcho(i), "lock during fight");
        bool second = false;
        for (int t = 0; t < 30000 && game.Running; ++t)
        {
            game.Tick(counter ? Counter(b) : Input(b));
            second |= b.Enemies.Any(e => e.Phase == 2);
        }
        Console.WriteLine($"{b.EncounterId}/{b.EncounterBranch} {b.Phase}  phase2={second}  counter={game.Echo.Counter}  hp={b.Hp:0}  seconds={b.ElapsedMs/1000:0.0}  boss={b.Enemies[0].Health:0}  pieces={E.Pieces}  wins={E.Wins}");
        Must((game.Cleared || game.Pending) && second, "simulated victory " + i);
        if (counter) Must(game.Echo.Counter && E.Counters.Contains(b.EncounterId),"missing counter " + i);
    }

    static string OtherProgress()
    {
        var json = JsonNode.Parse(ProfileCodec.Encode(P)).AsObject();
        json.Remove("echo");
        return json.ToJsonString();
    }

    static void TestZero()
    {
        Create("zero", false);
        string original = OtherProgress();
        Must(!game.PinEcho("worn_sword") && !game.BuyEcho(Key(0)) && !game.EnterEcho(4),"invalid requests");
        Must(game.EnterEcho(0),"withdraw");
        game.Leave();
        Must(game.Walking && E.Wins == 0 && E.Pieces == 0, "withdraw unpaid");
        Must(game.EnterEcho(0),"defeat");
        for (int i=0; i<50000 && game.Running; ++i) game.Tick(default);
        Must(game.Defeated && !game.Pending && E.Wins == 0 && !game.Cleared, "defeat unpaid");
        game.Retry();
        Must(game.Running && !game.Echo.Counter && game.Battle.Hp == game.Battle.MaxHp, "retry clean");
        game.Leave();

        EchoReceipt first = null;
        for (int n = 1; n <= 14; ++n)
        {
            int slot = (n - 1) / 2;
            string id = Key(slot);
            if (E.Target != id) Must(game.PinEcho(id), "pin");
            if (n == 2)
            {
                Must(game.PinEcho(Key(6)),"switch target");
                Load();
                Must(E.Target == Key(6) && E.Pieces == 1 && E.Wins == 1,"target + balance after reload");
            }
            if (n == 2)
            {
                foreach (string slotName in new[] { "weapon", "top", "shoulder" })
                    Must(game.Service.Equip("gear_"+slotName,slotName).Ok, "full gear");
                original = OtherProgress();
            }
            Fight((n-1) % 4, n <= 4);
            first ??= game.Echo.Victory;
            Must(E.Wins == n && E.Pieces == (n % 2 == 1 ? 1 : 2) && E.Found.Count == 0 && E.Count == slot, "no auto exchange");
            Must(!game.Service.TryCommitAtomic(p => p.echo.Grant(n), out _),"duplicate payout");
            if (n % 2 == 0) Must(game.Message.Contains("可兑换"),"pity notice");
            game.Confirm();
            Must(game.Walking && !game.Pending, "return after win");
            if (n % 2 == 0)
            {
                if (n == 2) using (Lock()) Must(!game.BuyEcho(id) && E.Pieces == 2 && !E.Owned(id),"blocked exchange");
                Must(game.BuyEcho(id) && !game.BuyEcho(id) && E.Pieces == 0 && E.Owned(id),"manual exchange once");
                if (n == 2) Must(E.Target == Key(6),"unrelated purchase preserves pin");
            }
            Load();
            Must(E.Count == n/2 && E.Remaining == 14 - n && OtherProgress() == original, "exact balance and isolated chapter state");
        }
        Must(E.Full && E.Bought.Count == 7 && E.Target == "" && E.Rewarded == 14 && E.Counters.Count == 4, "seven in fourteen and four counters");
        Fight(1);
        game.Confirm();
        Must(E.Pieces == 0 && E.Wins == 15 && E.Rewarded == 14 && OtherProgress() == original,"no income after collection");
        Must(!game.Service.TryCommitAtomic(p => p.echo.Record(first), out _),"old win replay");
        Console.WriteLine("PASS 14 real victories, zero direct, 7 manual exchanges; no auto-spend, no chapter mutation; failure, retry, leave, full stop");
    }

    static void TestFaces()
    {
        bool Flip(int i, bool reverse=true) => game.TurnEcho(P.activePresetId,Key(i),reverse);
        Must(game.Service.Unequip("weapon").Ok,"test clean base");
        var basis = game.Service.CreateBuild();
        for (int i=0; i<7; ++i)
        {
            Must(Flip(i) && !Flip(i),"use pattern");
            Load();
            var b = game.Service.CreateBuild();
            Must(b.maxHp == basis.maxHp && b.maxMp == basis.maxMp && b.attackScale == basis.attackScale &&
                b.damageReductionPercent == basis.damageReductionPercent, "retain base stats");
            float refund = i == 0 ? 400 : i == 2 ? 0 : i == 4 ? 600 : 200;
            Must(b.chaseHitCooldownRefundMs == refund && b.damageTakenPercent == (i < 2 ? 5 : 0),"chase and price " + i);
            Must(b.basicHitMpBonus == (i == 1 ? 4 : i == 3 ? 0 : i == 5 ? 3 : 2) &&
                b.basicHitHighHpBonus == (i == 3 ? 6 : i == 5 ? 0 : 2),"MP replacement " + i);
            Must(b.perfectBlockBreakBonusPercent == (i == 2 ? 25 : i == 6 ? 0 : 10) &&
                Math.Abs(b.cooldownScale - (i == 4 ? 1f : i == 6 ? .92f : .95f)) < .0001f,"cooldown and guard " + i);
            Must(Flip(i,false) && E.Used("build_a") == 0,"undo");
        }
        Must(Flip(0) && Flip(1) && !Flip(2) && game.Service.CreateBuild().damageTakenPercent == 10,"two faces max");
        Must(game.Service.SwitchPreset("build_b").Ok && !Flip(0) && E.Used("build_b") == 0,"unworn rejected");
        Must(game.Service.Equip("gear_bottom", "bottom").Ok && game.Service.CreateBuild().damageTakenPercent == 0,"shared original");
        Must(game.Service.SwitchPreset("build_a").Ok && game.Service.CreateBuild().damageTakenPercent == 10,"restore preset");
        Must(game.Trial.Enter((ulong)P.seed) && game.Trial.Build.damageTakenPercent == 10,"trial retains price");
        game.Leave();
        var invalid = P.Clone();
        invalid.echo.Faces["build_a"].Add(Key(2));
        Must(Reject(invalid),"third face rejected");
        invalid = P.Clone(); invalid.echo.Found.Add(Key(1)); Must(Reject(invalid),"duplicate design rejected");
        invalid = P.Clone(); invalid.echo.Bought[0] = "worn_sword"; Must(Reject(invalid),"unknown design rejected");
        invalid = P.Clone(); invalid.echo.Rewarded = 13; Must(Reject(invalid),"negative balance rejected");
        var legacy = JsonNode.Parse(ProfileCodec.Encode(P)).AsObject();
        legacy.Remove("echo"); legacy.Remove("refining");
        var old = ProfileCodec.Decode(legacy.ToJsonString(), 4);
        Must(old.echo.Wins == 0 && old.echo.Count == 0 && old.presets.Count == 3,"v4 opens empty");
        Console.WriteLine("PASS 7 face deltas / price / free restore / preset isolation / trial projection / v4 migration / invalid save rejection");
    }

    static bool Reject(GameProfile p)
    {
        try { ProfileCodec.Encode(p); return false; }
        catch (ArgumentException) { return true; }
    }

    static void TestEarly()
    {
        Create("early", true, false);
        Fight(1);
        game.Confirm();
        Must(E.Target == "" && E.Pieces == 1 && game.PinEcho(Key(1)), "unpinned piece");
        using (Lock())
        {
            Fight(2);
            Must(game.Pending && !game.Cleared && E.Pieces == 1 && E.Wins == 1 && game.Echo.Victory.Direct,"blocked win");
            game.Confirm(); game.Leave();
            Must(game.Pending && E.Pieces == 1 && game.InRoom, "blocked retry");
        }
        var receipt = game.Echo.Victory;
        game.Confirm();
        Must(game.Cleared && E.Target == "" && E.Pieces == 2 && E.Found.SequenceEqual(new[] { Key(1) }),"early + pity stack");
        var settled = ProfileCodec.Encode(P);
        // The backup is the actual persisted first leg. Restore it only in a separate synthetic file.
        var backup = path + ".bak";
        path = Path.GetFullPath("interrupted.json");
        File.Copy(backup,path);
        Load();
        Must(game.Pending && !game.InRoom && E.Pending.Seed == receipt.Seed && E.Pending.Target == receipt.Target &&
            E.Pending.Number == 2 && !game.PinEcho(Key(2)),"persisted intent and reload");
        using (Lock()) { game.Confirm(); Must(game.Pending && E.Pieces == 1,"blocked payout"); }
        game.Confirm();
        Must(!game.Pending && game.CanEcho && ProfileCodec.Encode(P) == settled,"restart reproduces exact grant");
        Must(!game.TurnEcho(P.activePresetId,Key(1),true) && game.BuyEcho(Key(2)) && E.Count == 2 && E.Pieces == 0,"missing original and extra exchange");
        for (int i=0; i<11; i++) { Fight(1); game.Confirm(); }
        foreach (var row in EchoPattern.All.Where(x => !E.Owned(x.Item))) Must(game.BuyEcho(row.Item), "banked exchange");
        Must(E.Full && E.Pieces == 1 && E.Found.Count == 1 && E.Rewarded == 13, "full with spare");
        Fight(1);
        game.Confirm();
        Load();
        Must(E.Full && E.Pieces == 1 && E.Wins == 14 && E.Rewarded == 13, "spare survives full and reload");
        string weapon = P.inventory.Single().instanceId;
        for (int i=0; i<130; ++i) Must(game.Service.Equip(weapon,"weapon","swap_"+i).Ok,"roll history");
        Load();
        Must(P.processedRequestIds.Count == 128 && !P.processedRequestIds.Contains("swap_0"), "history eviction");
        Must(!game.Service.TryCommitAtomic(p => p.echo.Record(receipt),out _) && !game.BuyEcho(Key(2)) &&
            E.Pieces == 1 && E.Count == 7 && E.Wins == 14, "stale receipt");
        Console.WriteLine("PASS early direct retains 2 pieces / two write-lock stages / identical recovery / no unowned activation");
        Console.WriteLine("PASS one souvenir survives another win and reload / stale receipt after 130 requests rejected");
    }

    static void Main()
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"), new JsonSerializerOptions { IncludeFields = true });
        TestZero();
        TestFaces();
        TestEarly();
        Console.WriteLine($"PASS {assertions} assertions");
    }
}
