using System;
using System.Collections.Generic;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace M4.Journey
{
    // Keep the full tape in memory only. The second profile reads the first tape without
    // consulting the pilot or adapting any command to the second simulation.
    sealed class Tape
    {
        static readonly JsonSerializerOptions Json = new JsonSerializerOptions { IncludeFields = true };
        internal static string Encode(object value) => JsonSerializer.Serialize(value, Json);
        internal static string Hash(string text) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
        internal static string Profile(GameProfile p) => Hash(Regex.Replace(ProfileCodec.Encode(p),
            @"(chapter:(?:C1-0[1-4]:)?)[a-f0-9]{32}(?="")", "$1<request>"));

        readonly Tape source;
        readonly List<CombatCommand> commands = new List<CombatCommand>();
        readonly List<string> events = new List<string>();
        readonly Dictionary<string,int> types = new Dictionary<string,int>();
        readonly Dictionary<string,int> buttons = new Dictionary<string,int>();
        readonly Dictionary<string,int> casts = new Dictionary<string,int>();
        readonly Dictionary<string,int> hits = new Dictionary<string,int>();
        int moveTicks, depthTicks;
        internal readonly string Node;
        internal int Tick => commands.Count;
        internal int Clears => types.GetValueOrDefault("RoomCleared");
        internal int Victories => types.GetValueOrDefault("Victory");
        internal int Defeats => types.GetValueOrDefault("Defeated");
        internal bool Cast(string name) => casts.ContainsKey(name);
        internal float? FirstBasicHit { get; private set; }
        internal Tape(string node, Tape reference)
        {
            Node = node;
            source = reference;
            if (reference != null && node != reference.Node) throw new InvalidOperationException("Tape order: " + node);
        }

        static void Count(Dictionary<string,int> map, string key) => map[key] = map.GetValueOrDefault(key) + 1;
        internal CombatCommand Next(Func<CombatCommand> pilot)
        {
            if (source != null && Tick >= source.Tick) throw new InvalidOperationException($"{Node} tape exhausted at {Tick}");
            var c = source == null ? pilot() : source.commands[Tick];
            commands.Add(c);
            if (c.Horizontal != 0) moveTicks++;
            if (c.Depth != 0) depthTicks++;
            if (c.BasicAttack) Count(buttons, "X");
            if (c.Chase) Count(buttons, "A");
            if (c.Break) Count(buttons, "S");
            if (c.Guard) Count(buttons, "D");
            if (c.Jump) Count(buttons, "C");
            if (c.EquippedSkillId != null) Count(buttons, c.EquippedSkillId);
            if (c.SecondSkillId != null) Count(buttons, c.SecondSkillId);
            if (c.ThirdSkillId != null) Count(buttons, c.ThirdSkillId);
            return c;
        }

        internal void Observe(CombatEvent e)
        {
            if (e.Type == CombatEventType.RoomCleared && e.Detail != Node)
                throw new InvalidOperationException("Victory for a different room: " + e.Detail);
            if (e.Type == CombatEventType.ActionStarted) Count(casts, e.Detail ?? "?");
            if (e.Type == CombatEventType.Hit) Count(hits, e.Detail ?? "?");
            if (e.Type == CombatEventType.Hit && e.Detail == "BasicAttack" && FirstBasicHit == null) FirstBasicHit = e.Damage;
            Record(e.Type.ToString(), Encode(e));
        }

        internal void Record(string type, string data)
        {
            string row = $"{Tick}:{type}:{data}";
            if (source != null)
            {
                string expected = events.Count < source.events.Count ? source.events[events.Count] : "<end>";
                if (row != expected) throw new InvalidOperationException($"{Node} event {events.Count + 1}: {expected} != {row}");
            }
            events.Add(row);
            Count(types, type);
        }

        internal object Summary()
        {
            if (source != null && (Tick != source.Tick || events.Count != source.events.Count))
                throw new InvalidOperationException($"{Node} early end at {Tick}, events={events.Count}");
            return new { moveTicks, depthTicks, buttonTicks = buttons, casts, hits, inputSha256 = Hash(Encode(commands)),
                eventCounts = types, eventSha256 = Hash(string.Join("\n", events)) };
        }
    }
}
