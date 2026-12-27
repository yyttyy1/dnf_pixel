using System;

namespace DnfPixel.MistCrossing
{
    // One per visit. Read the completed 120 Hz frame before the next Step clears its flags.
    // Nothing is scheduled ahead: a successful cut or flash must really cancel the attack.
    internal sealed class MistAcoustics
    {
        readonly Action<string,int> queue;
        int attempt, tick;
        bool tested, lit;

        internal MistAcoustics(Action<string,int> queue, bool ferryLamp)
        {
            this.queue = queue;
            lit = ferryLamp;
        }

        void Play(string id, int ms = 0) => queue?.Invoke(id, ms);
        static int Delay(int ticks) => (ticks * 1000 + 119) / 120;
        internal void Silence() => Play("Reset");
        internal void Begin(int next)
        {
            if (next <= attempt) return;
            Silence();
            attempt = next;
            tick = 0;
        }

        bool Fresh(int room, int frame)
        {
            if (room <= 0 || room != attempt || frame <= tick) return false;
            tick = frame;
            return true;
        }

        internal void Map(MistVoyage voyage)
        {
            if (voyage.Exit != Exit.None) return;
            if (!tested && voyage.Phase == MistPhase.Walk && voyage.LampTested)
            {
                tested = true;
                Play(voyage.Signal == Signal.ShortFlash ? "MistFlash" : "MistBeam");
            }
            // P42 enters Complete only after the original seat has the saved receipt.
            if (!lit && voyage.Phase == MistPhase.Complete)
            {
                lit = true;
                Play("MistFerryLamp");
            }
        }

        internal void Crew(int room, CrewBattle b)
        {
            if (!Fresh(room, b.Tick) || b.Cues == CrewCue.None) return;
            bool Has(CrewCue flag) => (b.Cues & flag) != 0;
            if (Has(CrewCue.Loss)) { Play("Defeat"); return; }
            if (Has(CrewCue.Win)) { Play("RoomClear"); return; }
            int until = Delay(CrewBattle.StrikeAt - b.Beat);
            if (Has(CrewCue.Raise)) Play(b.Crab ? "MistHaul" : "MistWings", until);
            if (Has(CrewCue.Lock)) Play(b.Crab ? "MistTaut" : "MistSwoop", until);
            if (Has(CrewCue.Light)) Play("MistWick");
            if (Has(CrewCue.Cut)) { Silence(); Play("MistSnap"); }
            // Miss is also a Strike. A hollow landing replaces the body impact.
            if (Has(CrewCue.Miss)) Play("MistHusk");
            else if (Has(CrewCue.Strike)) Play(b.Crab ? "MistClaw" : "MistPounce");
            if (Has(CrewCue.Hit)) Play("Hurt");
        }

        internal void Pilot(int room, PilotEncounter p)
        {
            if (!Fresh(room, p.Tick) || p.Cues == PilotCue.None) return;
            bool Has(PilotCue flag) => (p.Cues & flag) != 0;
            if (Has(PilotCue.Defeat)) { Play("Defeat"); return; }
            if (Has(PilotCue.Victory)) { Play("RoomClear"); return; }
            if (Has(PilotCue.Change)) { Silence(); Play("MistTurn"); return; }
            if (Has(PilotCue.Tilt)) Play("MistOar", Delay(PilotEncounter.OutAt));
            if (Has(PilotCue.Flash)) { Silence(); Play("MistFlash"); }
            else if (Has(PilotCue.Lock)) Play("MistPin", Delay(PilotEncounter.OutAt - p.Age));
            if (Has(PilotCue.Light)) Play("MistBeam");
            if (Has(PilotCue.Spent)) Play("MistSpent");
            if (Has(PilotCue.WaveOut)) Play(p.Phase == 1 ? "MistSwell" : "MistBreak");
            if (Has(PilotCue.Reveal)) Play("MistGap", Delay(PilotEncounter.BackAt - p.Age));
            if (Has(PilotCue.WaveBack)) Play("MistRecede");
            if (Has(PilotCue.Hit)) Play("Hurt");
            if (Has(PilotCue.Open)) Play("MistLoose");
        }
    }
}
