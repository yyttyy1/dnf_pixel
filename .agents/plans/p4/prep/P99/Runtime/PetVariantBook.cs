using System;

namespace DnfPixel.Combat
{
    // The book describes choices on existing orders. None of these IDs is an equippable skill.
    public static class PetVariantBook
    {
        public const int RailTicks = 36, RailRange = 360, RailDepth = 24;
        public const int LatchLock = 24, LatchTicks = 48, LatchX = 80, LatchY = 40;
        public const int GapLock = 36, GapTicks = 48, FieldX = 160, FieldY = 64, GapX = 48, GapY = 24;

        static readonly (string id, string name, string skill, int ticks, int power, string hint)[] forms = {
            ("summoner_ember_rail", "离轨", "summoner_drive", RailTicks, 50,
                "纵移离开直轨，火狐在 0.3 秒后冲过。留在轨上会落空。"),
            ("summoner_mist_latch", "移灯", "summoner_feather", LatchTicks, 70,
                "前 0.2 秒内可转身再按一次改落点。0.4 秒后落羽，范围更小。"),
            ("summoner_stone_gap", "留隙", "summoner_step_wall", GapTicks, 30,
                "离开旧印，0.3 秒时脚下留隙。0.4 秒后震裂旧印，缺口无伤，不立垒。")
        };

        public static string Id(int pet) => forms[pet].id;
        public static string Name(int pet) => forms[pet].name;
        public static string Skill(int pet) => forms[pet].skill;
        public static int Delay(int pet) => forms[pet].ticks;
        public static int Power(int pet) => forms[pet].power;
        public static string Hint(int pet) => forms[pet].hint;
    }

    // Copy by value for rendering. The gap tracks the owner until its single lock tick.
    public readonly struct PetVariantCue
    {
        public readonly int Pet, Age, Delay, Facing;
        public readonly long CommandSequence, PetInstanceId;
        public readonly bool Locked;
        public readonly float X, Y, FromX, FromY, GapX, GapY;
        public bool Active => CommandSequence > 0;

        internal PetVariantCue(int pet, int age, int facing, long command, long instance,
            bool locked, float x, float y, float fromX, float fromY, float gapX, float gapY)
        {
            Pet = pet; Age = age; Delay = PetVariantBook.Delay(pet); Facing = facing;
            CommandSequence = command; PetInstanceId = instance; Locked = locked;
            X = x; Y = y; FromX = fromX; FromY = fromY; GapX = gapX; GapY = gapY;
        }

        public bool Contains(float x, float y)
        {
            if (!Active) return false;
            float dx = Math.Abs(x - X), dy = Math.Abs(y - Y);
            if (Pet == 0) return x >= Math.Min(X, FromX) && x <= Math.Max(X, FromX) && dy <= PetVariantBook.RailDepth;
            if (Pet == 1) return dx <= PetVariantBook.LatchX && dy <= PetVariantBook.LatchY;
            return dx <= PetVariantBook.FieldX && dy <= PetVariantBook.FieldY &&
                (Math.Abs(x - GapX) > PetVariantBook.GapX || Math.Abs(y - GapY) > PetVariantBook.GapY);
        }
    }
}
