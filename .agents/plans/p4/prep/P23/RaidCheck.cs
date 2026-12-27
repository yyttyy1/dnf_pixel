using System;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using M4.SoloTrial;

// Test-only hooks in the archived P19 driver; host seat 0, guest seat 1 throughout.
sealed partial class Driver
{
    readonly int[] starts = new int[2], hits = new int[2], facing = new int[2];
    readonly bool[] seen = new bool[2], requested = new bool[2];
    static string Form(int i) => i == 0 ? SwordForms.Lift : SwordForms.Arc;
    static int Slot(int i) => i == 0 ? 2 : 1;

    void EquipForm(int i)
    {
        if (jobs[i] != "swordsman") return;
        var owner = services[i];
        var key = i == 0 ? InputActionId.SkillSlotH : InputActionId.SkillSlotG;
        string old = owner.Profile.skillLoadout.Resolve(key, owner.CreateBuild());
        Check(owner.TrySetSkill(key, old, Form(i), out var why), why);
    }

    int FormKeys(int i, ExpeditionView view, int pilot)
    {
        if (jobs[i] != "swordsman") return pilot;
        var f = view.Battle;
        var seat = f.Seats[i];
        string form = Form(i);
        Check(view.Slots[Slot(i)] == form, "frozen slot");
        int tap = ExpeditionIntent.Encode(new RaidPress(new CombatCommand(equippedSkillId:form)), view.Slots);
        Check(tap == 1 << (21 + Slot(i)), "not an isolated slot edge");
        // Try the same slot on every mechanic well before Core opens. It may never be buffered.
        if (f.Step < 5 || f.LocalTick < f.OpenTick - 18) return f.LocalTick % 12 == 1 ? pilot | tap : pilot;
        if (f.LocalTick < f.OpenTick || requested[i]) return pilot;
        if (Rules != ExpeditionSession.CoreRules) return f.LocalTick % 12 == 1 ? pilot | tap : pilot;
        if (seat.Mp < config.Skill(form).mp || Math.Abs(seat.X-f.TargetX) > 100 || Math.Abs(seat.Y-f.TargetY) > 28)
            return pilot;
        int face = Math.Sign(f.TargetX-seat.X);
        // Give any existing action time to release, and use normal transport edges to start the form.
        if (seat.FormId == form || seat.LiftContacts + seat.ArcContacts > 0)
        { requested[i] = true; return pilot; }
        return (f.LocalTick % 6 < 3 ? tap : 0) | (face < 0 ? 1 : 2);
    }

    void ReadForms(RaidFrame before)
    {
        var frame = room.Frame;
        for (int i = 0; i < 2; i++)
        {
            var p = frame.Seats[i];
            var old = before.Seats[i];
            var form = Form(i);
            if (guest?.Battle?.Seats[i].FormId == form) seen[i] = true;
            if (p.FormId == null) continue;
            Check(Rules == ExpeditionSession.CoreRules && p.Job == "swordsman" && p.FormId == form &&
                frame.Step == 5 && frame.LocalTick >= frame.OpenTick, "unauthorized form");
            if (old.FormId == null)
            {
                Check(starts[i] == 0 && old.Mp - p.Mp == config.Skill(form).mp, "duplicate or cost");
                starts[i] = frame.Elapsed;
                facing[i] = p.Facing;
            }
            Check(p.Facing == facing[i] && (i == 0 ? p.LiftCooldownMs : p.ArcCooldownMs) > 0, "facing/cooldown");
            if (p.ArcContacts + p.LiftContacts == old.ArcContacts + old.LiftContacts) continue;
            hits[i] = frame.Elapsed - starts[i] + 1;
            Check(hits[i] == (i == 0 ? 12 : 23) && p.FormSegment == "strike" &&
                p.CoreDamage-old.CoreDamage == (i == 0 ? 12 : 20), "contact timing or contribution");
        }
    }

    void CheckForms()
    {
        for (int i=0; i<2; ++i)
        {
            bool enabled = jobs[i] == "swordsman" && Rules == ExpeditionSession.CoreRules;
            var p = guest.Battle.Seats[i];
            Check(seen[i] == enabled && (hits[i] > 0) == enabled &&
                p.LiftContacts == (enabled && i == 0 ? 1 : 0) && p.ArcContacts == (enabled && i == 1 ? 1 : 0),
                $"{id} seat {i}: guest form={seen[i]}, start={starts[i]}, impact={hits[i]}");
        }
        Console.WriteLine($"{id} {Rules}: six phases, guest confirmed H lift tick={hits[0]}, G arc tick={hits[1]}");
    }

    void ResumeCore()
    {
        var prior = room.Frame.Seats[1];
        Drop("arc-reconnect");
        previous[1] = 0;
        var remote = guest.Battle.Seats[1];
        Check(guest.Slots[Slot(1)] == Form(1) && remote.ArcContacts == 1 && remote.Mp == prior.Mp &&
            remote.ArcCooldownMs > 0 && remote.ArcCooldownMs < prior.ArcCooldownMs &&
            remote.CoreDamage == prior.CoreDamage && services[1].ActiveAdventures == 1,
            "reconnect reset paid arc");
        Console.WriteLine("same run resumed after G impact: one arc, MP and contribution kept, cooldown advanced");
    }
}
