using System;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.MistCrossing
{
    // The ferry owns InputRouter.Poll/Clear. Buffer short taps over sub-tick frames here.
    internal sealed class MistRooms
    {
        readonly CombatFrameClock clock = new CombatFrameClock();
        readonly HashSet<InputActionId> taps = new HashSet<InputActionId>();
        readonly CombatBuild build;
        readonly CombatConfig config;
        readonly string[] slots;
        readonly bool summoner;
        internal CrewBattle Crew { get; private set; }
        internal PilotBattle Pilot { get; private set; }
        internal BattleSimulation Room => Crew?.Battle ?? Pilot?.Room;
        internal bool Paused { get; private set; }
        int attempt;
        int? tx, ty;
        bool release;

        internal MistRooms(Campaign game)
        {
            build = game.Service.CreateBuild(); config = game.Service.Catalog.Config;
            summoner = game.Summoner;
            slots = game.P.skillLoadout.Snapshot(build);
        }

        internal void Start(MistVoyage v)
        {
            Clear();
            attempt = v.Attempt;
            if (v.Phase == MistPhase.Crew)
                Crew = new CrewBattle(v.Route,summoner,config,build,slots,SummonGear.Attach);
            else if (v.Phase == MistPhase.Pilot)
                Pilot = new PilotBattle(v.Route,v.Signal,summoner,config,build,slots,SummonGear.Attach);
            else throw new InvalidOperationException();
        }

        internal void Clear()
        {
            ResetKeys();
            Crew?.Retreat();
            Crew = null; Pilot = null; Paused = false;
        }

        void ResetKeys()
        {
            Room?.ClearPendingInput();
            taps.Clear(); tx = ty = null; clock.Clear(); release = true;
        }

        internal void Step(MistVoyage v, float ms, Func<InputActionId,bool> pressed,
            Func<InputActionId,bool> held, bool clicked = false, bool back = false)
        {
            if (release && !held(Interact)) release = false;
            if (back || pressed(Pause)) { Paused = !Paused; ResetKeys(); return; }
            if (Paused)
            {
                if (clicked || !release && pressed(Interact)) v.Dispose();
                return;
            }
            int x = (held(MoveRight)?1:0)-(held(MoveLeft)?1:0);
            int y = (held(MoveDown)?1:0)-(held(MoveUp)?1:0);
            foreach (var a in InputActionCatalog.All)
                if (a.Listed && pressed(a.Id) && !(a.Id == Interact && release)) taps.Add(a.Id);
            if (taps.Contains(Traverse) && !tx.HasValue)
            {
                tx = x == 0 && y == 0 && !summoner ? Room.Facing : x; ty = y;
            }
            int ticks = clock.AccumulateMs(ms);
            if (ticks == 0) return;
            bool Down(InputActionId key) => taps.Contains(key);
            string Slot(InputActionId key,int i) => Down(key) && i < slots.Length ? slots[i] : null;
            var first = new CombatCommand(x,y,Down(BasicAttack),Down(Chase),Down(Break),Down(Guard),Down(Jump),
                Slot(SkillSlotF,0),Slot(SkillSlotG,1),Slot(SkillSlotH,2),Down(Updraft),Down(Traverse),tx,ty);
            if (summoner) first = SummonControls.Read(x,y,Down,held,true,tx,ty,first);
            var repeat = new CombatCommand(x,y,held:first.Held);
            bool interact = Down(Interact);
            taps.Clear(); tx = ty = null;
            for (int i=0; i<ticks && v.Fighting; ++i)
            {
                var command = i == 0 ? first : repeat;
                if (Crew != null)
                {
                    Crew.Step(command,i == 0 && interact);
                    if (Crew.Won || Crew.Lost)
                        v.ResolveCrew(attempt,Crew.Route,Crew.Won,Crew.Signal);
                }
                else
                {
                    Pilot.Step(command,i == 0 && interact);
                    if (Pilot.Result != PilotResult.Fighting)
                        v.ResolvePilot(attempt,Pilot.Result == PilotResult.Victory);
                }
            }
        }
    }
}
