using System;
using DnfPixel.Combat;
using DnfPixel.SummonTactics;

namespace DnfPixel.Expedition
{
    // A read-only projection from the host's live pact, never an input to combat. Identity is
    // (Quay.RunId, Owner, Pact, Command, Pet). Two casters can both own pet 1 and command 2.
    [Serializable]
    public sealed class ExpeditionOrders
    {
        public int Owner;
        public long Pact;
        public string[] Slots;
        public int[] Cooldowns;
        public int Feather, Recall, Shelter;
        public Flight Arc, Wall;
        public Leg Out, Back, Step;

        // Sparse snapshots may skip an entire return. These are observations of the latest
        // cast only. RaidSeat.CoreDamage, never the count of observations, is the credit.
        [Serializable]
        public struct Leg
        {
            public long Command, Pet, Strike;
            public int Tick;
        }

        internal sealed class Ledger
        {
            long pact;
            Leg outward, back, step;

            public void Observe(OrderEvent e)
            {
                if (pact != e.RunId) { pact = e.RunId; outward = back = step = default; }
                var leg = new Leg { Command = e.CommandSequence, Pet = e.PetInstanceId,
                    Strike = e.AttackSequence, Tick = e.Tick };
                switch (e.Phase)
                {
                    case "cast":
                        if (e.SkillId == OrderState.Arc) outward = back = default;
                        else step = default;
                        break;
                    case "out": outward = leg; break;
                    case "back": back = leg; break;
                    case "step": step = leg; break;
                }
            }

            public ExpeditionOrders Read(int owner, BattleSimulation caster)
            {
                var result = Capture(owner, caster);
                if (result == null || result.Pact != pact) return result;
                result.Out = outward; result.Back = back; result.Step = step;
                return result;
            }
        }

        [Serializable]
        public sealed class Flight
        {
            public long Command, Pet;
            public int Windup, Remaining, Facing;
            public float FromX, FromY, ToX, ToY;

            internal static Flight Read(OrderLeg leg, int delay, int remaining) => leg.SkillId == null ? null :
                new Flight { Command = leg.CommandSequence, Pet = leg.PetInstanceId, Windup = delay,
                    Remaining = remaining, Facing = leg.Facing, FromX = leg.FromX, FromY = leg.FromY,
                    ToX = leg.ToX, ToY = leg.ToY };
        }

        static ExpeditionOrders Capture(int owner, BattleSimulation caster)
        {
            if (owner < 0 || caster == null) return null;
            var pact = caster.Summon;
            var state = pact.orders;
            var view = new ExpeditionOrders {
                Owner = owner, Pact = pact.RunId, Slots = new string[3], Cooldowns = new int[3],
                Feather = pact.Feather, Recall = pact.Recall, Shelter = pact.Shelter,
                Arc = Flight.Read(state.Active(OrderState.Arc), state.ArcWindup, state.ReturnTicks),
                Wall = Flight.Read(state.Active(OrderState.Wall), state.WallWindup, state.WallTicks)
            };
            for (int i = 0; i < view.Slots.Length; i++)
            {
                view.Slots[i] = caster.SummonSlot(i);
                int choice = SummonPact.ChoiceSlot(view.Slots[i]);
                if (choice >= 0) view.Cooldowns[i] = pact.ChoiceTimers[choice];
            }
            return view;
        }

        internal string Hint(int i, RaidSeat seat)
        {
            var id = Slots[i];
            if (id == OrderState.Arc && Arc != null)
                return Arc.Windup > 0 ? "出发" : $"收回{Arc.Remaining / 120f:0.0}秒";
            if (id == OrderState.Wall && Wall != null)
                return Wall.Windup > 0 ? "筑垒" : "垒不挡机关";
            if (Cooldowns[i] > 0) return Math.Ceiling(Cooldowns[i] / 120d) + "秒";
            int choice = SummonPact.ChoiceSlot(id);
            int pet = SummonPact.ChoicePet(choice);
            if (pet == 0 && seat.FoxLife == 0) return "需火狐";
            if (pet == 1 && seat.OwlLife == 0) return "需铃鸮";
            if (pet == 2 && seat.StoneLife == 0) return "需矿甲犰";
            if (pet < 0 && seat.FoxLife + seat.OwlLife + seat.StoneLife == 0) return "需伙伴";
            int cost = SummonPact.ChoiceCost(choice);
            return seat.Mp < cost ? "缺蓝" : cost + "蓝";
        }

        internal static bool Matches(RaidSeat seat, int owner, string[] locked)
        {
            if (seat == null) return false;
            var view = seat.Orders;
            if (seat.Job != Progression.CharacterClassCatalog.Summoner) return view == null;
            if (seat.FormId != null) return false;
            if (view == null || view.Owner != owner || view.Pact <= 0 || view.Slots?.Length != 3 ||
                view.Cooldowns?.Length != 3 || locked?.Length != 3) return false;
            for (int i = 0; i < 3; ++i)
            {
                string id = view.Slots[i];
                if (id != locked[i] || view.Cooldowns[i] < 0 || (id == null ? view.Cooldowns[i] != 0 :
                    SummonPact.ChoiceSlot(id) < 0 || Array.IndexOf(view.Slots, id) != i)) return false;
            }
            bool Valid(Flight f, string id, int life, int delay, int duration) => f == null ||
                (life > 0 && Array.IndexOf(locked, id) >= 0 && f.Command > 0 && f.Pet > 0 &&
                (f.Facing == 1 || f.Facing == -1) && (f.Windup > 0 && f.Windup <= delay && f.Remaining == 0 ||
                 f.Windup == 0 && f.Remaining > 0 && f.Remaining <= duration));
            return Valid(view.Arc, OrderState.Arc, seat.FoxLife, OrderState.ArcDelay, OrderState.ReturnWindow) &&
                Valid(view.Wall, OrderState.Wall, seat.StoneLife, OrderState.WallDelay, OrderState.WallDuration);
        }
    }
}
