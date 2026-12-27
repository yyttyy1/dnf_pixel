using System;
using DnfPixel.Combat;

namespace DnfPixel.MirrorTrace
{
    // Private measurement only. Event phases never become campaign segments or grants.
    public sealed partial class TraceRecorder
    {
        bool probeChorus;
        readonly Origin[] pendingForms = new Origin[3];
        Origin hart;
        bool mainSeen;
        int markedAt;

        internal void EnableChorusProbe()
        {
            if (tick != 0 || disposed || battle.Summon == null) throw new InvalidOperationException();
            probeChorus = true;
        }

        long ReviewPet(SummonEvent e)
        {
            if (!probeChorus || e.Kind != "summon.command.tidehart") return e.PetInstanceId;
            var tide = battle.Tide;
            if (tide.Waiting && tide.CommandSequence == e.CommandSequence && battle.Summon.RunId == e.RunId &&
                tide.PetInstanceId > 0 && tide.PetInstanceId != tide.PartnerInstance) return tide.PetInstanceId;
            throw new InvalidOperationException("Missing tide owner");
        }

        bool ObserveChorus(Origin from)
        {
            if (!probeChorus) return false;
            if (from.Skill == Tidehart.Id)
            {
                hart = from; mainSeen = false; markedAt = tick;
                Add(from,"command","lock","mark",x:battle.Tide.X1,y:battle.Tide.Y1);
                return true;
            }
            for (int p = 0; p < 3; ++p)
            {
                if ((battle.PetVariants & (1<<p)) == 0 || PetVariantBook.Skill(p) != from.Skill) continue;
                var cue = battle.PetCue(p);
                if (!cue.Active || cue.CommandSequence != from.Command || cue.PetInstanceId != from.Pet)
                    throw new InvalidOperationException("Missing variant owner");
                pendingForms[p] = from;
                Add(from,"command","lock",PetVariantBook.Id(p),x:cue.X,y:cue.Y);
                return true;
            }
            return false;
        }

        bool GapHit(SummonEvent e, Origin from) => probeChorus && e.Outcome == PetVariantBook.Id(2) &&
            e.Kind == "summon.hit.stone" && pendingForms[2].Action == from.Action;

        void ObservePulse(SummonEvent e, Origin from)
        {
            if (!probeChorus) return;
            if (from.Skill == Tidehart.Id)
            {
                if (from.Action != hart.Action || e.PetInstanceId != hart.Pet || e.Kind != "summon.hit.tidehart" ||
                    !(e.Outcome == "wave" && e.AttackSequence == 1 && !mainSeen || e.Outcome == "echo" && e.AttackSequence == 2))
                    throw new InvalidOperationException("Tide pulse drift");
                if (e.Outcome == "wave") mainSeen = true;
                else hart = default;
                return;
            }
            for (int p = 0; p < 3; ++p)
            {
                if (e.Outcome != PetVariantBook.Id(p)) continue;
                if (pendingForms[p].Action != from.Action || e.PetInstanceId != from.Pet)
                    throw new InvalidOperationException("Variant hit drift");
                pendingForms[p] = default;
            }
        }

        void FinishChorusFrame()
        {
            if (!probeChorus) return;
            for (int p = 0; p < 3; ++p)
            {
                var from = pendingForms[p];
                if (from.Skill == null) continue;
                var cue = battle.PetCue(p);
                if (from.Pact == battle.Summon.RunId && cue.Active && cue.CommandSequence == from.Command &&
                    cue.PetInstanceId == from.Pet) continue;
                Add(from,"pet","expire","ended_without_hit");
                pendingForms[p] = default;
            }
            if (hart.Skill == null) return;
            var tide = battle.Tide;
            if (hart.Pact == battle.Summon.RunId && hart.Pet == tide.PetInstanceId &&
                hart.Command == tide.CommandSequence && (tide.Waiting || tide.EchoPending)) return;
            if (tide.Phase == "echo") Add(hart,"pet","expire","echo_miss");
            else if (tick-markedAt >= Tidehart.WindowTicks && tide.Phase == "fade") Add(hart,"pet","expire","timeout");
            else Add(hart,"pet","cancel","cleared");
            hart = default;
        }
    }
}
