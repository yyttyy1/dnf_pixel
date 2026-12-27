using System;
using System.IO;
using System.Linq;
using System.Globalization;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using DnfPixel.Input;
using DnfPixel.Combat;
using DnfPixel.Adventure;
using DnfPixel.Progression;
using DnfPixel.SummonTactics;
using static DnfPixel.Input.InputActionId;

internal sealed partial class Accounts
{
    static StreamWriter results, hits, edges, ticks;
    static readonly RangeMode[] Modes = { RangeMode.Relay, RangeMode.Cross, RangeMode.Escort };
    static void Main()
    {
        CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),Fields);
        foreach (var reward in config.firstClears) reward.optionalPool = 0;
        string original = Json(config);
        full = true;
        using (rows = new StreamWriter("ledger.jsonl"))
        using (hits = new StreamWriter("hits.csv"))
        using (edges = new StreamWriter("edges.csv"))
        using (ticks = new StreamWriter("ticks.sha256"))
        using (results = new StreamWriter("matrix.csv"))
        {
            results.WriteLine("job,build,layout,mode,seed,ticks,passed,qualified,damage,spent,recovered,mp,ownerLoss,escortLoss,blocks,idle,commands,hits,petKills,firstHit,lastHit,transfer,firstFar,shiftHits,maxCdF,maxCdG,maxCdH");
            hits.WriteLine("case,tick,target,source,amount,killed,command,pet,attack,outcome");
            edges.WriteLine("case,tick,x,y,action");
            foreach (string job in new[] {"swordsman","summoner"})
                foreach (var plan in FixedOutfit.Plans)
                {
                    var seat = new Accounts(job,"standard",plan.Id,Path.GetFullPath(job+"-"+plan.Id+".json"));
                    seat.Story(); seat.Workshop();
                    foreach (bool swap in new[]{false,true})
                    {
                        seat.Equip(swap);
                        foreach (var mode in Modes) seat.Run(mode,swap);
                    }
                    seat.Special();
                }
        }
        Need(original == Json(config), "shared catalog mutated");
        Console.WriteLine("PASS seed 103, level 50, forge +3: 36 runs + 36 exact retries; 108 negatives (none, one edge, stopped after tick 780)");
        Console.WriteLine("PASS 6 seats: escort lane boundaries, abort and slot unlock; summon focus loss; wall interception in each swap Escort");
    }

    void Equip(bool swap)
    {
        string[] ids = game.Summoner ? new[]{swap ? OrderState.Arc : "summoner_drive", "summoner_recall",
            swap ? OrderState.Wall : "summoner_feather"} : new[]{swap ? SwordForms.Lift : "swordsman_whirlwind",
            "swordsman_parry",swap ? SwordForms.Arc : "swordsman_skyfall"};
        for (int i=0; i<3; i++)
        {
            var key = Campaign.Slots[i];
            var prior = P.skillLoadout.Resolve(key, S.CreateBuild());
            if (prior != ids[i]) Need(game.SetSkill(key,prior,ids[i]),game.Message);
        }
        Reload();
        Need(P.skillLoadout.Snapshot(S.CreateBuild()).SequenceEqual(ids),"snapshot lost");
    }

    void Enter(RangeMode mode)
    {
        Need(game.OpenSite("dojo") && game.SiteMenu && game.SiteCount <= 5,"dojo");
        game.PickSiteRow(0);
        Need(game.SiteTab==3 && !game.InRoom, "loadout entry lost");
        game.CloseSite();
        Need(game.OpenSite("dojo"),"reopen");
        game.PickSiteRow(game.SiteCount-1);
        Need(game.SiteCount==4, "ranges not available");
        game.PickSiteRow((int)mode);
        Need(game.Range?.Mode == mode && game.Running && S.ActiveAdventures == 1,"admission");
        Need(S.CreateBuild().attackScale > 1 && game.Battle.AttackScale == 1 && game.Battle.MaxMp == 100, "normalization");
        Need(!S.TrySetSkill(SkillSlotF,game.Range.Slot(0),null,out _), "service unlocked in range");
    }

    readonly struct Edge
    {
        public readonly int X,Y;
        public readonly InputActionId Action;
        public Edge(int x=0,int y=0,InputActionId id=InputActionId.None) { X=x; Y=y; Action=id; }
        public CombatCommand Resolve(Campaign g)
        {
            var key=Action;
            return g.Command(X,Y,k=>k==key,k=>k==key);
        }
    }

    // Generates a tape of button edges in the test executable only. The second pass replays
    // exactly these buttons without reading any state to choose the next move.
    Edge Input(bool swap)
    {
        var r=game.Range;
        var b=r.Arena;
        int t=r.Time+1;
        var target = r.Near.IsAlive ? r.Near : r.Far;
        float dx=target.X-b.X, dy=target.Y-b.Y;
        int x = dx > 65 || dx < 0 || b.Facing < 0 ? Math.Sign(dx) : 0;
        int y = Math.Abs(dy) > 3 ? Math.Sign(dy) : 0;
        bool close = dx > 0 && dx < 90 && Math.Abs(dy) < 28;
        bool ready(int i) => b.GetSkillAvailability(r.Slot(i))==SkillAvailability.Ready;
        if (game.Summoner)
        {
            var s = b.Summon;
            if (t == 1) return new Edge(id:Chase);
            if (t == 3) return new Edge(id:swap ? Guard : Break);
            if (swap && r.Mode==RangeMode.Cross && t==5) return new Edge(id:SkillSlotF);
            if (swap && r.Mode==RangeMode.Cross && t<=53)
                return new Edge(0,Math.Sign(r.Lane-500),t==53 ? SkillSlotF : InputActionId.None);
            if (r.VolleyIn == 12 && s.Orders.WallTicks==0 && s.WardCooldown==0) return new Edge(0,y,Interact);
            if (t%6==0)
            {
                if (swap && s.Orders.ReturnTicks>0) return new Edge(x,y,SkillSlotF);
                if (ready(2) && (swap ? (r.Mode==RangeMode.Escort ? r.VolleyIn==49 : close) : !r.Near.IsAlive))
                    return new Edge(x,y,SkillSlotH);
                if (ready(0) && Math.Abs(dy)<25 && dx<=190 && (!swap || r.Mode!=RangeMode.Escort || t>160))
                    return new Edge(x,y,SkillSlotF);
                if (close && swap && s.StoneCooldown==0 && t>80) return new Edge(x,y,Guard);
                if (dx > 150 && dx < 310 && Math.Abs(dy)<48 && s.FoxCooldown==0 && b.Mp>=20)
                    return new Edge(x,y,Chase);
                if (dx>0 && dx<136 && Math.Abs(dy)<29 && s.Hand==0) return new Edge(x,y,BasicAttack);
            }
            return new Edge(x,y);
        }
        if (r.Warning && r.VolleyIn <= 95 && b.GuardCooldownMs < 550)
            return new Edge(x,y,r.VolleyIn == 10 ? Guard : InputActionId.None);
        if (b.Action==CombatAction.None && !b.IsJumping && b.HurtMs==0 && t%4==0 && Math.Abs(dy)<8 && dx>0)
        {
            if (ready(1) && close) return new Edge(x,y,SkillSlotG);
            if (close && b.EmpoweredBreakReady && b.BreakCooldownMs==0 && b.Mp>=25)
                return new Edge(x,y,Break);
            if (ready(2) && dx>=55 && dx<=(swap?185:174)) return new Edge(x,y,SkillSlotH);
            if (ready(0) && close) return new Edge(x,y,SkillSlotF);
            if (close) return new Edge(x,y,BasicAttack);
        }
        return new Edge(x,y);
    }

    void Run(RangeMode mode,bool swap)
    {
        string before=State;
        string layout=swap ? "swap" : "old";
        string name=job+"-"+plan+"-"+layout+"-"+mode;
        Enter(mode);
        var tape = new List<Edge>();
        string Trace(bool replay)
        {
            var r=game.Range;
            var b=r.Arena;
            var text=new StringBuilder();
            int[] max=new int[3];
            int count=0, warnings=0, walls=0;
            b.OrderSignal += e=>{ if(e.Phase=="block") walls++; };
            float total=0;
            long run=b.Summon?.RunId??0;
            r.Contact += h=>{
                count++; total+=h.Amount;
                Need(h.Run==run && h.Amount>0 && (!game.Summoner || h.Command>0),"invalid owner");
                if (game.Summoner && h.Source!="summon.hit.basic") Need(h.Pet>0 && h.Attack>0,"pet lost");
                string line=$"{name},{h.Tick},{h.Target},{h.Source},{h.Amount},{h.Killed},{h.Command},{h.Pet},{h.Attack},{h.Outcome}";
                if (!replay) hits.WriteLine(line);
                text.AppendLine(line);
            };
            r.Signal += e=>{
                text.AppendLine($"signal,{e.Tick},{e.Kind},{e.Target},{e.X},{e.Y},{e.Amount}");
                if(e.Kind=="warning") warnings++;
            };
            Edge last=default;
            while (game.Running)
            {
                int t=r.Time;
                Need(t<1200, "timeout");
                var edge = replay ? tape[t] : Input(swap);
                if (!replay)
                {
                    tape.Add(edge);
                    if (t==0 || last.X!=edge.X || last.Y!=edge.Y || edge.Action!=InputActionId.None)
                        edges.WriteLine($"{name},{t+1},{edge.X},{edge.Y},{edge.Action}");
                    last=edge;
                }
                game.Tick(edge.Resolve(game));
                for(int i=0;i<3;i++) max[i]=Math.Max(max[i],r.Cooldown(i));
                text.AppendLine($"{r.Time},{b.X},{b.Y},{b.Facing},{b.Action},{b.Hp},{b.Mp},{r.Spent},{r.Recovered},{r.Commands},{r.Hits},{r.IdleTicks},{r.Cooldown(0)},{r.Cooldown(1)},{r.Cooldown(2)},{r.Near.X},{r.Near.Y},{r.Near.Health},{r.Far.X},{r.Far.Y},{r.Far.Health},{r.EscortLoss}");
            }
            Need(r.Hits==count && Math.Abs(total-r.Damage)<.01f,"aggregate overkill: "+name);
            Need(Math.Abs(b.MaxMp-r.Spent+r.Recovered-b.Mp)<.01f && r.Recovered>=0,"resource loss");
            Need(warnings==(mode==RangeMode.Escort?4:0),"warning");
            if(game.Summoner && swap && mode==RangeMode.Escort) Need(walls>0,"no wall block");
            if (!replay) File.WriteAllText(name+".csv",text.ToString());
            Need(game.Cleared && r.Passed && r.Time==1200 && r.FirstFar>0 && (mode!=RangeMode.Cross || r.ShiftHits>0),
                $"{name} {r.Time} fail: {r.Damage} near={r.Near.Health}, far={r.FarDamage}, shifts={r.ShiftHits}, lamp={r.EscortLoss}, HP={b.Hp}");
            Need(max[0]>0,"unused first slot "+name);
            if (!replay)
            {
                results.WriteLine($"{job},{plan},{layout},{mode},{r.Seed},{r.Time},{r.Passed},{r.QualifiedAt},{r.Damage},{r.Spent},{r.Recovered},{b.Mp},{r.OwnerLoss},{r.EscortLoss},{r.Blocked},{r.IdleTicks},{r.Commands},{r.Hits},{r.PetKills},{r.FirstHit},{r.LastHit},{r.Transfer},{r.FirstFar},{r.ShiftHits},{max[0]},{max[1]},{max[2]}");
            }
            return Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(text.ToString()))).ToLowerInvariant();
        }
        string hash=Trace(false);
        ticks.WriteLine($"{hash}  {name}.csv");
        game.Retry();
        Need(hash==Trace(true),"replay drift: "+name);
        game.Retry();
        foreach(var edge in tape.Take(780)) game.Tick(edge.Resolve(game));
        for(int i=0;i<420;i++) game.Tick(default);
        Need(game.Range.LastHit<=900 && game.Defeated,"stopped after early qualification");
        game.Retry();
        for(int i=0;i<1200;i++) game.Tick(default);
        Need(game.Defeated && !game.Range.Passed && game.Range.Damage==0 && game.Range.Commands==0,"zero clear");
        game.Retry();
        game.Tick(new Edge(id:game.Summoner?Chase:BasicAttack).Resolve(game));
        for(int i=0;i<1200;i++) game.Tick(default);
        Need(game.Defeated && !game.Range.Passed && game.Range.Commands==1,"passive clear");
        game.Confirm();
        Need(game.Walking && game.Range==null && game.Battle==null && S.ActiveAdventures==0 && State==before,"practice altered save");
    }

    void Special()
    {
        string before = State;
        Enter(RangeMode.Escort);
        var r=game.Range;
        game.Tick(new Edge(0,1,Jump).Resolve(game));
        Need(game.Battle.IsJumping,"lost jump");
        game.Leave();
        Need(r.Done && game.Walking && State==before,"abort");
        foreach (int steps in new[]{14,15})
        {
            Enter(RangeMode.Escort);
            for (int t=0;t<150;t++) game.Tick(new Edge(0,t<steps?1:0).Resolve(game));
            Need(steps==14 ? game.Range.EscortLoss==20 && game.Range.OwnerLoss==0 :
                game.Range.EscortLoss==0 && game.Range.OwnerLoss>0, "lane boundary");
            game.Leave();
        }
        Enter(RangeMode.Relay);
        if (game.Summoner)
        {
            game.Tick(new Edge(id:SkillSlotF).Resolve(game));
            Need(game.Range.Spent==0 && game.Range.Commands==0,"missing pet paid");
            game.Tick(new Edge(id:Chase).Resolve(game));
            game.Tick(new Edge(id:SkillSlotF).Resolve(game));
            for (int i=0;i<18;i++) game.Tick(default);
            Need(game.Battle.Summon.Orders.ReturnTicks==120,"return prompt");
            game.Battle.SuspendSummons();
            game.Tick(new Edge(id:SkillSlotF).Resolve(game));
            Need(game.Battle.Summon.Orders.ReturnTicks==0 && game.Range.Damage==16 && game.Range.Spent==52,"focus auto-return");
        }
        game.Leave();
        Need(game.Walking && State==before && S.ActiveAdventures==0,"save");
        Need(game.SetSkill(SkillSlotF,P.skillLoadout.Resolve(SkillSlotF,S.CreateBuild()),null),"stale room lock");
    }
}
