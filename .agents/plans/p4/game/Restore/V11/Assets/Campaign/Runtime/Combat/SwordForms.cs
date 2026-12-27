using System;
using DnfPixel.Progression;

namespace DnfPixel.Combat
{
    // Costs, cooldowns, range, event and clip timing come from the campaign tables.
    public static class SwordForms
    {
        public const string Lift = "swordsman_star_lift", Arc = "swordsman_far_arc";
        public const int LiftRow = 2, ArcRow = 5, LaunchMs = 700, Push = 48;
        public static bool Includes(string id) => id == Lift || id == Arc;
        internal static int Row(string id) => id == Lift ? LiftRow : id == Arc ? ArcRow : -1;

        // Test foot centres. A large radius must never pull in a target behind the caster.
        internal static bool Reaches(SkillEvent hit, float dx, float depth, int facing) =>
            dx * facing >= 0 && Math.Abs(dx * facing - hit.offset[0]) <= hit.size[0] * .5f &&
            Math.Abs(depth) <= hit.size[1] * .5f;

        internal static float LiftHeight(float remaining) => remaining <= 0 ? 0 :
            56 * (float)Math.Sin(Math.PI * remaining / LaunchMs);

        // A pre-1.1 Lv50 file cannot level again. Offer the missing lesson explicitly,
        // then learn + equip together in TrySetSkill's transaction, never during a read.
        internal static bool CanStudy(GameProfile profile, CombatConfig config, string id)
        {
            if (!Includes(id) || profile.classId != CharacterClassCatalog.Swordsman ||
                profile.unlockedSkills.Contains(id)) return false;
            foreach (var row in config.progression)
                if (row.level <= profile.level && Array.IndexOf(row.unlocks ?? Array.Empty<string>(), "skill." + id) >= 0)
                    return config.Skill(id).@class == profile.classId;
            return false;
        }
    }

    public sealed partial class BattleSimulation
    {
        private void SwordContact(CombatEnemy e)
        {
            if (OnHuntRail(e)) return;
            if (!e.IsAlive || e.Definition.kind == "boss" ||
                e.Definition.kind == "area_lock" || e.IsAttacking || (e.IsWarning && !e.IsInterruptible)) return;
            if (EquippedSkillId == SwordForms.Arc)
            {
                e.X = Clamp(e.X + Facing * SwordForms.Push, Left + e.Radius, Right - e.Radius);
                return;
            }
            if (e.LiftMs > 0) return;
            // A lift may cut an interruptible tell, but cannot overwrite a longer opening.
            string attack = e.CurrentAttack?.id;
            float remaining = e.State == EnemyState.Staggered ? e.StateDurationMs - e.StateMs : 0;
            if (CourtWall?.Owner == e && !CourtWall.Active) CourtWall = null;
            EnemyBrain.Interrupt(e, Math.Max(remaining, SwordForms.LaunchMs));
            e.LiftMs = SwordForms.LaunchMs;
            if (attack != null) Emit(CombatEventType.Interrupted, "player", e.InstanceId, e.Damage, e.X, e.Y, attack);
        }

        // An isolated target uses the same actor, hitboxes, resource and cooldown code as a room.
        // No campaign, service, profile or reward is created by practice.
        internal static BattleSimulation SwordDrill(CombatConfig config)
        {
            var ids = new[] { SwordForms.Lift, SwordForms.Arc };
            var room = new BattleSimulation(config, false, new CombatBuild(ids), ids);
            var dummy = room.enemies[0];
            dummy.X = room.X + 94;
            dummy.Y = room.Y;
            dummy.Health = 1000000;
            return room;
        }

        internal float FormAge => SwordForms.Includes(EquippedSkillId) ? casting.Timeline.CastAgeMs : 0;
    }

    // Optional host-side chapter/training seat. The host owns the validated character and
    // snapshots all slots on admission. Clients only supply buttons and axes per tick.
    // Not the raid/trial input surface. The transport owns packet ordering and retransmit.
    public sealed class SwordRoomSeat
    {
        readonly string[] slots;
        public BattleSimulation Room { get; }
        public long LastTick { get; private set; }

        public SwordRoomSeat(ProgressionService owner, string node, string branch = null)
        {
            if (owner == null || owner.Profile.classId != CharacterClassCatalog.Swordsman)
                throw new ArgumentException("需要剑士席位");
            owner.Catalog.ValidateProgress(owner.Profile);
            var build = owner.CreateBuild();
            slots = owner.Profile.skillLoadout.Snapshot(build);
            Room = new BattleSimulation(owner.Catalog.Config, true, build, slots);
            Room.StartEncounter(node, branch);
        }

        public bool Step(long tick, CombatCommand buttons, int pressedSlots)
        {
            if (tick != LastTick + 1 || pressedSlots < 0 || pressedSlots > 7 || Room.Finished ||
                buttons.EquippedSkillId != null || buttons.SecondSkillId != null || buttons.ThirdSkillId != null) return false;
            string Slot(int i) => (pressedSlots & (1 << i)) != 0 ? slots[i] : null;
            Room.Tick(new CombatCommand(buttons.Horizontal, buttons.Depth, buttons.BasicAttack, buttons.Chase,
                buttons.Break, buttons.Guard, buttons.Jump, Slot(0), Slot(1), Slot(2), buttons.Updraft,
                buttons.Traverse, buttons.TraverseX, buttons.TraverseY));
            LastTick = tick;
            return true;
        }
    }
}
