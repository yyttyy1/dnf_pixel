#if P94_LIGHT && P94_CD_ONLY
#error Choose one mana policy for this build.
#endif
namespace DnfPixel.Combat
{
    // A build, not mutable global state: one fight can never change prices mid-cast.
    public static class ManaRules
    {
#if P94_LIGHT
        public static string Policy => "light";
#elif P94_CD_ONLY
        public static string Policy => "cd";
#else
        public static string Policy => "original";
#endif
        public static bool Light => Policy == "light";
        public static int RecallBoostCost => Light ? 4 : 0;
        public static int IdlePerSecond => Light ? 2 : 0;
        public static int CrossingCost => SkillCost("crossing", 12);
        public static int BreakCost => SkillCost("swordsman_break", 25);
        public static float Price(string id, float original) => Policy == "original" ? original : SkillCost(id, (int)original);
        public static int SkillCost(string id, int original)
        {
            if (Policy == "cd") return 0;
            if (!Light) return original;
            return id switch {
                "crossing" => 0,
                "swordsman_chase" => 8,
                "swordsman_break" => 10,
                "swordsman_whirlwind" => 12,
                "swordsman_parry" => 4,
                "swordsman_skyfall" => 16,
                "swordsman_edge_storm" => 22,
                "swordsman_star_lift" => 8,
                "swordsman_far_arc" => 10,
                "summoner_drive" => 12,
                "summoner_recall" => 0,
                "summoner_feather" => 16,
                "summoner_shelter" => 12,
                "summoner_return_arc" => 8,
                "summoner_step_wall" => 10,
                "summoner_tidehart" => 16,
                _ => original
            };
        }
        public static int ChoiceCost(string id, int original) => SkillCost(id, original);
        public static int PetCost(int i, bool summon, bool renew, int original)
        {
            if (Policy == "cd") return 0;
            if (!Light) return original;
            if (renew) return 0;
            return i switch { 0 => 8, 1 => 10, 2 => summon ? 6 : 0, _ => original };
        }
    }
}
