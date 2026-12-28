using System;
using System.Globalization;
using DnfPixel.Combat;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // Shared by the three ordinary sword HUDs. The snapshot is reused across IMGUI passes.
        sealed class FightRead
        {
            public string Name, Foe;
            public int Level, More, Combo;
            public float Hp, MaxHp, Mp, MaxMp, Life, MaxLife;
            public bool Boss;
            public CombatEnemy Target;
            public FightSlot[] Slots;

            public void ReadTarget(BattleSimulation b)
            {
                Target = null;
                Boss = false;
                int alive = 0;
                float nearest = float.PositiveInfinity;
                // Keep the objective visible when its escorts approach. Otherwise show the
                // nearest survivor, with spawn order breaking ties. This never aims an attack.
                foreach (var enemy in b.Enemies)
                {
                    if (!enemy.IsAlive) continue;
                    ++alive;
                    bool boss = enemy.Definition.kind == "boss";
                    float dx = enemy.X - b.X, dy = enemy.Y - b.Y;
                    float distance = dx * dx + dy * dy;
                    if (boss == Boss ? distance >= nearest : !boss) continue;
                    Target = enemy;
                    Boss = boss;
                    nearest = distance;
                }
                More = Math.Max(0, alive - 1);
                Foe = Target?.Definition.name ?? "";
                Life = Target?.Health ?? 0;
                MaxLife = Target?.MaxHealth ?? 0;
            }
        }

        sealed class FightSlot
        {
            public readonly int Icon;
            public readonly string Name, Detail;
            public readonly InputActionId Action;
            public readonly SkillDefinition Skill;
            public string Key, Note;
            public float Ready;
            public bool Active, Disabled;
            InputKey binding;
            int lastTenth;
            string countdown;

            public FightSlot(int icon, InputActionId action, string name, string detail, SkillDefinition skill = null)
            {
                Icon = icon;
                Action = action;
                Skill = skill;
                Name = name;
                Detail = skill != null && skill.mp > 0 ? $"{detail}  ·  消耗 {skill.mp:0.##} 蓝" : detail;
            }

            // A positive timer must never read 0.0. Only format when the visible digit changes.
            public string Seconds(float ms)
            {
                int tenth = (int)Math.Ceiling(ms / 100f);
                if (countdown == null || lastTenth != tenth)
                {
                    lastTenth = tenth;
                    countdown = (tenth / 10f).ToString("0.0", CultureInfo.InvariantCulture);
                }
                return countdown;
            }

            public void Show(InputProfile profile, bool active, bool usable, float progress, string note)
            {
                var key = profile.GetKey(Action);
                if (Key == null || binding != key) Key = InputKeyCatalog.DisplayName(binding = key);
                Active = active;
                Disabled = !active && (!usable || key == InputKey.None);
                Ready = Math.Max(0, Math.Min(1, progress));
                Note = key == InputKey.None && !active ? "" : note;
            }

            public void Cast(InputProfile profile, BattleSimulation b, bool active, bool usable, float ms, string hint = "")
            {
                float total = Skill.cooldown * 1000f * b.CooldownScale;
                bool low = !active && b.Mp < Skill.mp;
                Show(profile, active, usable && ms <= 0 && !low, total > 0 ? 1 - ms / total : 1,
                    ms > 0 ? Seconds(ms) : low ? "缺蓝" : hint);
            }
        }

        readonly FightRead fightRead = new FightRead();
        CombatEnemy[] fightSpawns;

        FightSlot[] FightSlots(BattleSimulation b)
        {
            // Loadout is locked on room entry. Build returns a deep clone; read it once,
            // keeping the real action for each occupied slot even when F or G is empty.
            var ids = game.P.skillLoadout.Snapshot(b.Build);
            int count = 7;
            foreach (var id in ids) if (id != null) ++count;
            var slots = new FightSlot[count];
            FightSlot Skill(int icon, InputActionId action, string id, string detail)
            {
                var skill = game.Service.Catalog.Config.Skill(id);
                return new FightSlot(icon, action, skill.name, detail, skill);
            }
            slots[0] = Skill(0, BasicAttack, "swordsman_basic_attack", "命中回蓝，可接追斩");
            slots[1] = Skill(1, Chase, "swordsman_chase", "普攻命中后向前突斩");
            slots[2] = Skill(2, Break, "swordsman_break", "打断可破招的蓄力");
            slots[3] = Skill(3, Guard, "swordsman_guard", "迎面格挡，出手瞬间可精准防御");
            slots[4] = new FightSlot(4, Jump, "跳跃", "跃过地面攻击，借风印可提高跳跃高度");
            slots[5] = new FightSlot(5, Updraft, "借风印", "开启后可连续使用高跳");
            slots[6] = new FightSlot(6, Traverse, "折霞三渡", "配合方向连按三段  ·  首段消耗 12 蓝");
            int next = 7;
            for (int i = 0; i < ids.Length; ++i)
            {
                if (ids[i] == null) continue;
                string detail = ids[i] switch {
                    "swordsman_whirlwind" => "两次横扫身前与身后",
                    "swordsman_parry" => "精准防御收招后立即反击",
                    "swordsman_skyfall" => "重击前方稍远处的敌人",
                    "swordsman_edge_storm" => "向前方连续打出三道剑风",
                    _ => "地面施放"
                };
                slots[next++] = Skill(7 + i, Campaign.Slots[i], ids[i], detail);
            }
            return slots;
        }

        FightRead ReadFight()
        {
            var b = game.Battle;
            var f = fightRead;
            if (fightSpawns != b.Enemies)
            {
                f.Name = RosterName;
                f.Slots = FightSlots(b);
                fightSpawns = b.Enemies;
            }
            f.Level = game.P.level;
            f.Hp = b.Hp;
            f.MaxHp = b.MaxHp;
            f.Mp = b.Mp;
            f.MaxMp = b.MaxMp;
            f.Combo = battleReport.Combo;
            f.ReadTarget(b);

            var slots = f.Slots;
            var profile = keys.Profile;
            bool live = b.RoomActive && b.Hp > 0 && f.Target != null && b.HurtMs <= 0;
            bool idle = live && !b.IsJumping && b.Action == CombatAction.None;
            bool chase = b.CanChase;
            slots[0].Cast(profile, b, b.Action == CombatAction.BasicAttack, idle, b.BasicCooldownMs);
            slots[1].Cast(profile, b, b.Action == CombatAction.Chase, chase, b.ChaseCooldownMs,
                chase ? "可追斩" : "");
            slots[2].Cast(profile, b, b.Action == CombatAction.Break, idle, b.BreakCooldownMs,
                b.EmpoweredBreakReady ? "强化" : "");
            slots[3].Cast(profile, b, b.Action == CombatAction.Guard, idle, b.GuardCooldownMs);

            // Mobility uses independent tick timers, unaffected by equipment cooldown scaling.
            bool wind = b.WindTicks > 0;
            slots[4].Show(profile, b.IsJumping, idle, 1, (b.IsJumping ? b.Windborne : wind) ? "高跳" : "");
            var seal = slots[5];
            seal.Show(profile, wind, live && b.WindCooldown == 0,
                1 - b.WindCooldown / (float)BattleSimulation.WindRest,
                wind ? seal.Seconds(b.WindTicks * BattleSimulation.TickMs) :
                b.WindCooldown > 0 ? seal.Seconds(b.WindCooldown * BattleSimulation.TickMs) : "");
            var cut = slots[6];
            bool link = b.LinkRemaining > 0;
            bool low = b.Crossing == 0 && b.Mp < 12;
            cut.Show(profile, b.Traversing, idle && b.CrossingCooldown == 0 && !low,
                link ? b.LinkRemaining / (float)BattleSimulation.LinkTicks :
                b.Traversing ? b.CrossingTick / (float)b.CrossingLength :
                1 - b.CrossingCooldown / (float)BattleSimulation.CrossingRest,
                b.CrossingCooldown > 0 ? cut.Seconds(b.CrossingCooldown * BattleSimulation.TickMs) :
                link ? (b.Crossing == 1 ? "续二段" : "续三段") :
                b.Traversing ? (b.Crossing == 1 ? "一段" : b.Crossing == 2 ? "二段" : "终斩") : low ? "缺蓝" : "");

            for (int i = 7; i < slots.Length; ++i)
            {
                var slot = slots[i];
                string id = slot.Skill.id;
                var state = b.GetSkillAvailability(id);
                bool ready = live && state == SkillAvailability.Ready;
                slot.Cast(profile, b, b.EquippedSkillId == id, ready, b.GetSkillCooldownMs(id),
                    state == SkillAvailability.NeedsPerfectBlock ? "待精挡" :
                    ready && id == "swordsman_parry" ? "可反击" : "");
            }
            return f;
        }
    }
}
