using System.IO;
using DnfPixel.Combat;

namespace DnfPixel.Expedition
{
    // Shared by lobby hello, admission and resume. A price change must invalidate
    // even two builds advertising the same policy name and campaign JSON.
    internal static class ExpeditionMana
    {
#if P94_LIGHT
        internal const string Version = "1.2-orders-1-light-1";
#elif P94_CD_ONLY
        internal const string Version = "1.2-orders-1-cd-1";
#else
        internal const string Version = "1.2-orders-1";
#endif
        internal static void Write(BinaryWriter writer)
        {
            if (ManaRules.Policy == "original") return; // Exact P80 wire format.
            writer.Write(ManaRules.Policy);
            writer.Write(ManaRules.IdlePerSecond);
            writer.Write(ManaRules.RecallBoostCost);
            // The raw table digest already binds the original sword costs.
            foreach (string id in new[] { "swordsman_basic_attack", "swordsman_guard", "swordsman_chase",
                "swordsman_break", SwordForms.Lift, SwordForms.Arc })
            {
                writer.Write(id);
                writer.Write(ManaRules.Price(id, -1)); // -1 denotes unchanged from table.
            }
            for (int i = 0; i < 3; ++i)
            {
                writer.Write(ManaRules.PetCost(i, true, false, -1));
                writer.Write(ManaRules.PetCost(i, false, false, -1));
                writer.Write(ManaRules.PetCost(i, false, true, -1));
            }
            writer.Write(SummonPact.ChoiceCount);
            for (int i = 0; i < SummonPact.ChoiceCount; ++i)
            {
                writer.Write(SummonPact.ChoiceId(i));
                writer.Write(SummonPact.ChoiceCost(i));
            }
        }
    }
}
