using DnfPixel.Combat;
using DnfPixel.LanternWalk;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal sealed partial class BattleHeroPose
    {
        internal void Lantern(LanternDuel d,bool moving)
        {
            float u = d.SegmentT;
            var segment = d.Segment;
            if (d.Hp <= 0) Set("hurt",110);
            else if (d.Action == CombatAction.Guard)
                Set("D",segment == "perfect" ? 150*u : segment == "guard" ? 150+160*u : 310+100*u);
            else if (d.Action == CombatAction.Break) Slash("S",segment,u,.45f,280,343,420,600);
            else if (d.Action == CombatAction.Chase) Slash("A",segment,u,.35f,90,128.5f,200,380);
            else if (d.Action == CombatAction.BasicAttack) Slash("X",segment,u,.35f,200,249,340,520);
            else if (d.Tick-d.LastHurtTick<16) Set("hurt",(d.Tick-d.LastHurtTick)*1000f/120);
            else if (d.JumpTicks>0) Set("jump",(68-d.JumpTicks)*560f/68);
            else Set(moving ? "run" : "idle",d.Tick*1000f/120 % (moving ? 420 : 1680));
        }
    }

    internal sealed partial class BattleHeroArt
    {
        internal (string,int) LanternPose(LanternDuel d,bool moving)
        {
            pose.Lantern(d,moving);
            if (!clips.TryGetValue(pose.Clip,out var frames) || frames.Count==0) return ("idle",0);
            int i=frames.Count-1;
            while (i>0 && frames[i].ms>pose.Ms+.0001f) i--;
            return (pose.Clip=="idle" ? "combatIdle" : pose.Clip,i);
        }
    }

    internal sealed partial class Signal
    {
        internal static int LanternPose(LanternDuel d)
        {
            if (d.Hp<=0) return DownDefeated.Slot(0,d.Facing);
            if (d.Tick-d.LastHurtTick<16) return HurtGround.Slot(d.Tick-d.LastHurtTick,d.Facing);
            if (d.JumpTicks>0) return JumpNormal.Slot(68-d.JumpTicks,d.Facing);
            var signal=Order(d.LastSummon);
            int tick=d.Tick-d.LastSummonTick;
            if (signal!=null && tick<signal.Duration && d.Action!=CombatAction.None)
                return signal.Slot(tick,d.Facing);
            if (d.WardTicks>0) return WardCast.Slot(SummonPact.WardTime-d.WardTicks,d.Facing);
            return -1;
        }
    }

    public sealed partial class M4Game
    {
        sealed partial class LanternVisit
        {
            readonly BattleHeroArt swordArt = new BattleHeroArt();
            readonly Texture2D[] pets = new Texture2D[3];
            static readonly string[] species = { "ember", "mist", "stone" };

            void Partner(int slot,int dx,int dy)
            {
                if (!pets[slot]) pets[slot]=Resources.Load<Texture2D>("P4/familiar/"+species[slot]);
                int x=run.X+dx*run.Facing;
                if (x<28 || x>612) x=2*run.X-x;
                if (pets[slot]) Cell(pets[slot],run.Age/15%8,At(x-24,run.Y+dy-42,48,48),64,run.Facing<0);
            }

            (string,int) Pose()
            {
                if (!run.Summoner)
                {
                    if (D!=null) return swordArt.LanternPose(D,run.Moving);
                    return run.Moving ? ("town",24+run.Age*10/36%14) : ("idle",run.Age/34%6);
                }
                if (D!=null)
                {
                    int action=Signal.LanternPose(D);
                    if (action>=0) return ("action",action);
                }
                return run.Moving ? ("motion",(run.Facing<0 ? 24 : 16)+run.Age/4%8) : ("idle",run.Age/12%60);
            }

            void Owner()
            {
                if (D?.PartnerActive==true) Partner(0,48,-6);
                if (D?.OwlActive==true) Partner(1,-48,-32);
                if (D?.StoneActive==true) Partner(2,-37,10);
                // During the escort the owner stands on the near side of the shaft. Keep
                // the virtual foot at the actual interaction point; never move combat art.
                int x=run.X, y=run.Y;
                Box(At(x-12,y-2,24,4),new Color32(35,22,39,112));
                var (clip,slot)=Pose();
                var rect=At(x-TownMotion.FootX,y-TownMotion.FootY-(D?.JumpHeight??0),TownMotion.DrawWidth,TownMotion.DrawHeight);
                if (!ui.cards.Paint(rect,ui.Appearance,clip,slot,run.Facing))
                    ui.Label(2*x-64,2*y-68,150,"角色图像缺失",ui.small);
            }
        }
    }
}
