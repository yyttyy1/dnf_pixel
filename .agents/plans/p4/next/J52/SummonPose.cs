using System;
using DnfPixel.Combat;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        // An observer installed once at admission, before tick one, not on first render. This
        // also records a command issued and interrupted between two renders of a slow frame.
        internal SummonEvent PoseReceipt { get; private set; }
        internal int PoseTick { get; private set; }

        void RememberSummonPose(SummonEvent e)
        {
            if (e.RunId != Summon.RunId) return;
            if (e.Kind == "summon.guard.success")
            {
                if (e.CommandSequence != Summon.WardSequence || IsJumping || Summon.Blink > 0 ||
                    (PoseReceipt.RunId == e.RunId && PoseReceipt.CommandSequence > e.CommandSequence &&
                     Summon.Cast > 0)) return;
            }
            else if (e.Kind == "summon.command.wind" ||
                     !e.Kind.StartsWith("summon.command.", StringComparison.Ordinal)) return;
            // Jump/blink/ward replace the old order too. Mobility takes its time from the
            // current simulation fields and ward can resume only while the actual ward lasts.
            PoseReceipt = e;
            PoseTick = Summon.Age;
        }
    }
}

namespace DnfPixel.Adventure
{
    // SignalTable.cs contains the integer tick boundaries and native right/left cell IDs.
    internal sealed partial class Signal
    {
        internal readonly string Name;
        internal readonly int Duration;
        readonly int[] start, right, left;

        Signal(string name, int duration, int[] start, int[] right, int[] left)
        {
            Name = name; Duration = duration;
            this.start = start; this.right = right; this.left = left;
        }

        internal int Slot(int tick, int facing)
        {
            int i = start.Length - 1;
            while (i > 0 && start[i] > tick) --i;
            return (facing < 0 ? left : right)[i];
        }

        static Signal Order(SummonEvent e) => (e.Kind,e.Outcome) switch {
            ("summon.command.basic", "cast") => BasicCast,
            ("summon.command.rally", "cast") => RallyCast,
            ("summon.command.ember", "summon") => EmberSummon,
            ("summon.command.ember", "renew") => EmberRenew,
            ("summon.command.ember", "pursuit") => EmberPursuit,
            ("summon.command.mist", "cast_and_summon") => MistCastAndSummon,
            ("summon.command.mist", "renew") => MistRenew,
            ("summon.command.mist", "intercept") => MistIntercept,
            ("summon.command.stone", "summon") => StoneSummon,
            ("summon.command.stone", "renew") => StoneRenew,
            ("summon.command.stone", "bash") => StoneBash,
            ("summon.guard.success", "success") => GuardSuccess,
            ("summon.guard.success", "perfect") => GuardPerfect,
            ("summon.command.drive", "cast") => DriveCast,
            ("summon.command.recall", "cast") => RecallCast,
            ("summon.command.feather", "cast") => FeatherCast,
            ("summon.command.shelter", "cast") => ShelterCast,
            _ => null
        };

        internal static Signal Sample(BattleSimulation b, out int tick)
        {
            var s = b.Summon;
            tick = 0;
            if (b.Hp <= 0) return DownDefeated;
            if (b.HurtMs > 0)
            {
                tick = (int)Math.Round((360 - b.HurtMs) * .12);
                return b.IsJumping ? HurtAir : HurtGround;
            }
            if (s.Blink > 0) { tick = SummonPact.BlinkTime - s.Blink; return BlinkCast; }
            if (b.IsJumping)
            {
                tick = (int)Math.Round(b.HeroFlightMs / 560.0 * (b.Windborne ? 800 : 560) * .12) - 1;
                return b.Windborne ? JumpWind : JumpNormal;
            }
            var e = b.PoseReceipt;
            if (s.RunId == e.RunId)
            {
                var action = Order(e);
                int age = s.Age - b.PoseTick;
                bool live = e.Kind == "summon.guard.success" ? s.Ward > 0 && s.WardSequence == e.CommandSequence : s.Cast > 0;
                if (action != null && live && (uint)age < action.Duration) { tick = age; return action; }
            }
            // A simultaneous hold uses the last armed input, ties follow the order of J21.Read.
            int newest = SummonPact.Confirm;
            Signal hold = null;
            for (int i = 0; i < 4; i++)
            {
                int held = s.HoldTicks((SummonHold)(1 << i));
                if (held <= 0 || held > newest || held >= SummonPact.Confirm) continue;
                newest = held;
                hold = i == 0 ? RallyHold : i == 1 ? EmberHold : i == 2 ? MistHold : StoneHold;
            }
            if (hold != null) { tick = newest - 1; return hold; }
            if (s.Ward > 0) { tick = SummonPact.WardTime - s.Ward; return WardCast; }
            return null;
        }
    }
}
