using System;
using System.IO;
using System.Text.Json;
using System.Collections.Generic;
using System.Globalization;
using DnfPixel.Combat;
using DnfPixel.MistCrossing;
using DnfPixel.Progression;

static class Check
{
    const string Arc="summoner_return_arc", Wall="summoner_step_wall", Lift="swordsman_star_lift", Far="swordsman_far_arc";
    static readonly CombatConfig Config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
        new JsonSerializerOptions{IncludeFields=true});
    static readonly bool New=File.Exists("new");
    static readonly List<string> Matrix=new List<string>{"job,route,new,counter,ticks,hp,mp,cut,lure,skills,signal"};
    static void Need(bool ok,string why){ if (!ok) throw new InvalidOperationException(why); }
    static void Press(MistVoyage v){ v.Input(false,false); v.Input(true,true); }
    static CrewBattle Enter(Route r,bool sum,bool fresh=false)
    {
        var ids = fresh ? (sum ? new[]{Arc,Wall} : new[]{Lift,Far}) : Array.Empty<string>();
        var learned = new List<string>(ids){sum ? "summoner_basic" : "swordsman_basic_attack"};
        var build=new CombatBuild(learned.ToArray()){maxHp=342,attackScale=6,damageReductionPercent=27};
        var room=new CrewBattle(r,sum,Config,build,ids,SummonGear.Attach);
        Need(room.Battle.MaxHp==100 && room.Battle.AttackScale==1 && build.maxHp==342 && build.attackScale==6,"build leaked");
        return room;
    }

    static void RouteTest(Route r,bool sum,bool fresh,bool counter)
    {
        bool crab=r==Route.Cable;
        string name=$"{(sum?"summoner":"swordsman")},{r},{fresh},{counter}";
        using var v=new MistVoyage(File.ReadAllBytes("mist-west.bytes"),File.ReadAllBytes("mist-east.bytes"),true);
        int dx=crab?-176:176;
        v.Move(dx,0); v.Move(0,-56); Press(v); Press(v);
        Need(v.Route==r && v.Phase==MistPhase.Crew,"not admitted");
        int old=v.Attempt;
        var idle=Enter(r,sum,fresh);
        while (!idle.Finished && idle.Tick<2000) idle.Step(default);
        Need(idle.Lost && idle.Tick==1320 && idle.Signal==Signal.None && idle.Foe.Health==idle.Foe.MaxHealth,"idle");
        Need(v.ResolveCrew(old,r,idle.Won,idle.Signal),"loss"); Press(v);
        Need(v.Attempt!=old && !v.ResolveCrew(old,r,true,crab?Signal.ShortFlash:Signal.LongLight),"stale retry");
        var room=Enter(r,sum,fresh);
        int cut=0,lure=0,skills=0;
        var trace=new List<string>{"tick,beat,x,y,foeX,foeY,hp,foeHp,mp,lamp,aimX,aimY,warning,locked,exposed,pose,cues,moveX,moveY,basic,slot,interact"};
        var battle=room.Battle;
        for(int t=1; t<7500 && !room.Finished; ++t)
        {
            int b=(t-1)%360+1;
            int x=crab && t<18?1:0;
            int y=crab && counter ? 0 : b>=199 && b<=227 ? 1 : b>=241 && b<=269 ? -1 : 0;
            bool interact=!crab && counter && b==80;
            bool basic=crab && counter ? b==151 || b==232 || b==312 : b==278 || b==354;
            string slot=null;
            if (fresh && t<=360)
            {
                if (sum) slot=b==3 || b==30 ? Arc : b==42 ? Wall : null;
                else slot=b==20 ? Far : b==150 && crab && counter || b==275 && (!crab || !counter) ? Lift : null;
            }
            var command=new CombatCommand(x,y,basic,chase:fresh && sum && t==1,
                guard:fresh && sum && t==1,equippedSkillId:slot);
            room.Step(command,interact,e=>{
                if (e.Type==CombatEventType.Hit && (e.Detail==Far || e.Detail==Lift ||
                    e.Detail=="summon.hit.ember" || e.Detail=="summon.hit.stone")) ++skills;
            });
            if ((room.Cues&CrewCue.Cut)!=0) ++cut;
            if ((room.Cues&CrewCue.Miss)!=0) ++lure;
            trace.Add($"{t},{b},{battle.X:F2},{battle.Y:F2},{room.Foe.X:F2},{room.Foe.Y:F2},{battle.Hp},{room.Foe.Health},{battle.Mp},{room.Lamp},{room.AimX:F2},{room.AimY:F2},{room.Warning},{room.Locked},{room.Exposed},{room.Pose},{(int)room.Cues},{x},{y},{basic},{slot},{interact}");
            Need(room.Pose>=0 && room.Pose<48,"pose");
            if (!room.Won) Need(room.Signal==Signal.None,"early signal");
        }
        File.WriteAllLines(name+".csv",trace);
        string row=$"{name},{room.Tick},{battle.Hp},{battle.Mp},{cut},{lure},{skills},{room.Signal}";
        Console.WriteLine(row); Matrix.Add(row);
        Need(room.Won && battle.Hp==100 && (counter ? (crab?cut:lure)>0 : cut+lure==0),row);
        Need(!fresh || skills>0,"no skill hit");
        Need(!v.ResolveCrew(v.Attempt,r,true,crab?Signal.LongLight:Signal.ShortFlash),"wrong signal");
        Need(v.ResolveCrew(v.Attempt,room.Route,room.Won,room.Signal),"map reject");
        int end=room.Tick; room.Step(default,true);
        Need(room.Tick==end && !room.Retreat() && !v.ResolveCrew(v.Attempt,r,true,room.Signal),"repeat win");
        v.Move(0,-48); v.Move(-dx,0); Press(v);
        Need(v.LampTested && v.Signal==room.Signal,"test lamp");
        v.Dispose(); Need(v.Signal==Signal.None && v.Route==Route.None,"signal persisted");
    }

    static void Bounds(bool sum)
    {
        var lamp=Enter(Route.Reed,sum);
        for(int t=1;t<=240;t++)
        {
            lamp.Step(new CombatCommand(t<=92?1:0,chase:sum && t==1),t==40 || t==143 || t==145);
            if(t<143) Need(lamp.Lamp==0,"partner or away lamp");
            if(t>=144) Need(lamp.AimX==CrewBattle.East,"east lock");
        }
        Need(!lamp.Exposed && lamp.Battle.Hp==74 && (lamp.Cues&CrewCue.Hit)!=0,"did not dodge");
        var swap=Enter(Route.Reed,sum);
        for(int t=1;t<=148;t++)
        {
            swap.Step(new CombatCommand(horizontal:t<=92?1:0),t==1 || t==144);
            if(t==1) Need(swap.Lamp==CrewBattle.West,"west light");
        }
        Need(swap.AimX==CrewBattle.East && swap.Lamp==CrewBattle.East,"last lamp before lock");
        var late=Enter(Route.Reed,sum);
        for(int t=1;t<=150;t++)late.Step(default,t==145);
        Need(late.Lamp==0,"late lamp");
        var held=Enter(Route.Reed,sum);
        for(int t=1;t<=400;t++) held.Step(default,true);
        Need(held.Lamp==0,"held relit lamp");
        foreach(Route route in new[]{Route.Cable,Route.Reed})
        {
            var quit=Enter(route,sum);
            for (int i=1;i<=168;i++) quit.Step(default,i==10);
            Need(quit.Retreat() && quit.Knot==null && quit.Lamp==0 && quit.Signal==Signal.None,"retreat cleanup");
            quit.Step(default); Need(quit.Tick==168 && !quit.Won && !quit.Lost,"retreat advanced");
            foreach (int n in new[]{0,1})
            {
                int move=(route==Route.Cable?16:22)+n;
                var edge=Enter(route,sum);
                for(int i=1;i<=241;i++) edge.Step(new CombatCommand(depth:i>240-move && i<=240?1:0));
                Need(edge.Battle.Hp==(n==0?74:100),$"edge {move}");
            }
        }
        if (sum)
        {
            foreach(int t in new[]{144,145,240,241})
            {
                var c=Enter(Route.Cable,true);
                for(int i=1;i<=241;i++) c.Step(new CombatCommand(basicAttack:i==t));
                Need(c.Exposed==(t==145 || t==240),"cut boundary "+t);
            }
        }
        if (New)
        {
            foreach(string id in sum ? new[]{Arc,Wall}:new[]{Lift,Far})
            {
                var c=Enter(Route.Cable,sum,true);
                for(int t=1;t<=240;t++)
                    c.Step(new CombatCommand(chase:sum && t==1,guard:sum && t==1,equippedSkillId:t==145?id:null));
                Need(c.Exposed && c.Knot==null && c.Battle.Hp==100 && c.Battle.GetSkillCooldownMs(id)>0,"new cut: "+id);
            }
        }
    }

    public static void Main()
    {
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        foreach(bool sum in new[]{false,true})
        {
            Bounds(sum);
            foreach(var r in new[]{Route.Cable,Route.Reed})
            foreach(bool fresh in New?new[]{false,true}:new[]{false})
            foreach(bool counter in new[]{false,true}) RouteTest(r,sum,fresh,counter);
        }
        File.WriteAllLines("matrix.csv",Matrix);
        Console.WriteLine("PASS crew "+(Matrix.Count-1));
    }
}
