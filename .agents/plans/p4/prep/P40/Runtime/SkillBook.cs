using System;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.SummonTactics;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Progression
{
    // Older saves can have passed an expansion level without ever seeing its reward.
    // No other missing skill is a catch-up offer. Merely reading a book never grants one.
    public static class SkillBook
    {
        public static bool CanStudy(GameProfile profile, CombatConfig catalog, string id)
        {
            if (SwordForms.Includes(id)) return SwordForms.CanStudy(profile, catalog, id);
            if ((id != OrderState.Arc && id != OrderState.Wall) ||
                profile.classId != CharacterClassCatalog.Summoner || profile.unlockedSkills.Contains(id)) return false;
            foreach (var row in catalog.progression)
                if (row.level <= profile.level && Array.IndexOf(row.unlocks ?? Array.Empty<string>(), "skill." + id) >= 0)
                    return catalog.Skill(id).@class == profile.classId;
            return false;
        }

        // The second press is part of the first order. A visible cooldown must not
        // conceal the live recall window or direct the player to pay a second time.
        internal static string Prompt(string id, IOrderView orders)
        {
            if (id == OrderState.Arc)
            {
                if (orders.ArcWindup > 0) return "火狐冲出";
                if (orders.ReturnTicks > 0) return $"再按收回 {Math.Ceiling(orders.ReturnTicks / 12d) / 10:0.0}秒";
            }
            if (id == OrderState.Wall)
            {
                if (orders.WallWindup > 0) return "矿甲犰筑垒";
                if (orders.WallTicks > 0) return $"到垒后 {Math.Ceiling(orders.WallTicks / 12d) / 10:0.0}秒";
            }
            return null;
        }
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class Campaign
    {
        SkillPage skillPage;
        internal SkillPage Book => skillPage ??= new SkillPage(this);
    }

    // One page per live character. The review owns the displayed old ID, never a live
    // reference to the latest slot. Mouse and keyboard both have to accept it explicitly.
    internal sealed class SkillPage
    {
        internal const int Rows = 3;
        readonly Campaign game;
        internal int Slot { get; private set; }
        internal int Cursor { get; private set; }
        internal int Page => Cursor / Rows;
        internal int Pages => (game.SkillChoices.Length + Rows - 1) / Rows;
        internal bool Reviewing { get; private set; }
        internal bool Study { get; private set; }
        internal string Previous { get; private set; }
        internal string Next { get; private set; }
        internal SkillPage(Campaign owner) { game = owner; }

        internal void Reset() { Cancel(); Slot = Cursor = 0; }
        internal void Cancel() { Reviewing = Study = false; Previous = Next = null; }
        internal void Select(int index)
        {
            if (!Reviewing && index >= 0 && index < Campaign.Slots.Length) Slot = index;
        }
        internal void Turn(int delta)
        {
            if (Reviewing || Pages < 2) return;
            Cursor = Math.Min((Page + Pages + delta) % Pages * Rows + Cursor % Rows, game.SkillChoices.Length - 1);
        }

        internal void Review(int row)
        {
            if (Reviewing || row < -1 || row >= game.SkillChoices.Length) return;
            var p = game.P;
            var build = game.Service.CreateBuild();
            var slots = p.skillLoadout.Snapshot(build);
            string next = null;
            bool learn = false;
            if (row >= 0)
            {
                Cursor = row;
                var (skill, level) = game.SkillChoices[row];
                next = skill.id;
                int owner = Array.IndexOf(slots, next);
                if (owner >= 0 && owner != Slot) { game.Message = "请先在原槽卸下这招。"; return; }
                if (owner == Slot) next = null;
                else if (!build.HasUnlockedSkill(next))
                {
                    learn = SkillBook.CanStudy(p, game.Service.Catalog.Config, next);
                    if (!learn) { game.Message = $"{skill.name} · Lv.{level} 学习，当前尚未学会。"; return; }
                }
            }
            if (next == null && slots[Slot] == null) { game.Message = "此槽已空。"; return; }
            Previous = slots[Slot]; Next = next; Study = learn; Reviewing = true;
        }

        internal bool Confirm()
        {
            if (!Reviewing) return false;
            bool saved = game.SetSkill(Campaign.Slots[Slot], Previous, Next, Study);
            Cancel();
            return saved;
        }

        // Return true only when leaving the whole page. At most one edge per frame;
        // navigation and confirmation on the same frame can never commit a different row.
        internal bool Read(Func<InputActionId, bool> pressed)
        {
            if (pressed(Pause))
            {
                if (!Reviewing) return true;
                Cancel();
            }
            else if (Reviewing) { if (pressed(Interact)) Confirm(); }
            else if (pressed(MoveLeft)) Select((Slot + 2) % 3);
            else if (pressed(MoveRight)) Select((Slot + 1) % 3);
            else if (pressed(MoveUp) && Pages > 0) Cursor = (Cursor + game.SkillChoices.Length - 1) % game.SkillChoices.Length;
            else if (pressed(MoveDown) && Pages > 0) Cursor = (Cursor + 1) % game.SkillChoices.Length;
            else if (pressed(Interact)) Review(Cursor);
            else for (int i = 0; i < Campaign.Slots.Length; ++i)
                if (pressed(Campaign.Slots[i])) { Select(i); break; }
            return false;
        }
    }
}
