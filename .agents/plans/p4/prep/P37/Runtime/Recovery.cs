using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Text.Json.Nodes;
using DnfPixel.Adventure;
using DnfPixel.Progression;
using DnfPixel.World;
using static System.IO.Path;

namespace P37
{
    internal sealed partial class Journey
    {
        string Scratch(string id) => Combine("work",route,id,"save.json");
        static string Copy(string file,string next) => Write(next,File.ReadAllText(file));
        static void Rejected<T>(Action test) where T:Exception
        {
            try { test(); } catch(T) { return; }
            throw new InvalidDataException("expected "+typeof(T).Name);
        }
        void Result(string id,int chapter,string kind,Campaign g,int ticks=0,string detail="")
        {
            string before=FileAt(id,"before"), after=FileAt(id,"after");
            var old=SaveEnvelope.Decode(File.ReadAllText(before),out int v,out _);
            var target=Read(after);
            Need(Export(g.P)==File.ReadAllText(after) && g.Objective==target.Objective && g.Walking && !g.Pending,
                "control mismatch: "+route+"/"+id);
            log.WriteLine(JsonSerializer.Serialize(new {route,chapter,kind,id,ticks,detail,version=v,
                from=old.level,level=g.P.level,fromXP=XP(old),xp=XP(g.P),claims=g.P.claimedRewards.Count,
                added=string.Join("|",g.P.claimedRewards.Except(old.claimedRewards)),objective=g.Objective}));
        }

        void Recover(string id,int chapter,string kind,int ticks)
        {
            string f=Copy(FileAt(id,"before"),Scratch(id));
            var g=Read(f);
            string goal=g.Objective, disk=Disk(f), state=State(g);
            bool victory=kind=="victory" || kind=="backfill";
            bool pending=victory || chapter>1; // C1 deliveries are re-offered immediately.
            using(Block(f))
            {
                Need(Step(g,kind=="backfill")==ticks && g.Pending==pending,"wrong lock boundary: "+id);
                if(pending) { g.Confirm(); g.Leave(); }
                else Step(g,false);
                Need(g.Pending==pending && Disk(f)==disk && State(g)==state,"lock leaked: "+id);
                var restart=Read(f);
                Need(restart.Walking && !restart.Pending && restart.Objective==goal && State(restart)==state,
                    "unregistered win made durable: "+id);
            }
            if(pending) g.Confirm(); else Step(g,false);
            Need(!g.Pending && (!victory || g.Cleared),"retry failed: "+id);
            string committed=Disk(f);
            if(victory) g.Confirm();
            Need(g.Walking && committed==Disk(f) && Bytes(f+".bak")==Bytes(FileAt(id,"before")),"second commit: "+id);
            var after=Read(f);
            Need(State(g)==State(after) && after.P.processedRequestIds.Count==Read(FileAt(id,"before")).P.processedRequestIds.Count+1,
                "expected a single request: "+id);
            Result(id,chapter,kind,after,ticks,goal);
        }

        void Backfill(Campaign end)
        {
            // The survey paid XP but never pretended to beat the two skipped rooms.
            var g=Read(Copy(FileAt("C1-survey","after"),Scratch("patrol")));
            foreach(var n in new[]{2,3})
            {
                string id="C1-backfill"+n, key="clear:C1-0"+n;
                Need(!end.P.world.worldFlags.Contains(key) && g.PatrolOffer>=0 &&
                    g.Options[g.PatrolOffer].name.StartsWith("C1-0"+n+" "),"backfill order");
                Write(FileAt(id,"before"),Export(g.P));
                var p=g.P;
                int ticks=Step(g,true);
                Need(g.Walking && g.P.world.worldFlags.Contains(key) && XP(g.P)==XP(p) &&
                    g.P.claimedRewards.SequenceEqual(p.claimedRewards) && g.P.encounterCounter==p.encounterCounter+1 &&
                    g.P.inventory.Count+g.P.materials.Sum(m=>m.quantity)>p.inventory.Count+p.materials.Sum(m=>m.quantity),
                    "backfill repeated XP or lost loot");
                Write(FileAt(id,"after"),Export(g.P));
                Recover(id,1,"backfill",ticks);
            }
            Need(g.PatrolOffer<0,"third backfill offered");
        }

        void Echo(string story)
        {
            const string id="C4-echo";
            string clean=Copy(FileAt("C4-delivery","after"),Scratch("echo-clean"));
            var g=Read(clean);
            Need(Export(Read(story).P)==Export(g.P) && g.PinEcho(EchoPattern.All[0].Item) && g.EnterEcho(0),"echo gate");
            var pilot=new EchoPilot();
            int tick=0;
            while(g.Running && tick<30000) g.Tick(pilot.Read(g,tick++));
            var r=g.Echo.Victory;
            Need(r!=null && g.Cleared && r.Number==1 && g.P.echo.Pieces==1,"echo clear");
            g.Confirm();
            string before=Copy(clean+".bak",FileAt(id,"before")); // real intermediate write
            Copy(clean,FileAt(id,"after"));
            string file=Copy(before,Scratch(id));
            var replay=Read(file);
            string old=State(replay), pair=Disk(file);
            Need(replay.EchoPending && !replay.InRoom && !replay.EnterEcho(0) && !replay.PinEcho("") &&
                replay.P.echo.Pending.Seed==r.Seed && replay.P.echo.Pending.Target==r.Target,"receipt not retained");
            using(Block(file))
            {
                replay.Confirm(); replay.Leave(); replay.Confirm();
                Need(replay.Pending && State(replay)==old && Disk(file)==pair,"locked echo paid");
            }
            replay=Read(file);
            replay.Confirm();
            pair=Disk(file);
            Need(State(replay)==State(g) && !replay.Service.TryCommitAtomic(p=>p.echo.Record(r),out _) &&
                !replay.Service.TryCommitAtomic(p=>p.echo.Grant(r.Number),out _) && pair==Disk(file),"echo duplicate");
            Result(id,4,"echo",Read(file),tick,"registered:"+r.Node);
        }
    }
}
