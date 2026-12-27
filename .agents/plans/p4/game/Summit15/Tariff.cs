    // No mutable global setting. Default(struct) is the current campaign policy;
    // only TrialRoom.Start can attach the opt-in tariff, including on retry.
    internal readonly struct SummonTariff
    {
        internal readonly bool Summit;
        SummonTariff(bool summit) => Summit = summit;
        internal static readonly SummonTariff Solo = new SummonTariff(true);
#if P109_SOLO_ORDERS && P109_SOLO_LIGHT
        bool Discount => Summit;
#else
        bool Discount => false;
#endif
        internal bool Light => Discount || ManaRules.Light;
        internal int RecallBoostCost => Light ? ManaRules.LightBoost : 0;
        internal int Idle => Light ? ManaRules.LightIdle : 0;
        internal int ChoiceCost(int i) => Discount ?
            ManaRules.LightSkill(SummonPact.ChoiceId(i), SummonPact.ChoiceCost(i)) : SummonPact.ChoiceCost(i);
        internal int PetCost(int i, bool summon, bool renew, int original) => Discount ?
            ManaRules.LightPet(i, summon, renew, original) : ManaRules.PetCost(i, summon, renew, original);
        internal int Intercept => PetCost(1, true, false, 25);
    }
