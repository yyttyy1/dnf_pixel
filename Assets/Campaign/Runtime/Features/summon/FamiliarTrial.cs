using System;

namespace DnfPixel.Adventure
{
    // A self-contained challenge: the campaign's inventory, skill costs and clock never advance.
    internal sealed class FamiliarTrial
    {
        internal const int Hz = 120, Limit = 60 * Hz, KeeperLife = 2100, Pact = 13 * Hz;
        internal const int Tell = 132, Strike = 30, WardTime = 108, WardRest = 5 * Hz;
        internal const int Left = 75, Right = 472, Radius = 98;
        internal enum Order { Ember, Mist, Stone, Rally, Ward, Retry, Wind, Blink, Jump }
        internal enum Stage { Ready, Fighting, Won, Lost }

        internal sealed class Pet
        {
            internal readonly string Name;
            internal readonly int Cost, Damage, Period;
            internal int Life, UntilHit, LastHit, Dealt;
            internal Pet(string name, int cost, int damage, int period)
            { Name = name; Cost = cost; Damage = damage; Period = period; }
            internal bool Active => Life > 0;
        }

        internal readonly Pet[] Team = {
            new Pet("炉火狐", 32, 27, 112), new Pet("雾铃鸮", 28, 23, 135), new Pet("矿甲犰", 22, 13, 174)
        };
        internal Action<string> Sound;
        internal Stage State { get; private set; }
        internal int Tick, Hp, Boss, Bond, WardCD, Cast, Hurt, LockX, Impact, Burst, LastDamage;
        internal int Rallies, Blocks, Dodges, Movement, Position;
        internal const int WindLife = 8 * Hz, WindRest = 14 * Hz, BlinkRest = 384, BlinkSpan = 26;
        internal int WindTicks, WindCD, BlinkCD, Blink, From, To, JumpTime, Air, Facing;
        internal bool High => JumpTime == 96;
        internal int Lift => Air <= 0 ? 0 : (int)Math.Round((High ? 86 : 40) * Math.Sin(Math.PI * Air / JumpTime));
        internal bool Phased => Blink > 14 && Blink <= 21;
        internal bool OverWave => Lift >= 48;
        int nextHit, strikes, energy, noticeEnd;
        string notice;
        double remainder;

        internal FamiliarTrial() { Reset(); }
        internal int Mana => energy / Hz;
        internal bool Angry => Boss <= KeeperLife / 2;
        internal int Warning => State == Stage.Fighting && nextHit - Tick <= Tell ? nextHit - Tick : 0;
        internal bool Wave => strikes % 3 == 2;
        internal bool WaveImpact => Impact > 0 && strikes % 3 == 0;
        internal bool Shield => WardCD > WardRest - WardTime;
        internal bool Finished => State == Stage.Won || State == Stage.Lost;
        internal int Active => (Team[0].Active ? 1 : 0) + (Team[1].Active ? 1 : 0) + (Team[2].Active ? 1 : 0);
        internal string Tip => Warning > 0 ? (Shield && WardCD - (WardRest - WardTime) >= Warning ? "护阵已就绪，可以抵挡这次攻击！" :
                           Wave ? "全场震波！借风高跳越过金线，或在落锤前 0.9 秒内开启护阵。" : "追踪落锤！左右移动、星隙移离开红区，或开启护阵。") :
            Tick < noticeEnd ? notice : Active == 0 ? "伙伴已离场，重新召唤以继续进攻。" :
            Bond == 100 ? "共鸣已满！下令合击，伙伴越多伤害越高。" :
            "火狐强攻，铃鸮远射，矿甲犰减伤。伙伴剩 3 秒可续约，护阵挡下攻击可回蓝。";

        void Reset()
        {
            State = Stage.Ready;
            Tick = WardCD = Cast = Hurt = Impact = Burst = LastDamage = 0;
            Bond = Rallies = Blocks = Dodges = Movement = strikes = noticeEnd = 0;
            Position = LockX = 168;
            WindTicks = WindCD = BlinkCD = Blink = From = To = JumpTime = Air = 0;
            Facing = 1;
            nextHit = 4 * Hz;
            Hp = 100; Boss = KeeperLife; energy = 60 * Hz; remainder = 0;
            foreach (var pet in Team) pet.Life = pet.UntilHit = pet.LastHit = pet.Dealt = 0;
        }

        void Show(string message, string cue)
        {
            notice = message; noticeEnd = Tick + 170; Sound?.Invoke(cue);
        }

        internal void Issue(Order order, int axis = 0)
        {
            if (order == Order.Retry) { Reset(); Sound?.Invoke("UiConfirm"); return; }
            if (Finished) return;
            if (order == Order.Wind || order == Order.Blink || order == Order.Jump)
            {
                if (State != Stage.Fighting || Hurt > 0) return;
                if (order == Order.Wind && WindCD == 0)
                {
                    WindTicks = WindLife; WindCD = WindRest;
                    Show("借风印 · 8 秒内跳跃自动升空，能越过震波。", "TrialOpen");
                }
                if (order == Order.Jump && Air == 0 && Blink == 0)
                {
                    JumpTime = Air = WindTicks > 0 ? 96 : 67;
                    Sound?.Invoke(High ? "TrialMark" : "Evade");
                }
                if (order == Order.Blink && BlinkCD == 0)
                {
                    int direction = axis != 0 ? Math.Sign(axis) : Facing;
                    if (axis == 0 && (Position + direction * 104 < Left || Position + direction * 104 > Right)) direction = -direction;
                    int destination = Math.Max(Left, Math.Min(Right, Position + 176 * direction));
                    if (destination == Position) { Show("墙边无法再移，换个方向。", "UiError"); return; }
                    From = Position; To = destination; Facing = direction;
                    BlinkCD = BlinkRest; Blink = BlinkSpan;
                    Show("星隙移 · 星光相接时可穿过落锤。", "Evade");
                }
            }
            else if (order == Order.Ward)
            {
                if (State != Stage.Fighting || WardCD > 0) return;
                WardCD = WardRest;
                Show("护阵展开 · 持续 0.9 秒", "TrialOpen");
            }
            else if (order == Order.Rally)
            {
                if (Active == 0 || Bond < 100) return;
                Bond = 0; Rallies++; Cast = 60; Burst = 50;
                int damage = Active * 45;
                Show("共鸣合击 · " + Active + " 名伙伴造成 " + damage + " 点伤害", "BreakSuccess");
                Damage(damage);
            }
            else
            {
                var pet = Team[(int)order];
                if (pet.Life > 3 * Hz || Mana < pet.Cost) return;
                State = Stage.Fighting;
                energy -= pet.Cost * Hz;
                if (!pet.Active) pet.UntilHit = 42;
                Show(pet.Name + (pet.Active ? " · 续约成功" : " · 应召而来"), "TrialMark");
                pet.Life = Pact; Cast = 60;
            }
        }

        void Damage(int damage)
        {
            Boss = Math.Max(0, Boss - damage);
            if (Boss == 0) { State = Stage.Won; Sound?.Invoke("TrialVictory"); }
        }

        internal void Advance(float seconds, int axis)
        {
            if (State != Stage.Fighting) return;
            remainder += Math.Max(0d, Math.Min(.25d, seconds)) * Hz;
            while (remainder >= 1 && State == Stage.Fighting)
            {
                remainder--;
                Step(axis);
            }
        }

        void Step(int axis)
        {
            Tick++;
            if (WindTicks > 0) WindTicks--;
            if (WindCD > 0) WindCD--;
            if (Air > 0 && --Air == 0) JumpTime = 0;
            if (BlinkCD > 0) BlinkCD--;
            int oldX = Position;
            if (Blink > 0)
            {
                if (--Blink == BlinkSpan-7) Position = To;
            }
            else
            {
                if (axis != 0) Facing = Math.Sign(axis);
                Position = Math.Max(Left, Math.Min(Right, Position + 2 * axis));
            }
            Movement = Position - oldX;
            energy = Math.Min(100 * Hz, energy + 7);
            if (Cast > 0) Cast--;
            if (Burst > 0) Burst--;
            if (Hurt > 0) Hurt--;
            if (Impact > 0) Impact--;
            foreach (var pet in Team)
            {
                if (pet.LastHit > 0) pet.LastHit--;
                if (!pet.Active) continue;
                if (--pet.UntilHit == 0)
                {
                    pet.UntilHit = pet.Period; pet.LastHit = Strike;
                    pet.Dealt += pet.Damage;
                    Bond = Math.Min(100, Bond + 9);
                    Damage(pet.Damage);
                    if (Finished) return;
                    Sound?.Invoke("Hit");
                }
                pet.Life--;
            }
            if (Warning == Tell)
            {
                LockX = Position;
                Sound?.Invoke(Wave ? "WarningRing" : "WarningHeavy");
            }
            if (Tick == nextHit)
            {
                Impact = 90;
                LastDamage = 0;
                if (Wave && OverWave)
                { Dodges++; Show("越过震波 · 借风成功", "Evade"); }
                else if (!Wave && (Math.Abs(Position - LockX) > Radius || Phased))
                { Dodges++; Show("闪避成功", "Evade"); }
                else if (Shield)
                {
                    Blocks++; energy = Math.Min(100 * Hz, energy + 16 * Hz);
                    Show("护阵挡下落锤 · 恢复 16 魔力", "Perfect");
                }
                else
                {
                    LastDamage = (Wave ? 36 : 27) - (Team[2].Active ? 8 : 0);
                    Hp = Math.Max(0, Hp - LastDamage); Hurt = 30;
                    Show("受击 · 生命 −" + LastDamage, "Hurt");
                }
                strikes++;
                nextHit = Tick + (Angry ? 300 : 396);
            }
            if (WardCD > 0) WardCD--;
            if (Hp == 0 || Tick == Limit) { State = Stage.Lost; Sound?.Invoke("TrialFailure"); }
        }
    }
}
