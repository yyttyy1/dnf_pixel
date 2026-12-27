using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.P54;

namespace DnfPixel.P102
{
    // A detached snapshot, also used as a transaction's working copy. Never a profile object.
    public sealed class StoneState
    {
        public const int Width = 3, PresetCount = 2;
        public string Player, Character, Job;
        public long Revision;
        public int Active, Progress, Sand;
        public bool Locked;
        public Stone[] Inventory = Array.Empty<Stone>();
        public string[] Pool = Array.Empty<string>();
        public string[][] Presets = {new string[Width], new string[Width]};
        public Dictionary<string, string> Receipts = new Dictionary<string, string>(StringComparer.Ordinal);
        public string[] Equipped => (string[])Presets[Active].Clone();
        public string[] Referenced => Presets.SelectMany(row => row).ToArray();

        internal static string[] Samples(string job) => job switch
        {
            "swordsman" => new[] {"mock_A", "mock_A2", "mock_B", "sample_sword_3"},
            "summoner" => new[] {"mock_C", "mock_C2", "mock_D", "sample_summon_3"},
            _ => Array.Empty<string>()
        };

        // P71's A/A2 and C/C2 stand for variants of ONE synthetic skill, not real permissions.
        public string SkillOf(string instanceId)
        {
            string kind = Array.Find(Inventory, item => item.InstanceId == instanceId).StoneId;
            int index = Array.IndexOf(Pool, kind);
            return index < 0 ? null : Pool[index == 1 ? 0 : index];
        }

        internal StoneState Copy() => new StoneState {
            Player = Player, Character = Character, Job = Job, Revision = Revision, Active = Active,
            Progress = Progress, Sand = Sand, Locked = Locked, Inventory = (Stone[])Inventory.Clone(),
            Pool = (string[])Pool.Clone(), Presets = Presets.Select(row => (string[])row.Clone()).ToArray(),
            Receipts = new Dictionary<string, string>(Receipts, StringComparer.Ordinal)
        };

        internal static bool ValidId(string id, int limit = 160) => !string.IsNullOrWhiteSpace(id) &&
            id.Length <= limit && !id.Any(c => char.IsControl(c) || char.IsSurrogate(c));

        internal string Validate()
        {
            if (!ValidId(Player) || !ValidId(Character) || (Job != "swordsman" && Job != "summoner") ||
                Pool == null || !Pool.SequenceEqual(Samples(Job)) || Locked || Revision < 0 ||
                (uint)Progress > 5 || Sand < 0 || (uint)Active >= PresetCount || Inventory == null ||
                Inventory.Length > 4096 || Presets?.Length != PresetCount || Receipts == null ||
                Receipts.Any(x => !ValidId(x.Key) || !ValidId(x.Value, 512))) return "invalid";
            var ids = new HashSet<string>(StringComparer.Ordinal);
            foreach (Stone item in Inventory)
            {
                if (!ValidId(item.InstanceId)) return "invalid";
                if (!ids.Add(item.InstanceId)) return "duplicate";
                if (!Pool.Contains(item.StoneId)) return "incompatible";
            }
            foreach (string[] row in Presets)
            {
                if (row?.Length != Width) return "invalid";
                var used = new HashSet<string>(StringComparer.Ordinal);
                var skills = new HashSet<string>(StringComparer.Ordinal);
                foreach (string id in row)
                {
                    if (id == null) continue;
                    if (!ids.Contains(id)) return "missing";
                    if (!used.Add(id)) return "duplicate";
                    if (!skills.Add(SkillOf(id))) return "same_skill";
                }
            }
            return "ok";
        }
    }
}
