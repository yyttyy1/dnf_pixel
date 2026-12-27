using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.SummonTactics;

namespace DnfPixel.Combat
{
    // Only in this console assembly. Use the real damage, defense, ownership and room paths.
    public sealed partial class BattleSimulation
    {
        internal void HitOwner(string id, bool? front = null)
        {
            ReceiveEnemyHit(enemies[0], config.EnemyAttack(id), front);
            CheckRoom();
        }
        internal void RepeatCollider() => enemies = new[] { enemies[0], enemies[1], enemies[0] };
        internal void At(float x, float y) { X = x; Y = y; }
        internal void Fatal() { Hp = 1; HitOwner("gate_slam"); }
    }
}

static class Check
{
    const string Arc = OrderState.Arc, Wall = OrderState.Wall, Recall = "summoner_recall";
    static CombatConfig cfg;
    static int checks;
    static void Need(bool ok, string label)
    {
        if (!ok) throw new InvalidOperationException(label);
        checks++;
    }
    static void Deny(Action action)
    {
        try { action(); } catch (ArgumentException) { checks++; return; }
        throw new InvalidOperationException("invalid skill admitted");
    }
    static void Tick(BattleSimulation b, int count, CombatCommand command = default)
    { for (int i = 0; i < count; i++) b.Tick(command); }
    static void Cast(BattleSimulation b, string id) => b.Tick(new CombatCommand(equippedSkillId:id));
    static void Pets(BattleSimulation b) => b.Tick(new CombatCommand(chase:true, guard:true));
    static IEnumerable<CombatEvent> Drain(BattleSimulation b)
    { while (b.TryDrainEvent(out var ev)) yield return ev; }
    static readonly List<SummonEvent> receipts = new List<SummonEvent>();
    static readonly List<OrderEvent> trace = new List<OrderEvent>();
    static SummonGear ledger;
    static BattleSimulation Room(float mp = 300, float cd = 1, string[] slots = null, float attack = 1)
    {
        var build = new CombatBuild(new[] { "summoner_basic", Arc, Wall, Recall, "summoner_shelter" }) {
            maxMp=mp, cooldownScale=cd, attackScale=attack, chaseHitCooldownRefundMs=1200,
            perfectBlockBreakBonusPercent=100 };
        var battle = new BattleSimulation(cfg, false, build, slots ?? new[] { Arc, Wall, Recall });
        battle.StartRoom(1);
        battle.EnableSummoner(run => (ledger = new SummonGear(run, build)).Accept);
        receipts.Clear(); trace.Clear();
        battle.SummonSignal += receipts.Add;
        battle.OrderSignal += trace.Add;
        foreach (var e in battle.Enemies)
        {
            e.X = battle.X + 50; e.Y = battle.Y; e.Health = 1000;
            e.State = EnemyState.Recovering; e.StateDurationMs = 100000;
        }
        return battle;
    }

    static void Admission()
    {
        var projected = SummonGrowth.Project(cfg, "summoner");
        Need(SummonPact.ChoiceCount == 6 && SummonPact.ChoiceId(3) == "summoner_shelter", "old slots");
        foreach (var (id, index, level, cost, cd, power, pet) in new[] { (Arc,4,15,20,600,16,0), (Wall,5,30,24,960,18,2) })
        {
            Need(SummonPact.ChoiceSlot(id) == index && SummonGrowth.PlannedChoice(level) == id &&
                SummonPact.ChoicePower(index) == power && SummonPact.ChoicePet(index) == pet, "catalog");
            var skill = projected.skills.Single(s => s.id == id);
            Need(skill.kind == "command" && skill.mp == cost && skill.cooldown == cd / 120f &&
                skill.segments.Length == 0 && skill.overrideSlots.Length == 0, "command only");
            Need(projected.progression.Single(x => x.unlocks.Contains("skill." + id)).level == level, "unlock");
            Deny(() => new BattleSimulation(cfg, false, new CombatBuild(new[] { "summoner_basic" }), new[] { id }));
            Deny(() => Room(slots:new[] { id, id }));
            var b = Room();
            Cast(b, id);
            Need(b.GetSkillAvailability(id) == SkillAvailability.NeedsPartner && b.Mp == 300 && receipts.Count == 0, "no pet");
            var buy = new CombatCommand(chase:pet == 0, guard:pet == 2);
            b = Room(cost - 1 + (pet == 0 ? 32 : 22)); b.Tick(buy); Cast(b, id);
            Need(b.Mp == cost - 1 && b.GetSkillAvailability(id) == SkillAvailability.LowMp &&
                b.GetSkillCooldownMs(id) == 0 && receipts.Count == 1, "one short");
            b = Room(slots:new[] { Recall }); b.Tick(buy); Cast(b, id);
            Need(b.GetSkillAvailability(id) == SkillAvailability.NotEquipped && trace.Count == 0, "not equipped");
            b = Room(cd:.8f); b.Tick(buy);
            b.Tick(new CombatCommand(jump:true, equippedSkillId:id)); Tick(b, 80);
            Need(trace.Count == 0 && b.GetSkillCooldownMs(id) == 0, "no airborne cast");
            foreach (var e in b.Enemies) e.X = b.X + 201;
            Cast(b, id);
            float paid = b.Mp;
            int rest = (int)(cd * .8f);
            Need(b.Summon.ChoiceTimers[index] == rest, "scaled cooldown");
            Cast(b, id); Tick(b, rest - 3); Cast(b, id);
            Need(b.Mp == paid && b.Summon.ChoiceTimers[index] == 1 && ledger.PetAttackCount == 0 &&
                trace.Select(e => e.Phase).SequenceEqual(new[] { "cast", pet == 0 ? "out" : "step", "expire" }), "miss and cd-1");
            Cast(b, id);
            Need(b.Mp == paid - cost && b.Summon.ChoiceTimers[index] == rest, "cd exact");
        }
        Console.WriteLine("Admission: real command catalog, gates 15/30, unlearned, duplicate, empty pet, MP-1, unequipped, jump, miss, CD-1 and exact CD OK");
    }

    static void ArcHits()
    {
        var b = Room(52);
        b.RepeatCollider();
        b.Tick(new CombatCommand(chase:true));
        var left = b.Enemies[0]; var right = b.Enemies[1];
        left.X = b.X; right.X = b.X + 200;
        left.Y = b.Y - 32; right.Y = b.Y + 32;
        left.Health = 32; right.Health = 21;
        Cast(b, Arc);
        Need(b.Mp == 0 && b.Summon.Orders.ArcWindup == 18 && b.Summon.ChoiceTimers[4] == 600, "arc price");
        Tick(b, 16); Cast(b, Arc);
        Need(left.Health == 32 && b.Summon.Orders.ArcWindup == 1, "early edge not buffered");
        b.Tick(default);
        Need(left.Health == 16 && right.Health == 5 && b.Summon.Orders.ReturnTicks == 120, "out edge limits");
        Need(b.GetSkillAvailability(Arc) == SkillAvailability.Ready && b.GetSkillCooldownMs(Arc) > 0, "free return despite zero MP and CD");
        b.Tick(new CombatCommand(ward:true));
        Cast(b, Arc);
        var hits = receipts.Where(e => e.Kind == "summon.hit.ember").ToArray();
        Need(hits.Length == 2 && hits[0].Amount == 32 && hits[1].Amount == 21 && hits[0].Outcome == "out" &&
            hits[1].Outcome == "back" && hits.All(e => e.CommandSequence == 2 && e.PetInstanceId == 1), "one receipt per leg");
        Need(trace.Count == 5 && trace.Count(e => e.Killed) == 2 && trace.All(e => e.CommandSequence == 2) &&
            trace.Skip(1).Select(e => e.AttackSequence).SequenceEqual(new long[] {1,1,2,2}), "per-enemy identity");
        var events = Drain(b).ToArray();
        Need(events.Count(e => e.Type == CombatEventType.EnemyDied && e.SourceId == "player") == 2 &&
            events.Count(e => e.Type == CombatEventType.Hit && e.SourceId == "pet.ember.1") == 2 &&
            !events.Any(e => e.Type == CombatEventType.Interrupted), "owner deaths and pet hits");
        foreach (var e in receipts) ledger.Accept(e, true);
        Need(ledger.CommandCount == 3 && ledger.PetAttackCount == 2 && b.Mp == 0 && b.Summon.Active == 0, "duplicate replay");
        Console.WriteLine("Arc: MP 52 -> 20 -> 0; 18 ticks; duplicate collider, group receipts 32/21, two owner deaths, same command across ward OK");
    }

    static void Geometry()
    {
        foreach (int facing in new[] { -1, 1 })
        {
            var o = new OrderState();
            var legs = new List<OrderLeg>();
            o.Resolve += legs.Add;
            Need(!o.Start(Arc,1,0,100,500,facing,0,200) && !o.Start("other",1,4,100,500,facing,0,200), "invalid cast");
            Need(o.Start(Arc,1,4,100,500,facing,0,200) && !o.Start(Wall,1,7,100,500,facing,0,200), "sequence replay");
            for (int i=0; i<18; i++) o.Tick(4,0);
            float at = 100 + facing*100;
            Need(legs.Single().ToX == at && legs[0].Contains(at,532) && !legs[0].Contains(at+facing,500) &&
                !legs[0].Contains(100-facing,500) && !legs[0].Contains(100,467), "clip and depth");
            Need(o.Return(at,425) && !o.Return(at,425) && legs[1].Contains(at,400) && !legs[1].Contains(at,392) &&
                !legs[1].Contains(at+1,490), "vertical return");
            Need(o.Start(Wall,2,7,100,500,facing,0,200), "wall");
            for (int i=0; i<24; i++) o.Tick(0,7);
            float x = o.WallX, src = x + facing * 20;
            Need(!o.Block(x-facing*97,500,src,true) && !o.Block(x+facing,500,src,true) &&
                !o.Block(x,533,src,true) && !o.Block(x,467,src,true) && !o.Block(x,500,x,true) &&
                !o.Block(x,500,x-facing,true) && !o.Block(x,500,src,false), "wall rejects");
            Need(o.Block(x-facing*96,468,src,true) && !o.Block(x,500,src,true) && o.WallTicks == 0, "one block");
        }

        var b = Room(300,attack:1.5f); b.Tick(new CombatCommand(chase:true));
        b.Tick(new CombatCommand(chase:true));
        var e = b.Enemies[0]; var other = b.Enemies[1];
        e.X = b.X + 100; e.Y = b.Y + 70; e.Health = 100;
        other.X = b.X + 100; other.Y = b.Y - 33;
        e.CurrentAttack = cfg.EnemyAttack("thrower_stone"); e.State = EnemyState.Warning;
        Cast(b,Arc); int cd = b.Summon.FoxCooldown;
        Tick(b,18,new CombatCommand(depth:1));
        Need(e.Health == 100 && trace.Last().Amount == 0 && trace.Last().TargetId == null, "go miss");
        Tick(b,40,new CombatCommand(depth:1));
        b.Tick(new CombatCommand(horizontal:-1));
        float x0=b.X, y0=b.Y;
        Cast(b,Arc);
        Need(b.Facing == -1 && e.Health == 76 && trace.Last().ToX == x0 && trace.Last().ToY == y0 &&
            trace.Last().FromX == 480 && trace.Last().Facing == 1 && trace.Last().TargetId == e.InstanceId, "diagonal to current foot");
        Need(e.IsInterruptible && b.Summon.FoxCooldown == cd-60 && !Drain(b).Any(v => v.Type == CombatEventType.Interrupted), "no refund or interrupt");
        Console.WriteLine("Geometry: both facings, clipped endpoints, vertical/diagonal return to moved owner, 1.5x attack, no pursuit refund or interrupt OK");
    }

    static BattleSimulation Fortify(bool shelter = false)
    {
        var b = Room(slots:new[] { Wall,Arc,"summoner_shelter" });
        b.Tick(new CombatCommand(guard:true));
        if (shelter) Cast(b,"summoner_shelter");
        b.Enemies[0].X = b.X + 200;
        b.Enemies[1].X = b.X + 80; b.Enemies[1].Y = b.Y + 32;
        Cast(b,Wall);
        Need(b.Mp == (shelter ? 214 : 254) && b.Summon.ChoiceTimers[5] == 960, "wall cost");
        Tick(b,23);
        Need(b.Summon.Orders.WallWindup == 1 && b.Summon.Orders.WallTicks == 0 && b.Enemies[1].Health == 1000, "wall not early");
        b.Tick(default);
        Need(b.Summon.Orders.WallTicks == 144 && b.Enemies[1].Health == 982 && b.Enemies[0].Health == 1000 &&
            ledger.CommandCount == (shelter ? 3 : 2) && ledger.PetAttackCount == 1 && trace.Last().Phase == "step", "step strike");
        return b;
    }

    static void Defense()
    {
        foreach (var id in new[] { "thrower_stone", "mine_ore" })
        {
            var b = Fortify(true); float mp = b.Mp;
            b.Tick(new CombatCommand(ward:true)); b.HitOwner(id);
            Need(trace.Last().Phase == "block" && b.Summon.Orders.WallTicks == 0 && ledger.GuardCount == 0 &&
                !b.Summon.WardConsumed && b.Hp == 100 && b.Mp == mp && b.Summon.Shelter > 0 &&
                !Drain(b).Any(e => e.Type == CombatEventType.PerfectBlocked), "no precision or shelter trigger");
        }
        foreach (var id in new[] { "gate_slam", "mine_hammer", "court_script", "rift_reflux", "gate_charge", "thrower_stone" })
        {
            var b = Fortify(); b.HitOwner(id, id != "thrower_stone");
            Need(b.Hp < 100 && b.Summon.Orders.WallTicks == (b.Hp > 0 ? 144 : 0) &&
                trace.All(e => e.Phase != "block"), "excluded " + id);
        }
        var c = Fortify();
        Tick(c,143); c.At(c.Summon.Orders.WallX-96,c.Summon.Orders.WallY+32);
        c.HitOwner("thrower_stone"); c.HitOwner("thrower_stone");
        Need(c.Hp == 86 && trace.Count(e => e.Phase == "block") == 1 && ledger.GuardCount == 0, "wall one use final tick");
        c = Fortify(); Tick(c,144); c.HitOwner("thrower_stone");
        Need(c.Hp == 86 && trace.Last().Phase == "expire" && c.Summon.Orders.WallX == 0, "wall elapsed");
        Console.WriteLine("Wall: 24 + 144 ticks, 18 damage, front projectile once, depth and distance edge, high/charge/boss/rear pass, no precision or MP OK");
    }

    static void Lifecycle()
    {
        foreach (var reason in new[] { "hurt", "recall", "expiry", "replaced", "focus", "defeat", "retry", "leave", "room" })
        foreach (var age in new[] { 6, 30 })
        {
            var b = Room(); Pets(b); Cast(b,Arc); Cast(b,Wall); Tick(b,age);
            var s=b.Summon; float mp=b.Mp; float cd=b.GetSkillCooldownMs(Arc);
            switch (reason)
            {
                case "hurt": b.HitOwner("gate_slam"); break;
                case "recall": Cast(b,Recall); break;
                case "expiry": s.Remaining[0]=s.Remaining[2]=1; b.Tick(default); break;
                case "replaced": s.Instance[0]++; s.Instance[2]++; b.Tick(default); break;
                case "focus": b.SuspendSummons(); break;
                case "defeat": b.Fatal(); break;
                case "retry": b.RetryRoom(); break;
                case "leave": b.DismissSummons(); break;
                case "room": b.StartRoom(0); break;
            }
            Need(s.Orders.ArcWindup == 0 && s.Orders.ReturnTicks == 0 && s.Orders.ArcX == 0 &&
                trace.Count(e=>e.SkillId==Arc && e.Phase=="cancel")==1, "arc cleanup " + reason);
            if (reason != "hurt" && reason != "recall")
                Need(s.Orders.WallWindup == 0 && s.Orders.WallTicks == 0 && s.Orders.WallX == 0 &&
                    trace.Count(e=>e.SkillId==Wall && e.Phase=="cancel")==1, "wall cleanup " + reason);
            if (reason == "focus") Need(b.Mp==mp && b.GetSkillCooldownMs(Arc)==cd && b.Summon.RunId!=s.RunId, "focus spend");
            if (reason == "retry") Need(b.Mp==300 && b.GetSkillCooldownMs(Arc)==0 && b.Summon.RunId!=s.RunId, "retry fresh");
            Tick(b,40);
            Need(!trace.Any(e=>e.Phase=="back" || age == 6 && e.Phase=="out"), "ghost leg " + reason);
        }
        var room = Room(); Pets(room);
        room.Summon.Remaining[0]=120;
        long pet = room.Summon.Instance[0];
        Cast(room,Arc);
        room.Tick(new CombatCommand(chase:true,held:SummonHold.Fox));
        Tick(room,34,new CombatCommand(held:SummonHold.Fox));
        Need(room.Summon.Life(0)==84 && room.Summon.HoldTicks(SummonHold.Fox)==35, "renew-1");
        room.Tick(new CombatCommand(held:SummonHold.Fox));
        Need(room.Summon.Life(0)==SummonPact.Duration && room.Summon.Instance[0]==pet && receipts.Last().Outcome=="renew", "renew");
        Tick(room,100); Cast(room,Arc);
        Need(trace.Last().Phase=="back" && trace.Last().PetInstanceId==pet && trace.Last().CommandSequence==3 && room.Mp==194, "last return/renew");
        room = Room(); Pets(room); Cast(room,Arc); Tick(room,137); Cast(room,Arc);
        Need(trace.Last().Phase=="expire" && room.GetSkillAvailability(Arc)==SkillAvailability.Cooldown && room.Mp==226, "late edge");
        room = Room(); Pets(room); Tick(room,200);
        Need(!trace.Any() && room.Enemies.All(e=>e.Health==1000), "no passive damage");
        Console.WriteLine("Cleanup: 9 reasons x windup/live, 35/36 renewal, same pet, return at age 137 only, no autonomous damage OK");
    }

    static string Replay(bool reconnect, bool secondPress = true)
    {
        var b = Room();
        IOrderView view = b.Summon.Orders;
        int observed = 0;
        for (int n=1; n<=165; n++)
        {
            if (reconnect && n==40) b.ClearPendingInput();
            b.Tick(n switch {
                1 => new CombatCommand(chase:true,guard:true),
                2 => new CombatCommand(thirdSkillId:Arc,secondSkillId:Wall),
                6 => new CombatCommand(secondSkillId:Wall),
                65 when secondPress => new CombatCommand(thirdSkillId:Arc),
                > 20 and < 65 => new CombatCommand(depth:1),
                _ => default });
            if(n==34) b.Enemies[0].X=b.X+201;
            if(n==35) b.HitOwner("thrower_stone");
            if (reconnect)
            {
                // Read the public HUD surface repeatedly, including while the owner's edge is absent.
                for (int i=0; i<4; i++)
                    if (view.ReturnTicks > 0 && b.GetSkillAvailability(Arc) == SkillAvailability.Ready &&
                        b.GetSkillCooldownMs(Arc)>0 && view.ArcX==480 && view.ArcY==500) observed++;
            }
        }
        if (reconnect) Need(observed == (secondPress ? 45 : 120)*4, "read-only HUD window");
        Need(b.Mp == 202 && trace.Count(e => e.Phase == "cast") == 2 && trace.Count(e => e.Phase == "back") == (secondPress ? 1 : 0) &&
            trace.All(e => e.RunId == b.Summon.RunId) && ledger.PetAttackCount == 2, "replay no synthetic edge");
        if (!secondPress) Need(trace.Last().Phase == "expire" && trace.Last().Tick == 140, "reconnect cannot auto-recall");
        return string.Join("\n", trace.Select(e => FormattableString.Invariant(
            $"{e.Tick},{e.CommandSequence},{e.PetInstanceId},{e.AttackSequence},{e.SkillId},{e.Phase},{e.TargetId},{e.Amount},{e.Killed},{e.FromX},{e.FromY},{e.ToX},{e.ToY},{e.Facing}")));
    }

    static void Main()
    {
        cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"), new JsonSerializerOptions {IncludeFields=true});
        Admission(); ArcHits(); Geometry(); Defense(); Lifecycle();
        var host = Replay(false);
        Need(host == Replay(true), "host/replay drift");
        Need(Replay(false,false) == Replay(true,false), "unattended reconnect drift");
        File.WriteAllText("replay.csv", "tick,command,pet,attack,skill,phase,target,amount,killed,fromX,fromY,toX,toY,facing\n" + host + "\n");
        Console.WriteLine("Host/replay: 165 ticks x 4; same IDs after buffer clear and repeated read-only HUD queries; no second press expires at tick 140");
        Console.WriteLine("PASS " + checks);
    }
}
