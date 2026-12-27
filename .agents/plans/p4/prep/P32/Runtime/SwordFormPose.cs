using DnfPixel.Combat;

namespace DnfPixel.Adventure
{
    // Select once from the simulation clock; neither the renderer nor the outfit owns hit-stop.
    internal static partial class SwordFormPose
    {
        static int Find(int[] times, float ms, int first, int end)
        {
            int i = end - 1;
            while (i > first && times[i] > ms + .0001f) --i;
            return i;
        }

        internal static bool TryFrame(string skill, string segment, float progress, out int slot)
        {
            slot = -1;
            if (!SwordForms.Includes(skill) || !(progress >= 0 && progress <= 1)) return false;
            var keys = skill == SwordForms.Lift ? Lift : Arc;
            int part;
            switch (segment)
            {
                case "windup": part = 0; break;
                case "strike": part = 1; break;
                case "recovery": part = 2; break;
                default: return false;
            }
            int first = keys.starts[part], end = keys.starts[part+1];
            int start = keys.ms[first];
            // Segment end belongs to the current segment until the rule actually switches it.
            slot = Find(keys.ms, start + progress * (keys.ms[end] - start), first, end);
            return true;
        }

        internal static bool TryYard(int row, int ageMs, out string skill, out int slot)
        {
            skill = row == SwordForms.LiftRow ? SwordForms.Lift : row == SwordForms.ArcRow ? SwordForms.Arc : null;
            slot = -1;
            if (skill == null || ageMs < 0) return false;
            int[] times = (skill == SwordForms.Lift ? Lift : Arc).ms;
            if (ageMs >= times[times.Length - 1]) return false;
            slot = Find(times, ageMs, 0, times.Length - 1);
            return true;
        }
    }
}
