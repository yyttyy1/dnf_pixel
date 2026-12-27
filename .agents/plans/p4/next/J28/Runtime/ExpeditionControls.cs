using System;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Expedition
{
    // One router per local player. A menu blocks only this player's actions; the host clock
    // and the other player's movement continue on unscaled time, even while reconnecting.
    public sealed class ExpeditionControls
    {
        readonly ExpeditionLink link;
        readonly InputRouter keys;
        readonly Func<CombatCommand, bool, string[], int> encode;
        readonly bool summoner;
        public Action<InputActionId> LocalAction;

        public ExpeditionControls(ExpeditionLink link, InputRouter keys, bool summoner,
            Func<CombatCommand, bool, string[], int> encode)
        {
            this.link = link ?? throw new ArgumentNullException(nameof(link));
            this.keys = keys ?? throw new ArgumentNullException(nameof(keys));
            this.summoner = summoner;
            this.encode = encode ?? throw new ArgumentNullException(nameof(encode));
            keys.ClearUnconsumed();
        }

        // The E2 held mask cannot distinguish no input from opposed directions, a held retry,
        // or a held jump. Check the mapped physical state before unlocking commands as well.
        bool Busy()
        {
            foreach (var action in InputActionCatalog.All)
                if (action.Listed && (keys.IsHeld(action.Id) || keys.IsPressed(action.Id))) return true;
            return false;
        }

        int Read(string[] slots)
        {
            int x = keys.Axis(MoveLeft, MoveRight), y = keys.Axis(MoveUp, MoveDown);
            string Slot(int n) => n < slots.Length && keys.IsPressed(Campaign.Slots[n]) ? slots[n] : null;
            var combat = new CombatCommand(x, y, keys.IsPressed(BasicAttack), keys.IsPressed(Chase),
                keys.IsPressed(Break), keys.IsPressed(Guard), keys.IsPressed(Jump), Slot(0), Slot(1), Slot(2),
                keys.IsPressed(Updraft), keys.IsPressed(Traverse));
            if (summoner) combat = SummonControls.Read(x, y, keys.IsPressed, keys.IsHeld, false, slots: combat);
            return encode(combat, keys.IsHeld(Interact), slots);
        }

        public void Frame(double seconds, bool focused, bool settings, bool fighting, string[] slots)
        {
            if (link.Closed) { keys.ClearUnconsumed(); return; }
            bool active = link.Joined || (link.Host && link.Reconnecting);
            bool sampled = focused && !settings;
            string run = link.RunId;
            if (sampled) keys.Poll();
            bool pause = sampled && keys.IsPressed(Pause);
            bool mute = sampled && keys.IsPressed(Mute);
            bool blocked = !sampled || pause || !active || (link.WaitingRelease && Busy());
            bool allow = !blocked && !link.WaitingRelease;
            bool interact = allow && !fighting && keys.IsPressed(Interact);
            bool retry = allow && !fighting && keys.IsPressed(Retry);
            int bits = allow && fighting ? Read(slots ?? Array.Empty<string>()) : 0;
            keys.ClearUnconsumed();
            link.Advance(seconds, bits, blocked);
            if (link.Closed) return;
            // A guest request processed by Advance can commit the next run even though the
            // local frame was sampled outside combat. Its zero bits are not proof of release.
            if (run != link.RunId && sampled && Busy()) link.Advance(0, 0, true);
            if (pause) LocalAction?.Invoke(Pause);
            if (mute) LocalAction?.Invoke(Mute);
            if (!link.Joined || link.WaitingRelease || link.RunId != run) return;
            // Ask the live local UI for the current map ticket, never cache a request across a cut.
            if (interact) LocalAction?.Invoke(Interact);
            else if (retry) LocalAction?.Invoke(Retry);
        }

        public void Clear() => keys.ClearUnconsumed();

        internal void WorldFrame(double seconds, bool focused, bool settings)
        {
            bool blocked = !focused || settings || (link.WaitingRelease && Busy());
            string run = link.RunId;
            link.Advance(seconds, 0, blocked);
            if (run != link.RunId && focused && !settings && Busy()) link.Advance(0, 0, true);
        }
    }
}
