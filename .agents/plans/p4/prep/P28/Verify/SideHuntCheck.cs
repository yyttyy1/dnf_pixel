using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SideHunts;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.SoloTrial;
using static DnfPixel.Adventure.CampaignTables;
using static DnfPixel.Input.InputActionId;

static class SideHuntCheck
{
    internal static readonly HashSet<InputKey> Held = new HashSet<InputKey>();
    internal static readonly HashSet<InputKey> Pressed = new HashSet<InputKey>();
    static readonly bool preview = File.Exists("preview");
    static readonly byte[] broken = Mask("broken"), repaired = Mask("repaired");
    static byte[] Mask(string id) => File.ReadAllBytes("Assets/Resources/TownV02/"+id+".bytes");
    static CombatConfig Config => HuntBattle.Fixture;
    static int checks;

    static void Need(bool ok, string where)
    {
        if (!ok) throw new InvalidOperationException(where);
        checks++;
    }

    static void Main()
    {
        if (File.Exists("keyboard"))
        {
            foreach (string job in new[] {"swordsman","summoner"}) Journey(job);
            Console.WriteLine($"PASS {checks} checks: original locations, input, retry, atomic cosmetics, reload.");
            return;
        }
        foreach (bool summoner in new[] {false, true})
        {
            var run = new HuntBattle(new Elite1(), summoner);
            for (int t = 1; t <= 2000 && run.State == HuntState.Fighting; ++t) run.Step(default);
            Need(run.State == HuntState.Lost && run.Frame.EnemyHp == 380, "manual only");
            Need(run.Retry() && run.Frame.Tick == 0 && run.Frame.Hp == run.Frame.MaxHp, "fresh retry");
            for (int t = 0; t < 120; ++t) run.Step(new CombatCommand(t < 60 ? 1 : 0, @break: t == 60));
            Need(run.Frame.EnemyHp < 380, "manual hit");
            Need(run.Retreat() && !run.Retry(), "withdraw");
        }
        Console.WriteLine("P28 manual control smoke passed.");
        CutTest();
    }

    static void CutTest()
    {
        string[] forms = {"swordsman_star_lift", "swordsman_far_arc"};
        foreach (var source in new[] {HuntHit.Break, HuntHit.Owl, HuntHit.Other, HuntHit.StarLift, HuntHit.FarArc})
        {
            bool form = source == HuntHit.StarLift || source == HuntHit.FarArc;
            if (form && !preview) continue;
            bool cuts = source == HuntHit.Break || source == HuntHit.Owl;
            var run = form ? new HuntBattle(new Elite3(), false, Config, new CombatBuild(forms), forms) :
                new HuntBattle(new Elite3(), source == HuntHit.Owl);
            string skill = form ? forms[source == HuntHit.StarLift ? 0 : 1] : null;
            var frame = run.Frame;
            bool hit = false, stagger = false;
            for (int t=1;t<=253;t++)
            {
                bool edge = t == 149;
                run.Step(new CombatCommand(t <= 50 ? 1 : 0, basicAttack:edge && !form && !cuts,
                    @break:edge && cuts, equippedSkillId:edge ? skill : null));
                if (frame.HitDamage <= 0) continue;
                Need(frame.HitSource == source, "wrong hit identity " + frame.HitSource);
                hit = true;
                stagger |= frame.Staggered;
                Need(frame.Interrupted == cuts, "wrong cut qualification " + source);
            }
            float expected = cuts ? 75 : form ? 64 - Config.Skill(skill).mp : 72;
            Need(hit && stagger == (cuts || source == HuntHit.StarLift), "interruption status " + source);
            Need((frame.Pose >= 40) == cuts && frame.Mp == expected, $"pool {source}: MP={frame.Mp} expected={expected}");
            Console.WriteLine($"{source} hit=true stagger={stagger} cut={cuts} MP={frame.Mp}");
        }
    }

    // Like J09's chapter fixtures, seed only main-line progress. Resolve the hidden events
    // through their actual handlers and never set the hunt or cosmetic flags directly.
    static Campaign Seed(string job, string file, bool firstOnly, string route)
    {
        var game = new Campaign(Config,file,job);
        Need(game.Service.TryCommitAtomic(p => {
            foreach (var row in Ledger.Where(r => r.Required == 1))
            {
                if (firstOnly && !row.RewardId.StartsWith("c1_")) break;
                p.claimedRewards.Add(row.RewardId);
                bool survey = route != "standard" && (row.Trigger == "clear:C1-02" || row.Trigger == "clear:C1-03");
                if (row.Trigger.StartsWith("clear:") && !survey) { p.world.worldFlags.Add(row.Trigger); p.encounterCounter++; }
                if (row.RewardId.Contains("_q03_") && !row.RewardId.StartsWith("c1"))
                    p.world.worldFlags.Add("choice:C" + row.RewardId[1] + "-A");
                game.Service.AddExperience(p,row.XP);
            }
            if (!firstOnly) p.world.worldFlags.Add(TrialGate.CompletionFlag);
            if (route != "standard") p.materials.Add(new MaterialStack { itemId = "bell_cord", quantity = 1 });
            return null;
        },out var reason), reason);
        if (route != "standard") Need(new WorldService(game.Service).Repair(route,"fixture-repair").Ok, "fixture repair");
        game = new Campaign(Config,file);
        Need(game.P.level == (firstOnly ? 10 : 50) && game.Rumors.Count == 0 &&
            game.P.claimedRewards.Count == (firstOnly ? 9 : 36), "main journey without optional encounters");
        Need(game.P.encounterCounter == (firstOnly ? 4 : route == "standard" ? 16 : 14), "actual cleared rooms");
        Need(game.OpenSite("cracked_wall") && game.HuntOffer == null && game.SiteCount == 2, "old rescue");
        game.PickSiteRow(1);
        Need(game.First.ChapterNode == "C1-04" && game.Hunt == null, "tower remains the first visit");
        var claims = new ChapterClaims(game.Service, Ledger.Where(r => r.RewardId.StartsWith("c1_")).ToArray(),
            Routes, Array.Empty<string>());
        var rescue = claims.OnCombat(route, "C1-04", new CombatEvent(CombatEventType.WallStunned,
            detail:"gate_wall_charge"), "fixture-rescue");
        Need(rescue.Ok, rescue.Message);
        game.Leave();
        Need(game.TownVisualState.ClueHidden && game.TownVisualState.AllLit && game.Rumors.Chapter(1).Done,
            "saved rescue + old clue removed");
        if (!firstOnly) for (int n=2;n<=4;n++)
        {
            var rumor = game.Rumors.Chapter(n);
            Need(rumor.Available && !rumor.Done && game.OpenSite(rumor.Site) && game.HuntOffer == null, "prior rumor " + n);
            game.PickSiteRow(1);
            Need(game.RumorPuzzle && game.HuntOffer == null, "normal puzzle " + n);
            game.PickSiteRow(n == 2 ? 2 : n == 3 ? 1 : 3);
            Need(!game.Pending && game.Rumors.Chapter(n).Done, "resolved " + n + " " + game.Message);
        }
        return new Campaign(Config,file);
    }

    static int Axis(float delta) => Math.Abs(delta) < 2 ? 0 : Math.Sign(delta);

    // Verification-only key sequences, based on the counterplays of P24..P27. The game
    // gets ordinary movement and attack edges. No position, cooldown or health mutation.
    static CombatCommand Input(HuntBattle hunt)
    {
        var f = hunt.Frame;
        int t = f.Tick + 1;
        switch (hunt.Elite.Chapter)
        {
            case 1:
                int beat = f.Tick % 408 + 1;
                return new CombatCommand(t >= 58 && t <= 99 ? 1 : 0,
                    beat >= 141 && beat <= 171 ? 1 : beat >= 201 && beat <= 231 ? -1 : 0,
                    beat == 236 || beat == 311);
            case 2:
                var cart = (Elite2)hunt.Elite;
                int dx = Axis(cart.ShieldX - 140 * f.Facing - f.X);
                if (cart.Phase == Elite2.Motion.Open)
                {
                    if (Math.Abs(f.EnemyY-f.Y) > 15) return new CombatCommand(depth:Axis(f.EnemyY-f.Y));
                    if (Math.Abs(f.EnemyX-f.X) > 92) return new CombatCommand(Axis(f.EnemyX-f.X));
                    if (cart.Age % 44 == 2) return new CombatCommand(f.Facing, basicAttack:true);
                    if (cart.Age == 66) return new CombatCommand(f.Facing, @break:true);
                    if (cart.Age == 104) return new CombatCommand(f.Facing, chase:true);
                    return default;
                }
                bool read = cart.Phase == Elite2.Motion.Raise || cart.Phase == Elite2.Motion.Read;
                return new CombatCommand(dx,Axis((read ? cart.ShieldY : 500)-f.Y));
            case 3:
                if (t <= 208) return new CombatCommand(t <= 50 ? 1 : 0, @break:t == (f.Summoner ? 208 : 167));
                bool evade = f.Marks.Any(m => m.Kind == "danger");
                int y = evade ? (f.Y < 558 ? 1 : 0) : f.Y > 501 ? -1 : 0;
                return new CombatCommand(f.X < 396 ? 1 : 0, y,
                    !evade && y == 0 && (t < 388 || (t-388) % 432 < 184) && (t-209)%45 == 0);
            default:
                int tick = f.Tick % 432 + 1;
                if (tick > 145 && tick <= 217) return new CombatCommand(Axis(f.Marks.Single(m => m.Kind == "safe").X-f.X));
                if (tick <= 217 || tick > 395) return default;
                if (Math.Abs(f.EnemyX-f.X) > 84 || hunt.Battle.Facing != Math.Sign(f.EnemyX-f.X))
                    return new CombatCommand(Math.Sign(f.EnemyX-f.X));
                return new CombatCommand(basicAttack:tick % (f.Summoner ? 42 : 68) == 0, @break:tick == 260 && f.Mp >= 32);
        }
    }

    static void Journey(string job)
    {
        bool firstOnly = !preview && job == "summoner";
        string route = firstOnly ? "standard" : File.Exists("quay") ? "clock" :
            preview && job == "summoner" ? "bridge" : "standard";
        string file = job + ".json";
        var game = Seed(job,file,firstOnly,route);
        Console.WriteLine($"{job} {route} Lv{game.P.level} main={(firstOnly ? 9 : 36)} clears={game.P.encounterCounter}");
        string baseline = ProfileCodec.Encode(game.P);
        var keys = new InputRouter(new InputSettingsStore(job + "-keys.json"));
        Need(keys.Assign(BasicAttack, InputKey.B).Changed, "rebind basic");
        var controls = new CampaignControls(game,keys);
        var world = controls.OpenWorld(broken,repaired);
        int signals = 0;
        game.Signal += _ => signals++;
        void Tap(InputActionId action)
        {
            var key = keys.Profile.GetKey(action);
            Held.Add(key); Pressed.Add(key);
        }
        void Frame(InputActionId edge = None, CombatCommand command = default)
        {
            Held.Clear(); Pressed.Clear();
            if (edge != None) Tap(edge);
            if (command.Horizontal != 0) Held.Add(keys.Profile.GetKey(command.Horizontal > 0 ? MoveRight : MoveLeft));
            if (command.Depth != 0) Held.Add(keys.Profile.GetKey(command.Depth > 0 ? MoveDown : MoveUp));
            if (command.BasicAttack) Tap(BasicAttack);
            if (command.Break) Tap(Break);
            if (command.Chase) Tap(Chase);
            world.Frame(CombatFrameClock.TickMs, false);
        }
        foreach (int n in Enumerable.Range(1,firstOnly ? 1 : 4))
        {
            var rumor = game.Rumors.Chapter(n);
            var site = TownWalkV02.Sites.Single(s => s.id == rumor.Site);
            var guide = new GuidePath();
            var nav = world.Nav;
            Need(game.TrackRumor(n) && game.TrackedSite == site.id && game.LandmarkVisible(site.id),"track " + n);
            foreach (bool open in new[] {true,false})
            {
                var walker = open != game.TownVisualState.BridgeOpen ? new TownWalkV02(broken,repaired) : nav;
                Need(guide.Find(open ? repaired : broken,walker.X,walker.Y,site.x,site.y),"guide " + n);
                foreach (int point in guide.Points.Skip(1))
                    if (!walker.Move(point % 1536 - walker.X,point / 1536 - walker.Y,open,false))
                        throw new Exception("blocked path " + n);
                Need(walker.Nearby(false) == site.id,"in range " + n);
            }
            double x = nav.X, y = nav.Y;
            void Back() => Need(game.Walking && world.Near == site.id && nav.X == x && nav.Y == y,
                "wrong return " + site.id + " at " + nav.X + "/" + nav.Y);
            void Enter()
            {
                Back();
                Frame(Interact);
                Need(game.SiteCount == 2 && game.HuntOffer?.Chapter == n && game.SiteIndex == 0, "optional menu " + n);
                Frame(MoveDown);
                Frame(Interact);
                Need(game.Hunt?.Elite.Chapter == n && game.Running && game.Battle == game.Hunt.Battle &&
                    game.Hunt.Frame.Summoner == (job == "summoner"), "admitted " + n);
            }
            void Win()
            {
                var h = game.Hunt;
                while (game.Running && h.Frame.Tick < 9000)
                {
                    int prev = h.Frame.Tick;
                    Frame(command:Input(h));
                    if (h.Frame.Tick != prev+1) throw new Exception("clock stalled");
                }
                Need(h.State == HuntState.Won && h.Frame.Hp > 0 && h.Frame.EnemyHp == 0,
                    $"win {job}/{n} {h.State} at {h.Frame.Tick}: HP {h.Frame.Hp} vs {h.Frame.EnemyHp}");
            }
            var before = File.ReadAllBytes(file);
            Frame(Interact); Frame(Interact); Back();
            Need(!game.HasSeal(n) && !game.InRoom, "skip");
            Enter(); Frame(Pause); Frame(BasicAttack);
            Need(controls.Paused && game.Hunt.Frame.Tick == 0, "paused input");
            game.Leave(); controls.SetPaused(false); world.Sync(); Back();
            Enter();
            for (int i=0; i<2500 && game.Running; i++) Frame();
            Need(game.Defeated && !game.Cleared && game.Hunt.Frame.EnemyHp == game.Hunt.Elite.MaxHp, "idle loss");
            Frame(Interact); Back();
            Enter();
            for (int i=0; i<2500 && game.Running; i++) Frame();
            Frame(Retry);
            Need(game.Running && game.Hunt.Frame.Tick == 0 && game.Hunt.Frame.Mp == 100 &&
                game.Hunt.Frame.Hp == 100 && game.Hunt.Frame.Marks.Count == 0 &&
                File.ReadAllBytes(file).SequenceEqual(before), "failure, retreat and clean retry");
            var profile = game.P;
            using (File.Open(file + ".writer",FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None))
            {
                Win();
                Frame(Interact);
                Need(game.HuntPending && game.Pending && game.P == profile && !game.HasSeal(n) &&
                    before.SequenceEqual(File.ReadAllBytes(file)), "locked seal " + n);
            }
            int ticks = game.Hunt.Frame.Tick;
            if (n == 1)
            {
                game.LeaveHunt(); world.Sync(); Back();
                Need(!game.Pending && game.P == profile && !game.HasSeal(n) &&
                    before.SequenceEqual(File.ReadAllBytes(file)), "discard locked receipt without payment");
                Enter(); Win();
            }
            else Frame(Interact);
            Need(game.Cleared && game.HasSeal(n) && !game.Pending, "settled " + game.Message);
            Frame(Interact); Back();
            var after = File.ReadAllBytes(file);
            Enter(); Win(); Frame(Interact); Back();
            Need(File.ReadAllBytes(file).SequenceEqual(after) && game.P.unlockedFeatures.Count(k=>k.StartsWith("cosmetic.side_hunt.")) == n,
                "repeat is read-only");
            Need(signals == 0, "campaign signal leak");
            Console.WriteLine($"{job} {site.id} won={ticks}t seals={n} idle+retry+leave+locked+repeat=PASS");
        }
        if (job == "swordsman")
        {
            // A hunt exit must not suppress the next ordinary room's return handler.
            var spawn = new TownWalkV02(broken,repaired);
            Need(world.Nav.X != spawn.X && game.EnterEcho(0), "echo available after hunts");
            world.Sync(); game.Leave(); world.Sync();
            Need(game.Walking && world.Nav.X == spawn.X && world.Nav.Y == spawn.Y,
                "ordinary exit after a hunt did not restore town spawn");
            Console.WriteLine("post-hunt town echo withdrawal = spawn");
        }
        var restored = new Campaign(Config,file);
        var clone = restored.P.Clone();
        int total = firstOnly ? 1 : 4;
        Need(clone.unlockedFeatures.RemoveAll(k => k.StartsWith("cosmetic.side_hunt.")) == total &&
            ProfileCodec.Encode(clone) == baseline && restored.Rumors.Count == total, "unrelated saved data changed");
        Need(restored.OpenSite("cracked_wall") && restored.HuntOffer is Elite1 && restored.HasSeal(1), "reload");
    }
}
