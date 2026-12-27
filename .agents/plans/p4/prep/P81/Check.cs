using System;
using System.Linq;
using System.Text;
using System.Threading;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SummonTactics;
using M4.SoloTrial;
using static DnfPixel.Expedition.QuayCommand;

sealed partial class Controls
{
    const string Mage = "summoner", Sword = "swordsman", Arc = OrderState.Arc, Wall = OrderState.Wall;
    static readonly ProgressionCatalog Shared = new ProgressionCatalog(Config);
    static readonly string[] MageSet = { Wall, "summoner_recall", Arc };
    static readonly string[] SwordSet = { SwordForms.Arc, "swordsman_parry", SwordForms.Lift };
    static string[] Set(string job) => job == Mage ? MageSet : SwordSet;

    static void Legacy(GameProfile p)
    {
        p.unlockedSkills.RemoveAll(id => id == Arc || id == Wall || SwordForms.Includes(id));
        Check(p.skillLoadout.Snapshot(new CombatBuild(p.unlockedSkills.ToArray())).All(x => x != null), "old slots");
    }

    static void Equip(GameProfile p, string[] row)
    {
        var build = new CombatBuild(p.unlockedSkills.ToArray());
        p.skillLoadout = SkillLoadout.Empty;
        for (int i = 0; i < 3; i++)
        {
            if (row[i] == null) continue;
            string why = p.skillLoadout.Change(Campaign.Slots[i], null, row[i], build, out var next);
            Check(why == null, why);
            p.skillLoadout = next;
        }
    }

    static RaidBuildSeat Enter(string job, string[] row)
    {
        var p = RaidProfiles.Create(Shared, job, "A");
        Equip(p, row);
        using var gate = new RaidBuildLock(Shared, ExpeditionForms.Version, "one");
        Check(gate.TryEnterWire(0, "alpha", ExpeditionForms.Version, RaidBuildLock.Pack(p), out var entry, out string why), why);
        return entry;
    }

    static void Layouts()
    {
        foreach (var job in new[] { Sword, Mage })
        {
            var p = RaidProfiles.Create(Shared, job, "A");
            var ids = p.unlockedSkills.Where(SkillLoadout.IsChoice).Append(null).ToArray();
            int count = 0;
            foreach (var f in ids) foreach (var g in ids) foreach (var h in ids)
            {
                if (f != null && (f == g || f == h) || g != null && g == h) continue;
                var row = new[] { f, g, h };
                Equip(p, row);
                using var gate = new RaidBuildLock(Shared, ExpeditionForms.Version, "one");
                Check(gate.TryEnterWire(0, "alpha", ExpeditionForms.Version, RaidBuildLock.Pack(p), out var entry, out var why), why);
                var leaked = entry.Skills;
                leaked[0] = "invalid";
                Check(entry.Skills.SequenceEqual(row), "locked clone");
                var playable = ExpeditionForms.Playable(job, entry.Skills);
                var fighter = new RaidFighter(Config, CampaignTables.Rules[0], job, entry.Build, row, 0);
                var member = fighter.Read(0,0,false);
                Check(ExpeditionOrders.Matches(member,0,row), "snapshot mapping");
                for (int mask = 0; mask < 8; mask++)
                {
                    var cmd = ExpeditionIntent.Decode(mask << 21, playable).Combat;
                    int accepted = 0;
                    for (int i = 0; i < 3; i++)
                    {
                        bool enabled = row[i] != null && (job == Mage || SwordForms.Includes(row[i]));
                        string expected = enabled && (mask & (1 << i)) != 0 ? row[i] : null;
                        Check((i == 0 ? cmd.EquippedSkillId : i == 1 ? cmd.SecondSkillId : cmd.ThirdSkillId) == expected,
                            "empty/disabled/shifted slot");
                        if (expected != null) accepted |= 1 << (21+i);
                    }
                    Check(ExpeditionIntent.Encode(new RaidPress(cmd), playable) == accepted, "round trip");
                }
                ++count;
            }
            Check(count == 229, "layout count");
            Console.WriteLine($"PASS {job}: {count} locked layouts x 8 tap combinations");
        }
    }

    static void Reject()
    {
        var p = RaidProfiles.Create(Shared, Mage, "A");
        Equip(p,MageSet);
        using var gate = new RaidBuildLock(Shared, ExpeditionForms.Version, "one");
        void Deny(string kind, string match)
        {
            Check(!gate.TryEnter(0,"alpha", ExpeditionForms.Version,p,out _,out var why) &&
                why.Contains(match), kind + ": " + why);
            Console.WriteLine("PASS denied " + kind + ": " + why);
        }
        p.level = 49; Deny("underlevel", "50"); p.level = 50;
        p.unlockedSkills.Remove(Arc); Deny("unlearned", "未学"); p.unlockedSkills.Add(Arc);
        p.unlockedSkills.Add(SwordForms.Lift); Deny("wrong class", "职业"); p.unlockedSkills.Remove(SwordForms.Lift);
        Check(p.skillLoadout.Change(Campaign.Slots[1], MageSet[1], Arc, new CombatBuild(p.unlockedSkills.ToArray()),
            out _).Contains("其他槽位"), "duplicate");
        byte[] data = Convert.FromBase64String(RaidBuildLock.Pack(p));
        byte[] Field(string text)
        {
            using var buffer = new System.IO.MemoryStream();
            using var writer = new System.IO.BinaryWriter(buffer,Encoding.UTF8,true);
            writer.Write(text);
            return buffer.ToArray();
        }
        string field = p.skillLoadout.EncodeField();
        byte[] old = Field(field);
        int first = data.AsSpan().IndexOf(old);
        Check(first > 0, "binding field");
        data = data.Take(first).Concat(Field(field.Replace(Wall,Arc))).Concat(data.Skip(first+old.Length)).ToArray();
        Check(!gate.TryEnterWire(0,"alpha",ExpeditionForms.Version,Convert.ToBase64String(data),out _,out var reason) &&
            reason.Contains("重复"), "duplicate wire: "+reason);
        Console.WriteLine("PASS denied duplicate: "+reason);
        Check(gate.TryEnter(0,"alpha",ExpeditionForms.Version,p,out var entry,out _) && gate.Seal(1), "seal");
        Equip(p,new[] { Arc, Wall, null }); Deny("changed slots", "锁定");
        Check(!gate.TryResume(1,"alpha","one",entry.Fingerprint,out _) && !gate.TryResume(0,"beta","one",entry.Fingerprint,out _)
            && !gate.TryResume(0,"alpha","two",entry.Fingerprint,out _) && !gate.TryResume(0,"alpha","one","other",out _)
            && gate.TryResume(0,"alpha","one",entry.Fingerprint,out var restored) && restored.Skills.SequenceEqual(MageSet), "resume");
    }

    static void Commands()
    {
        for (int choice = 0; choice < 6; ++choice)
        for (int slot = 0; slot < 3; ++slot)
        {
            string id = SummonPact.ChoiceId(choice);
            var slots = new string[3];
            slots[slot] = id;
            var frozen = Enter(Mage, slots);
            var f = new RaidFighter(Config, CampaignTables.Rules[0], Mage, frozen.Build, frozen.Skills, 0);
            int pet = SummonPact.ChoicePet(choice);
            f.Tick(new CombatCommand(chase:pet<=0,@break:pet==1,guard:pet==2),Mechanic.Beat,600,500,false,true,false,200);
            float mp = f.Caster.Mp;
            var press = ExpeditionIntent.Decode(1 << (21+slot), ExpeditionForms.Playable(Mage,frozen.Skills));
            f.Tick(press.Combat,Mechanic.Core,600,500,true,true,false,200);
            var snapshot = f.Read(0,0,false).Orders;
            Check(snapshot.Cooldowns.Count(cd => cd > 0) == 1 && snapshot.Cooldowns[slot] > 0 &&
                f.Caster.Mp == mp - SummonPact.ChoiceCost(choice), "paid slot "+slot+" "+id);
        }
        Console.WriteLine("PASS all six summoner commands in each slot: 18 authoritative casts");
        var entry = Enter(Mage, MageSet);
        var actor = new RaidFighter(Config, CampaignTables.Rules[0], Mage, entry.Build, entry.Skills, 1);
        var c = actor.Caster;
        var state = c.Summon;
        ExpeditionOrders View() => actor.Read(0,0,false).Orders;
        void Do(CombatCommand command = default, Mechanic phase = Mechanic.Core, bool open = true)
            => actor.Tick(command, phase, 600, 500, open, true, true, 200);
        var arc = new CombatCommand(thirdSkillId:Arc);
        var wall = new CombatCommand(equippedSkillId:Wall);
        Do(arc); Do(wall);
        Check(c.Mp == 100 && View().Hint(2,actor.Read(0,0,false)) == "需火狐" && View().Cooldowns.All(x => x == 0), "no pet");
        Do(new CombatCommand(chase:true,guard:true));
        Check(c.Mp == 46 && state.Active == 2, "fox+stone");
        Do(arc, Mechanic.Beat); Do(wall, Mechanic.Fold); Do(arc, Mechanic.Drain); Do(wall, open:false);
        Do(new CombatCommand(equippedSkillId:Arc)); Do(new CombatCommand(thirdSkillId:Wall));
        Check(c.Mp == 46 && View().Cooldowns.All(x => x == 0), "closed or shifted request");
        Do(arc);
        var paid = View();
        Check(c.Mp == 26 && paid.Arc.Windup == 18 && paid.Arc.Remaining == 0, "paid arc");
        Do(arc); Do(wall);
        Check(c.Mp == 2 && View().Wall.Windup == 24, "paid wall");
        for (int i=0; i<16; ++i) Do();
        var outward = View();
        Check(actor.Damage == 16 && outward.Out.Command == paid.Arc.Command && outward.Out.Strike == 1 &&
            outward.Out.Pet == paid.Arc.Pet && outward.Arc.Remaining == 120 && actor.HitAction != CombatAction.Break, "out hit");
        Do(arc);
        var back = View();
        Check(actor.Damage == 16 && c.Mp == 2 && back.Back.Command == outward.Out.Command && back.Back.Strike == 2 &&
            back.Back.Pet == outward.Out.Pet && back.Arc == null && back.Cooldowns[2] == paid.Cooldowns[2]-19, "return");
        Do(arc);
        Check(c.Mp == 2 && actor.Damage == 0 && View().Back.Tick == back.Back.Tick, "double return");
        for (int i=0; i<6; ++i) Do();
        var step = View();
        Check(actor.Damage == 18 && step.Wall.Remaining == 144 && step.Step.Strike == 1 &&
            step.Step.Command == step.Wall.Command && step.Step.Pet == step.Wall.Pet && step.Step.Pet != back.Back.Pet, "step hit");
        Check(!actor.Pulse(600,500) && c.Hp < 100 && View().Wall != null, "boss pulse ignores wall");
        for (int i=0; i<144; ++i) Do();
        Check(View().Wall == null && View().Cooldowns[0] > 0, "wall expires");
        var solo = new RaidFighter(Config, CampaignTables.Rules[0], Mage, entry.Build, entry.Skills);
        solo.Tick(new CombatCommand(chase:true,thirdSkillId:Arc),Mechanic.Core,600,500,true,true,false,200);
        Check(solo.Caster.Mp == 68 && solo.Read(0,0,false).Orders == null, "solo stays disabled");
        Console.WriteLine("PASS closed & shifted slots, no pet, 18/120 and 24/144 ticks, 16+16+18 damage, pulse, solo isolation");
    }

    void FailAndRestart()
    {
        OpenRoom();
        var keys = new[] { InputKey.A };
        Tick(keys, keys);
        Wait(() => Frame.Seats.All(s => s.FoxLife > 0), "both foxes");
        Drive(true);
        var before = Frame;
        string run = H.Link.RunId;
        var tap = new[] { InputKey.U };
        Tick(tap,tap);
        Wait(() => G.View.Battle.Seats.All(s => s.Orders.Arc?.Remaining > 0), "simultaneous arc");
        var pair = G.View.Battle.Seats;
        Check(pair[0].Orders.Pact != pair[1].Orders.Pact && pair[0].Orders.Arc.Pet == pair[1].Orders.Arc.Pet, "pet id scoped to seat");
        for (int i=0;i<2;++i)
            Check(pair[i].Orders.Owner == i && pair[i].Orders.Out.Command == pair[i].Orders.Arc.Command &&
                pair[i].Orders.Out.Pet == pair[i].Orders.Arc.Pet && pair[i].Mp == before.Seats[i].Mp - 20, "paired attribution");
        for (int t=0;t<1500 && H.Authority.Frame.State == TrialState.Fighting;++t) Tick();
        Wait(() => G.View.Quay.Phase == QuayPhase.Results, "defeat");
        Check(profile.All(p => p.ActiveAdventures == 0), "unlocked after failure");
        Both(Retry);
        Check(H.Link.RunId != run && H.Authority.Starts == 2 && profile.All(p => p.ActiveAdventures == 1), "new run");
        for (int i=0;i<2;++i)
        {
            var member = G.View.Battle.Seats[i];
            Check(member.Orders.Pact != pair[i].Orders.Pact && member.Orders.Owner == i && member.Orders.Slots.SequenceEqual(MageSet) &&
                member.Orders.Arc == null && member.Orders.Out.Command == 0 && member.CoreDamage == 0 && member.Mp == 100 &&
                member.Orders.Cooldowns.All(t => t == 0), "retry state");
        }
        Console.WriteLine("PASS paired casts with equal local pet numbers, no-input defeat, fresh retry, original slots");
    }

    void OpenRoom()
    {
        Wait(() => H.Link.Joined && G.Link.Joined && !G.Link.WaitingRelease && !H.Link.WaitingRelease, "handshake");
        world = true;
        foreach (var command in new[] { Ready, NearRing, ConfirmRing, Loaded, Arrived, NearGate, Open }) Both(command);
        Check(profile.All(p => p.ActiveAdventures == 1) && H.Authority.Starts == 1, "frozen builds");
        foreach (int i in new[] { 0, 1 })
        {
            Check(!profile[i].TrySetSkill(InputActionId.SkillSlotH, seat[i].View.Slots[2], null, out _), "in combat edit");
            var hints = ExpeditionForms.Hints(seat[i].View,i,router[i],profile[i].Catalog.Config);
            Check(hints.Contains("U ") && (hints.Contains("开核后") || hints.Contains("停用")), "local slots " + hints);
        }
    }

    void Drive(bool toCore)
    {
        for (int t = 0; t < 3900; t++)
        {
            var f = H.Authority.Frame;
            if (f.State != TrialState.Fighting || toCore && f.Step == 5 && f.LocalTick >= f.OpenTick) break;
            int Keys(int i) => ExpeditionIntent.Encode(RaidPilot.Next(f, i),seat[i].View.Slots);
            G.Link.Advance(1d/120,Keys(guest));
            H.Link.Advance(1d/120,Keys(host));
            if ((t & 15) == 0) Thread.Sleep(1);
        }
        var lastFrame = H.Authority.Frame;
        Check(toCore ? lastFrame.State == TrialState.Fighting && lastFrame.Step == 5 : lastFrame.State == TrialState.Cleared,
            $"pilot step={lastFrame.Step} tick={lastFrame.LocalTick} reason={lastFrame.Failure} host={H.Message} guest={G.Message}");
    }

    RaidFrame Frame => H.Authority.Frame;
    RaidSeat Mine => Frame.Seats[guest];
    RaidSeat Remote => G.View.Battle.Seats[guest];
    void Drop(bool arc, bool expire)
    {
        var before = Frame;
        var prior = Mine;
        var order = arc ? prior.Orders.Arc : prior.Orders.Wall;
        var run = H.Link.RunId;
        G.Link.Interrupt();
        var held = new[] { arc ? InputKey.U : InputKey.F };
        Wait(() => H.Link.Reconnecting, "drop", held);
        for (int t=0; t<(expire ? 150 : 12); ++t) Tick(null,held);
        Check(G.Link.Reconnect() && profile.All(p => p.ActiveAdventures == 1), "keep locks");
        Wait(() => G.Link.Joined && H.Link.Joined, "rejoin", held);
        int elapsed = G.View.Battle.Elapsed - before.Elapsed;
        var live = arc ? Remote.Orders.Arc : Remote.Orders.Wall;
        int slot = arc ? 2 : 0;
        Check(elapsed >= 12 && G.Link.RunId == run && G.Link.WaitingRelease && Remote.Orders.Pact == prior.Orders.Pact &&
            Remote.Orders.Owner == guest && Remote.Orders.Cooldowns[slot] == prior.Orders.Cooldowns[slot] - elapsed &&
            Remote.CoreDamage == prior.CoreDamage && Remote.Mp == prior.Mp && Remote.Orders.Back.Command == 0 &&
            G.View.Slots.SequenceEqual(MageSet) && H.Authority.Starts == 1 && H.Authority.Resumes == 1,
            "lost lock, paid state, countdown or credit");
        Check(expire ? live == null : live != null && live.Command == order.Command && live.Pet == order.Pet &&
            live.ToX == order.ToX && live.ToY == order.ToY && live.Remaining == order.Remaining - elapsed,
            "remaining order time");
        Tick(null,held); Tick();
        Check(!G.Link.WaitingRelease && G.Send(Arrived), "release first");
        Wait(() => G.View.Quay.Arrived, "return to arena");
        Check(Mine.Orders.Back.Command == 0, "held reconnect replay");
        Console.WriteLine($"PASS reconnect host={host} owner={guest} order={(arc ? "arc" : "wall")} expired={expire}: same pact, paid once, elapsed ticks deducted");
    }

    void Exercise(bool arc, bool expire)
    {
        OpenRoom();
        var pets = new[] { InputKey.A, InputKey.D };
        Tick(Frame.Seats[host].Job == Mage ? pets : null, pets);
        Wait(() => Mine.FoxLife > 0 && Mine.StoneLife > 0, "pets");
        Tick(null,new[] { InputKey.U, InputKey.F }); Tick();
        Check(Mine.Orders.Cooldowns.All(t => t == 0), "closed Core");
        Drive(true);
        for (int t=0; t<40 && Math.Abs(Mine.X-Frame.TargetX)>65; ++t)
            Tick(null,new[] { Mine.X > Frame.TargetX ? InputKey.LeftArrow : guest == 0 ? InputKey.J : InputKey.K });
        int face = Math.Sign(Frame.TargetX - Mine.X);
        Tick(null,new[] { face < 0 ? InputKey.LeftArrow : guest == 0 ? InputKey.J : InputKey.K }); Tick();
        for (int t=0; t<160 && Mine.Mp < 24; ++t) Tick(null,t % 8 == 0 ? new[] { InputKey.L } : null);
        Check(Mine.Mp >= 24 && Mine.FoxLife > 0 && Mine.StoneLife > 0, "funded");
        Tick(null,new[] { InputKey.H }); Tick();
        var start = Mine;
        var other = Frame.Seats[host];
        Check(start.Orders.Cooldowns.All(t => t == 0), "old binding");
        var key = new[] { arc ? InputKey.U : InputKey.F };
        Tick(null,key);
        Wait(() => arc ? Mine.Orders.Arc != null : Mine.Orders.Wall != null, "order admitted",key);
        Wait(() => arc ? Remote.Orders.Arc?.Remaining > 0 : Remote.Orders.Wall?.Remaining > 0, "replicated",key);
        int dmg = arc ? 16 : 18;
        Check(Mine.Mp == start.Mp - (arc ? 20 : 24) && Mine.CoreDamage == start.CoreDamage + dmg &&
            Frame.Seats[host].CoreDamage == other.CoreDamage && Frame.Seats[host].Mp == other.Mp &&
            (other.Orders == null || other.Orders.Pact != Mine.Orders.Pact && Frame.Seats[host].Orders.Cooldowns.All(cd => cd == 0)),
            $"attribution: guest x={Mine.X} y={Mine.Y} target={Frame.TargetX}/{Frame.TargetY} facing={Mine.Facing} mp={Mine.Mp}/{start.Mp} credit={Mine.CoreDamage}/{start.CoreDamage}");
        var hints = ExpeditionForms.Hints(G.View,guest,router[guest],profile[guest].Catalog.Config);
        Check(hints.Contains(arc ? "收回" : "垒不挡机关"), hints);
        var snapshot = Remote;
        snapshot.Orders.Owner ^= 1;
        Check(!ExpeditionOrders.Matches(snapshot, guest, MageSet), "wrong owner");
        snapshot.Orders.Owner = guest;
        Check(!ExpeditionOrders.Matches(snapshot, guest, new[] { Arc, null, Wall }), "moved slot");
        Check(Encoding.UTF8.GetByteCount(H.Link.Snapshot) < ExpeditionLink.MaxSnapshotBytes, "size");
        Drop(arc,expire);
        Tick(null,key); Tick();
        if (arc && !expire)
        {
            Wait(() => Remote.Orders.Back.Command > 0, "manual return");
            Check(Remote.Orders.Back.Command == Remote.Orders.Out.Command && Remote.Orders.Back.Pet == Remote.Orders.Out.Pet &&
                Remote.Orders.Back.Strike == Remote.Orders.Out.Strike+1 && Mine.CoreDamage == start.CoreDamage + dmg*2 &&
                Mine.Mp == start.Mp - 20 && Mine.Orders.Arc == null, "manual return after release");
        }
        else Check(Mine.CoreDamage == start.CoreDamage + dmg && Mine.Orders.Back.Command == 0, "no repeated order");
        Drive(false);
        Wait(() => G.View.Battle?.State == TrialState.Cleared, "finish");
        Check(profile.All(p => p.ActiveAdventures == 0) && H.Authority.Starts == 1, "released locks");
    }

    static void Main()
    {
        Layouts(); Commands(); Reject();
        using (var pair = new Controls(1,"both",new[] { Mage, Mage },new[] { MageSet, MageSet })) pair.FailAndRestart();
        foreach (string problem in new[] { "version", "table", "seat", "identity", "gate" })
        {
            using var pair = new Controls(0, problem, new[] { Sword, Mage }, new[] { SwordSet, MageSet });
            pair.Wait(() => pair.H.Link.Closed && pair.G.Link.Closed,problem);
            Check(pair.H.Authority.Starts == 0 && pair.H.Link.Error == pair.G.Link.Error &&
                !string.IsNullOrEmpty(pair.G.Link.Error) && pair.profile.All(p => p.ActiveAdventures == 0), problem);
            Console.WriteLine($"PASS both denied {problem}: {pair.G.Link.Error}");
        }
        foreach (int host in new[] { 0, 1 })
        foreach (bool arc in new[] { true, false })
        {
            string[] jobs = { Mage, Mage };
            if (!arc) jobs[host] = Sword;
            using var pair = new Controls(host,arc ? "arc" : "wall",jobs,jobs.Select(Set).ToArray());
            pair.Exercise(arc, false);
        }
        foreach (bool arc in new[] { true, false })
        {
            using var pair = new Controls(0, arc ? "expireArc" : "expireWall", new[] { Mage, Mage }, new[] { MageSet, MageSet });
            pair.Exercise(arc,true);
        }
        foreach (int host in new[] { 0,1 })
        foreach (string other in new[] { Sword,Mage })
        {
            using var pair = new Controls(host,"legacy"+other,new[] { other,Mage },null);
            pair.OpenRoom(); pair.Drive(false);
            pair.Wait(() => pair.G.View.Battle?.State == TrialState.Cleared, "legacy clear");
            Check(pair.profile.All(p => p.ActiveAdventures == 0) && pair.Frame.Seats.All(p => p.Orders == null ||
                p.Orders.Slots.All(id => id != Arc && id != Wall)), "legacy drift");
            Console.WriteLine($"PASS pre-V12 {other}/summoner host={host} cleared, builds released");
        }
    }
}
