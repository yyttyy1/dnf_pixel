using DnfPixel.Combat;

namespace DnfPixel.Adventure
{
    // A ferry visit owns a separate simulation. Keep its input and build out of Campaign.Battle.
    internal readonly struct ChorusEntry
    {
        readonly int level, selected;

        internal ChorusEntry(Campaign game)
        {
            level = game.Summoner ? game.P.level : 0;
            selected = 0;
            for (int pet = 0; level > 0 && pet < 3; ++pet)
                if (game.Chorus.Selected(pet)) selected |= 1 << pet;
        }

        internal void Admit(BattleSimulation room)
        {
            if (level <= 0 || room?.Summon == null) return;
            int equipped = 0;
            for (int slot = 0; slot < Campaign.Slots.Length; ++slot)
                for (int pet = 0; pet < 3; ++pet)
                    if (room.SummonSlot(slot) == PetVariantBook.Skill(pet)) equipped |= 1 << pet;
            room.EnablePetVariants(selected & equipped);
            room.EnableTidehart(level);
        }

        internal static string FerryGuide(string route) => route switch {
            FerryBoard.Mist => "合奏与变招可用 · 点灯和发信号需亲自操作",
            FerryBoard.Lantern => "灯会只用基础招式 · 合奏与变招停用",
            FerryBoard.Mirror => "演武和练习靠拨镜与普攻 · 合奏与变招停用",
            _ => "本场合奏与变招停用"
        };
    }
}
