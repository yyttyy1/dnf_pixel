using System;
using DnfPixel.Combat;
using DnfPixel.Input;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.LanternWalk
{
    internal enum LanternSave { Unavailable, Retry, Saved }

    // Fixed-tick input adapter shared with the headless replay. The ferry already polls keys.
    internal sealed class LanternRun
    {
        readonly CombatConfig config;
        readonly CombatFrameClock clock = new CombatFrameClock();
        readonly ActionInputBuffer edges = new ActionInputBuffer();
        static readonly InputActionId[] Actions = { BasicAttack, Chase, Break, Guard, Jump, Interact, InputActionId.Retry };
        internal readonly LanternRoute Route;
        internal readonly bool Summoner;
        internal readonly string RunId = Guid.NewGuid().ToString("N");
        internal LanternDuel Duel { get; private set; }
        internal int Age { get; private set; }
        internal bool Moving { get; private set; }
        internal int X => Duel?.X ?? Route.X;
        internal int Y => Duel?.Y ?? Route.Y;
        internal int Facing => Duel?.Facing ?? Route.Facing;
        internal bool Pending { get; private set; }
        internal Action<LanternRoute,LanternDuel,LanternBeat> Cue;
        internal Func<LanternEnding,LanternSave> Commit;

        internal LanternRun(LanternOrder order, bool summoner, CombatConfig config)
        {
            this.config = config ?? throw new ArgumentNullException(nameof(config));
            Summoner = summoner;
            Route = new LanternRoute(order);
        }

        internal void Frame(float ms, int x, int y, Func<InputActionId,bool> pressed, bool held)
        {
            if (Route.Left) return;
            if (pressed(Pause))
            {
                if (!Pending) Route.Abort();
                edges.Clear();
                return;
            }
            foreach (var action in Actions) if (pressed(action)) edges.Press(action);
            int ticks = clock.AccumulateMs(ms);
            while (ticks-- > 0 && !Route.Left)
            {
                int oldX = X, oldY = Y;
                var beat = LanternBeat.None;
                Age++;
                bool interact = edges.IsPressed(Interact);
                switch (Route.Stage)
                {
                    case LanternStage.Leading:
                        Route.Step(x,y,interact,held);
                        if (Route.InCombat) Duel = new LanternDuel(Route.Aid,Summoner,Route.X,Route.Y,config);
                        break;
                    case LanternStage.Defending:
                        var command = new CombatCommand(x, y, edges.IsPressed(BasicAttack), edges.IsPressed(Chase),
                            edges.IsPressed(Break), edges.IsPressed(Guard), edges.IsPressed(Jump), ward: Summoner && interact);
                        beat = Duel.Step(command);
                        if (!Route.Resolve(Route.Attempt,Duel.Tick,beat) || Duel.Ending != Route.Ending)
                            throw new InvalidOperationException("巡灯街交战时序不一致");
                        break;
                    case LanternStage.Defeated:
                        if (edges.IsPressed(InputActionId.Retry) && Route.Retry()) { Duel = null; Age = 0; }
                        break;
                    case LanternStage.Raising:
                        Route.Raise(interact,held,Save);
                        break;
                }
                edges.Clear();
                Moving = oldX != X || oldY != Y;
                Cue?.Invoke(Route,Duel,beat);
            }
        }

        bool Save(LanternEnding ending)
        {
            var result = Commit?.Invoke(ending) ?? LanternSave.Unavailable;
            Pending = result == LanternSave.Retry;
            return result == LanternSave.Saved;
        }

        internal string Hint(Func<InputActionId,string> key)
        {
            if (Route.Stage == LanternStage.Defeated) return $"{key(InputActionId.Retry)} 重新引车 · 两座灯台一同重置";
            if (Route.Stage == LanternStage.Raising)
            {
                string end = Route.Ending == LanternEnding.Guarded ? "双灯长明" :
                    Route.Ending == LanternEnding.Reclaimed ? "追影夺火" : "掀罩取火";
                return $"{end}　{key(Interact)} 举灯返镇";
            }
            if (Route.InCombat) return Duel.Hint;
            string name = Route.TargetX == LanternRoute.CopperX ? "铜叶台" : "纸鸢台";
            if (Route.CanLight) return $"{key(Interact)} 点亮{name}" + (Route.Aid == LanternAid.None ? "，再引车去另一台" : "，准备守灯");
            if (Route.Docked) return $"灯车已停 · 走近{name}再按 {key(Interact)} 点灯";
            if (!Route.AtCart) return "灯车停下了 · 先回到车旁再引路";
            return $"沿铜轨向{(Route.TargetX < Route.CartX ? "左" : "右")}走，带车到{name} · 停靠后按 {key(Interact)} 点灯";
        }
    }
}
