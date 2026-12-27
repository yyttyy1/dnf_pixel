using DnfPixel.Combat;
using M4.SoloTrial;
using UnityEngine;

namespace M4.SoloTrial
{
    public sealed partial class TrialGate
    {
        internal int Facing => room.Facing;
        internal float VisualJump => room.VisualJump;
        internal float VisualHurt => room.VisualHurt;
        internal string VisualSegment => room.VisualSegment;
        internal float VisualProgress => room.VisualProgress;
    }
}

namespace DnfPixel.Adventure
{
    internal sealed partial class BattleHeroPose
    {
        int trialTick = -1;
        float lastX, lastY;
        bool trialMoving;

        internal void SampleTrial(TrialGate t)
        {
            if (trialTick != t.Elapsed)
            {
                trialMoving = trialTick >= 0 && trialTick < t.Elapsed && (lastX != t.X || lastY != t.Y);
                trialTick = t.Elapsed; lastX = t.X; lastY = t.Y;
            }
            float ms = t.Elapsed * CombatFrameClock.TickMs;
            var segment = t.VisualSegment;
            var u = t.VisualProgress;
            if (t.State == TrialState.Cleared) Set("idle", 0);
            else if (t.Hp <= 0) Set("hurt", 110);
            else if (t.FormId == SwordForms.Lift) Slash("A", segment, u, 0, 128.5f, 128.5f, 200, 380);
            else if (t.FormId == SwordForms.Arc) Slash("X", segment, u, 0, 249, 249, 340, 520);
            else if (t.Action == CombatAction.Guard)
                Set("D", segment == "perfect" ? 150*u : segment == "guard" ? 150+160*u : 310+100*u);
            else if (t.Action == CombatAction.Break) Slash("S", segment, u, .45f, 280, 343, 420, 600);
            else if (t.Action == CombatAction.Chase) Slash("A", segment, u, .35f, 90, 128.5f, 200, 380);
            else if (t.Action == CombatAction.BasicAttack) Slash("X", segment, u, .35f, 200, 249, 340, 520);
            else if (t.VisualHurt > 0) Set("hurt", 360 - t.VisualHurt);
            else if (t.VisualJump > 0) Set("jump", BattleSimulation.JumpDurationMs - t.VisualJump);
            else if (trialMoving) Set("run", ms * .87f % 420);
            else Set("idle", ms % 1680);
        }
    }

    internal sealed partial class BattleHeroArt
    {
        internal void DrawTrial(TrialGate t, LayeredHeroSprites view, WornAppearance worn)
        {
            if (t.State == TrialState.Fighting && t.Hp > 0 &&
                SwordFormPose.TryFrame(t.FormId,t.VisualSegment,t.VisualProgress,out int form))
            {
                view.Draw(worn,t.FormId,form,t.Facing);
                return;
            }
            pose.SampleTrial(t);
            DrawSelected(view,worn,t.Facing);
        }
    }
}
