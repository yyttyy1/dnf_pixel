using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.Input;

namespace DnfPixel.Input
{
    // The only hardware replacement: edges come from consecutive physical samples, not prebuilt commands.
    internal static class UnityKeyboardAdapter
    {
        static HashSet<InputKey> previous=new(), held=new();
        internal static void Sample(InputKey[] keys) { previous=held; held=new HashSet<InputKey>(keys); }
        internal static bool IsDown(InputKey key) => held.Contains(key) && !previous.Contains(key);
        internal static bool IsHeld(InputKey key) => held.Contains(key);
        internal static InputKey FromKeyCode(object unused) => throw new NotSupportedException();
    }
}

namespace DnfPixel.Adventure
{
    internal static partial class ReplayProbe
    {
        sealed class Fixture
        {
            public string Id, Expect, Enemy="watcher_guard";
            public int Ticks, Sequence, Depth;
            public float X;
            public Dictionary<string,int[]> Held=new();
        }
        sealed class Sample
        {
            public float FrameMs;
            public InputKey[] Keys;
        }
        static Dictionary<string,Sample[]> tapes=new();
        static readonly Dictionary<InputActionId,InputKey> Rebind=new()
        {
            [InputActionId.Guard]=InputKey.J, [InputActionId.Break]=InputKey.K,
            [InputActionId.MoveDown]=InputKey.I, [InputActionId.MoveRight]=InputKey.L
        };
        static readonly JsonSerializerOptions Json = new() { IncludeFields=true,
            Converters={new System.Text.Json.Serialization.JsonStringEnumConverter()} };

        static InputRouter Bind(string id,string mode)
        {
            var store=new InputSettingsStore(id+"-keys.json");
            var input=new InputRouter(store);
            if (mode=="remap" || mode=="restore" || mode=="stale" || mode=="combo")
            {
                foreach(var pair in Rebind) Require(input.Assign(pair.Key,pair.Value).Changed,"cannot remap");
                input=new InputRouter(store);
                foreach(var pair in Rebind) Require(input.Profile.GetKey(pair.Key)==pair.Value,"remap not persistent");
                Require(!input.Assign(InputActionId.Guard,InputKey.K).Changed,"accepted conflict");
                if (mode=="restore")
                {
                    Require(input.RestoreDefaults(),"restore failed");
                    input=new InputRouter(store);
                    foreach(var pair in Rebind) Require(input.Profile.GetKey(pair.Key)==InputActionCatalog.Get(pair.Key).DefaultKey,"restore lost");
                }
            }
            return input;
        }

        static Sample[] Record(Fixture f,string mode,InputRouter keys)
        {
            int stride = mode switch { "low"=>6, "combo"=>12, "half"=>2, _=>1 };
            var result=new List<Sample>();
            for(int t=1; t<=f.Ticks; t+=stride)
            {
                var held=new List<InputKey>();
                foreach(var pair in f.Held)
                {
                    if(t<pair.Value[0] || t>pair.Value[1]) continue;
                    var a=Enum.Parse<InputActionId>(pair.Key);
                    held.Add(mode=="stale" ? InputActionCatalog.Get(a).DefaultKey : keys.Profile.GetKey(a));
                }
                if ((mode=="mute" || mode=="combo") && t==1) held.Add(keys.Profile.GetKey(InputActionId.Mute));
                float dt=CombatFrameClock.TickMs*Math.Min(stride,f.Ticks-t+1);
                if(mode=="split")
                {
                    result.Add(new Sample{FrameMs=dt/2,Keys=held.ToArray()});
                    held.RemoveAll(k=>k==InputKey.S || k==InputKey.D); // edge released before first fixed tick
                    dt/=2;
                }
                result.Add(new Sample{FrameMs=dt,Keys=held.ToArray()});
            }
            return result.ToArray();
        }

        static void Prepare(BattleSimulation b,CombatConfig cfg,Fixture f)
        {
            if(f.X==0) return; // actual chapter room, including its original spawn
            float y=b.Y;
            if(f.Depth!=0)
            {
                // Calibrate using the real fixed-step walker. Only the initial spawn varies by one pixel.
                var walker=new BattleSimulation(cfg,false,b.Build);
                var hold=f.Held["MoveDown"];
                for(int i=hold[0]; i<=hold[1]; i++) walker.Tick(new CombatCommand(depth:1));
                y=walker.Y-f.Depth;
            }
            var def=cfg.Enemy(f.Enemy);
            b.Enemies[0]=new CombatEnemy(def,def.attacks.Select(cfg.EnemyAttack).ToArray(),"fixture-1",f.X,y)
                {AttackSequence=f.Sequence};
        }
    }
}
