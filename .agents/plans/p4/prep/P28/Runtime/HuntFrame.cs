using System;
using System.Collections.Generic;
using DnfPixel.Combat;

namespace DnfPixel.SideHunts
{
    [Flags]
    public enum HuntHit { None = 0, Other = 1, Break = 2, Owl = 4, StarLift = 8, FarArc = 16 }

    public interface IElite
    {
        int Chapter { get; }
        string Name { get; }
        string Guide { get; }
        float MaxHp { get; }
        void Reset(HuntFrame f);
        void Step(HuntFrame f);
    }

    public readonly struct HuntMark
    {
        public readonly string Kind;
        public readonly float X, Y, HalfWidth, HalfDepth;
        public HuntMark(string kind, float x, float y, float halfWidth, float halfDepth)
        {
            Kind = kind; X = x; Y = y; HalfWidth = halfWidth; HalfDepth = halfDepth;
        }
    }

    // One room, one fresh frame. Player actions resolve first; the elite reacts to actual hits.
    public sealed class HuntFrame
    {
        readonly BattleSimulation battle;
        readonly CombatEnemy enemy;
        internal HuntFrame(BattleSimulation battle, CombatEnemy enemy)
        { this.battle = battle; this.enemy = enemy; }

        public int Tick { get; internal set; }
        public float X => battle.X;
        public float Y => battle.Y;
        public float Hp => battle.Hp;
        public float Mp => battle.Mp;
        public float MaxHp => battle.MaxHp;
        public float MaxMp => battle.MaxMp;
        public float JumpHeight => battle.JumpHeight;
        public bool Summoner => battle.Summon != null;
        public bool Guard => battle.GuardActive || battle.Summon?.Ward > 0;
        public bool Phased => battle.Summon?.Phased == true;
        public float EnemyX { get => enemy.X; set => enemy.X = value; }
        public float EnemyY { get => enemy.Y; set => enemy.Y = value; }
        public int Facing { get => enemy.Facing; set => enemy.Facing = value < 0 ? -1 : 1; }
        public float EnemyHp => enemy.Health;
        public float HitDamage { get; internal set; }
        public HuntHit HitSource { get; internal set; }
        public bool Staggered { get; internal set; }
        public bool Interrupted => Staggered && HitDamage > 0 && (HitSource & (HuntHit.Break | HuntHit.Owl)) != 0;
        public float DamageScale { get; set; } = 1;
        public string Cue = "";
        public int Pose;
        public readonly List<HuntMark> Marks = new List<HuntMark>();

        public bool Strike(float damage) => battle.HuntStrike(enemy, damage);
        public float Drain(float amount) => battle.HuntMana(enemy, amount, false);
        public float Refund(float amount) => battle.HuntMana(enemy, amount, true);
    }
}
