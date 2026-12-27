using System;
using DnfPixel.Combat;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed class CampaignControls
    {
        readonly Campaign game;
        readonly InputRouter keys;
        readonly CombatFrameClock clock = new CombatFrameClock();
        int? traverseX, traverseY;
        internal Action ToggleSound;
        internal bool Paused { get; private set; }
        internal CampaignControls(Campaign game, InputRouter keys) { this.game = game; this.keys = keys; }

        internal WorldDriver OpenWorld(byte[] broken, byte[] repaired) =>
            new WorldDriver(game, this, keys, broken, repaired);

        internal void Flush()
        {
            clock.Clear();
            traverseX = traverseY = null;
            keys.ClearUnconsumed();
            game.Battle?.ClearPendingInput();
            game.Trial.ClearPendingInput();
        }

        internal void SetPaused(bool value) { Paused = value; Flush(); }

        internal void Frame(float elapsedMs)
        {
            keys.Poll();
            if (keys.IsPressed(Mute)) { keys.Consume(Mute); ToggleSound?.Invoke(); }
            if (keys.IsPressed(Pause)) { SetPaused(!Paused); return; }
            if (Paused) { keys.ClearUnconsumed(); return; }
            if (game.Practice != null && keys.IsPressed(Interact)) { game.Confirm(); Flush(); return; }
            if ((game.Defeated || game.Practice?.Done == true) && keys.IsPressed(Retry)) { game.Retry(); Flush(); return; }
            if (!game.Running)
            {
                if (!game.InRoom && !game.Pending && game.Options.Count > 0)
                {
                    int count = game.Options.Count;
                    if (keys.IsPressed(MoveUp)) game.Selected = (game.Selected + count - 1) % count;
                    if (keys.IsPressed(MoveDown)) game.Selected = (game.Selected + 1) % count;
                    if (keys.IsPressed(MoveLeft)) game.Selected = Math.Max(0, game.Selected - 1);
                    if (keys.IsPressed(MoveRight)) game.Selected = Math.Min(count - 1, game.Selected + 1);
                    if (keys.IsPressed(QuickSave)) game.ResultSound(game.Service.SaveNow(out game.Message),"Saved");
                }
                if (keys.IsPressed(Interact)) { game.Confirm(); Flush(); }
                else keys.ClearUnconsumed();
                return;
            }
            int ticks = clock.AccumulateMs(elapsedMs);
            int x = keys.Axis(MoveLeft, MoveRight), y = keys.Axis(MoveUp, MoveDown);
            // Keep the direction of the first short tap separate from current walking axes.
            if (ticks == 0)
            {
                if (keys.IsPressed(Traverse) && !traverseX.HasValue && game.Practice == null &&
                    (game.Battle != null || game.InTrial && game.Summoner))
                {
                    traverseX = x == 0 && y == 0 && !game.Summoner ? game.Battle.Facing : x;
                    traverseY = y;
                }
                return;
            }
            bool interact = keys.IsPressed(Interact);
            bool rang = game.ClockFight && interact && game.First.UseBell();
            if (game.Summoner && game.Practice == null)
            {
                var first = game.Command(x, y, keys.IsPressed, keys.IsHeld, rang, traverseX, traverseY);
                var repeat = new CombatCommand(x, y, held: first.Held);
                traverseX = traverseY = null;
                keys.ClearUnconsumed();
                for (int i = 0; i < ticks && game.Running; ++i) game.Tick(i == 0 ? first : repeat);
                return;
            }
            var command = game.Command(x, y, keys.IsPressed);
            if (game.Battle != null && game.Practice == null && (keys.IsPressed(Updraft) || keys.IsPressed(Traverse)))
                command = new CombatCommand(x, y, command.BasicAttack, command.Chase, command.Break, command.Guard,
                    command.Jump, command.EquippedSkillId, command.SecondSkillId, command.ThirdSkillId,
                    keys.IsPressed(Updraft), keys.IsPressed(Traverse), traverseX, traverseY);
            traverseX = traverseY = null;
            keys.ClearUnconsumed();
            for (int i = 0; i < ticks && game.Running; ++i)
                game.Tick(i == 0 ? command : new CombatCommand(x, y));
        }
    }
}
