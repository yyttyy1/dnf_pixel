using System;
using System.Linq;
using DnfPixel.P54;

namespace DnfPixel.P71
{
    // Disposable desk for one synthetic character. There is deliberately no inventory,
    // authorization, save, combat or conversion commit adapter in this preview.
    public sealed class StoneDesk
    {
        public const int Width = 3, PresetCount = 2, Hz = 120, SwitchTicks = 30 * Hz;
        public string Job { get; }
        public bool Samples { get; }
        public int Sand { get; }
        public int Active { get; private set; }
        public bool Locked { get; private set; }
        public bool Acting { get; private set; }
        public int Remaining { get; private set; }
        public int? LastCastPreset { get; private set; }
        public Stone[] Inventory => (Stone[])inventory.Clone();
        public string[] Slots(int preset) => (string[])presets[preset].Clone();
        public string[] LastCast => (string[])lastCast?.Clone();

        readonly Stone[] inventory;
        readonly string[] pool;
        string[][] presets = { new string[Width], new string[Width] };
        string[] lastCast;

        public static StoneDesk Inspect(string job) => new StoneDesk(job, false, 0);
        public static StoneDesk Rehearse(string job, int sand = 1) => new StoneDesk(job, true, sand);

        StoneDesk(string job, bool samples, int sand)
        {
            if (job != "swordsman" && job != "summoner") throw new ArgumentException(nameof(job));
            if (sand < 0) throw new ArgumentOutOfRangeException(nameof(sand));
            Job = job;
            Samples = samples;
            Sand = sand;
            pool = Array.Empty<string>();
            inventory = Array.Empty<Stone>();
            if (!samples) return;

            // P29 A/A2 (C/C2) address the same mock skill. The fourth kind is a
            // third mock skill local to this desk, not part of P54's drop budget.
            pool = job == "swordsman"
                ? new[] { "mock_A", "mock_A2", "mock_B", "sample_sword_3" }
                : new[] { "mock_C", "mock_C2", "mock_D", "sample_summon_3" };
            inventory = pool.Append(pool[0]).Select((kind, i) => new Stone(job + ":sample:" + i, kind)).ToArray();
        }

        // A P29 match only makes a proposal readable. No return value grants a stone.
        public string InspectWave(int level, bool learned, string[] equippedSkills)
        {
            if (Job != "swordsman") return "wrong_job";
            if (level < 1 || level > 50 || equippedSkills == null || equippedSkills.Length != Width) return "invalid";
            if (level < 44) return "level";
            if (!learned) return "unlearned";
            if (!equippedSkills.Contains("swordsman_edge_storm")) return "unbound";
            return "proposal_only";
        }

        ConversionView Conversions() => new ConversionView(pool, inventory, Sand, presets[Active],
            presets.SelectMany(row => row).ToArray(), Locked);
        public string PreviewSalvage(string instanceId) => Conversions().PreviewSalvage(instanceId);
        public string PreviewRedeem(string stoneId) => Conversions().PreviewRedeem(stoneId);

        int Skill(string instance)
        {
            var stone = Array.Find(inventory, x => x.InstanceId == instance);
            int index = Array.IndexOf(pool, stone.StoneId);
            return index == 1 ? 0 : index;
        }

        public string TrySet(int preset, int slot, string expected, string next)
        {
            if (!Samples) return "pool_closed";
            if (Locked) return "locked";
            if ((uint)preset >= PresetCount || (uint)slot >= Width) return "invalid";
            string[] row = presets[preset];
            if (row[slot] != expected) return "stale";
            if (next == expected) return "unchanged";
            if (next != null)
            {
                int skill = Skill(next);
                if (skill < 0) return "missing";
                for (int i = 0; i < Width; i++)
                {
                    if (i == slot || row[i] == null) continue;
                    if (row[i] == next) return "duplicate";
                    if (Skill(row[i]) == skill) return "same_skill";
                }
            }
            row[slot] = next;
            return "ok";
        }

        public string TrySwitch(int preset)
        {
            if (!Samples) return "pool_closed";
            if ((uint)preset >= PresetCount) return "invalid";
            if (preset == Active) return "unchanged";
            if (Acting) return "acting";
            if (Remaining > 0) return "cooldown";
            Active = preset;
            if (Locked) Remaining = SwitchTicks;
            return "ok";
        }

        public string SetRoom(bool enter)
        {
            if (!Samples) return "pool_closed";
            if (Locked == enter) return "unchanged";
            Locked = enter;
            Acting = false;
            Remaining = 0;
            lastCast = null;
            LastCastPreset = null;
            return "ok";
        }

        public string SetAction(bool start)
        {
            if (!Locked) return "town";
            if (Acting == start) return "unchanged";
            Acting = start;
            if (start)
            {
                LastCastPreset = Active;
                lastCast = Slots(Active);
            }
            return "ok";
        }

        public string Advance(int ticks)
        {
            if (!Locked) return "town";
            if (ticks <= 0) return "invalid";
            Remaining = Math.Max(0, Remaining - ticks);
            return "ok";
        }

        // Simulated reconnect to the same desk. Rows are mutable, inventory is not.
        public StoneDesk Snapshot()
        {
            var copy = (StoneDesk)MemberwiseClone();
            copy.presets = new[] { Slots(0), Slots(1) };
            return copy;
        }
    }
}
