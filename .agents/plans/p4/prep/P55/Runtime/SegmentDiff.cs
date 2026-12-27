using System;
using System.Linq;
using DnfPixel.Combat;

namespace DnfPixel.StoneReview
{
    // Read-only D1 preflight. A declaration on SkillDefinition only describes a field.
    // Neither it nor P29's single test proposal is a grant from a frozen target table.
    public readonly struct SegmentReview
    {
        public readonly string Reason;
        public readonly bool Declared;
        public bool Proposal => Reason == "PROPOSAL_ONLY";
        public bool Authorized => false;

        internal SegmentReview(string reason, bool declared = false)
        { Reason = reason; Declared = declared; }
    }

    public static class SegmentDiff
    {
        public const string Carrier = "segments[].carrier";

        public static SegmentReview Inspect(CombatConfig campaign, string job, string skillId,
            string segmentId, string field = Carrier)
        {
            if (campaign?.skills == null || string.IsNullOrEmpty(skillId)) return new("MISSING_SKILL");
            var matches = campaign.skills.Where(s => s != null && s.id == skillId).ToArray();
            if (matches.Length != 1) return new(matches.Length == 0 ? "MISSING_SKILL" : "AMBIGUOUS_SKILL");
            var skill = matches[0];
            if (skill.@class != job || (job != "swordsman" && job != "summoner")) return new("CLASS");
            var parts = skill.segments;
            var slots = skill.overrideSlots;
            if (skill.kind == "command" || job == "summoner")
            {
                if (skill.kind != "command" || parts == null || parts.Length != 0 || slots == null || slots.Length != 0)
                    return new("COMMAND_DRIFT");
                return new(string.IsNullOrEmpty(segmentId) ? "NO_SEGMENTS_OR_SLOTS" : "TRACE_LABEL_ONLY");
            }
            if (string.IsNullOrEmpty(segmentId) || parts == null) return new("MISSING_SEGMENT");
            var found = parts.Where(p => p != null && p.id == segmentId).ToArray();
            if (found.Length != 1) return new(found.Length == 0 ? "MISSING_SEGMENT" : "AMBIGUOUS_SEGMENT");
            if (field != Carrier) return new("OUT_OF_SCOPE");
            if (slots == null || !slots.Contains(field)) return new("NO_FIELD");
            if (slots.Distinct().Count() != slots.Length) return new("AMBIGUOUS_FIELD");
            var part = found[0];
            if (part.carrier != "actor" || part.events == null) return new("SHAPE_DRIFT", true);
            if (skillId == "swordsman_edge_storm" && segmentId == "wave")
            {
                if (part.events.Length != 3 || part.events.Any(e => e == null || !e.active || e.type != "hitbox"))
                    return new("SHAPE_DRIFT", true);
                return new("PROPOSAL_ONLY", true);
            }
            return new(part.events.Length == 0 ? "KEEP_OWNER" : "NO_TARGET_GRANT", true);
        }
    }
}
