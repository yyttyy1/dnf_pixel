using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using M4.SoloTrial;

// Executed independently in the pinned parent, disabled, normal and low-cost
// assemblies. Both single-seat raids and paired raids bypass the campaign gate.
static class Isolation
{
    static void Check(bool ok,string text) { if(!ok) throw new Exception(text); }
    internal static void Verify()
    {
        var bytes=File.ReadAllBytes("Assets/Data/Campaign.json");
        var cfg=JsonSerializer.Deserialize<CombatConfig>(bytes,new JsonSerializerOptions{IncludeFields=true});
        var lines=new List<string>{ExpeditionHall.Version,ExpeditionSeat.Rules(bytes,"solo-check",
            new ExpeditionOwner("ember","default"),new ExpeditionOwner("mist","default"))};
        var ids=new[]{1,2,4}.Select(SummonPact.ChoiceId).ToArray();
        var stats=new Dictionary<string,CombatBuild>();
        foreach(var job in new[]{"summoner","swordsman"})
        {
            var file=Path.GetFullPath("synthetic/isolate-"+job+".json");
            new ProfileStorage(file).Save(RaidProfiles.Create(new ProgressionCatalog(cfg),job,"C"));
            var c=new Campaign(cfg,file,job);
            Check(c.StartSoloTrial(),"capture synchronized build");
            stats[job]=c.Trial.Build;
            c.Leave();
        }
        Check(ManaRules.Policy=="original" && ManaRules.BreakCost==25 && SummonPact.ChoiceCost(2)==46,"global pricing drift");
        foreach(var jobs in new[]{new[]{"summoner"},new[]{"summoner","swordsman"},new[]{"swordsman","summoner"}})
        {
            int seat=Array.IndexOf(jobs,"summoner");
            var raid=new EraserRaid(cfg,103,jobs,jobs.Select(x=>stats[x]).ToArray(),jobs.Select(x=>x=="summoner"?ids:new string[3]).ToArray());
            void Tick(RaidPress input) => raid.Step(seat==0?input:default,seat==1?input:default);
            Tick(new RaidPress(new CombatCommand(chase:true)));
            for(int i=1;i<120;i++) Tick(default);
            var f=raid.Snapshot();
            Check(f.Seats[seat].Mp==68 && f.Seats.All(x=>x.InterruptCost==25),"non-campaign prices");
            bool tested=false;
            while(f.State==TrialState.Fighting && f.Elapsed<6000)
            {
                if(!tested && f.Step==5 && f.LocalTick>=f.OpenTick)
                {
                    tested=true;
                    float hp=f.BossHp,mp=f.Seats[seat].Mp;
                    Tick(new RaidPress(new CombatCommand(equippedSkillId:ids[0],secondSkillId:ids[1],thirdSkillId:ids[2])));
                    f=raid.Snapshot();
                    Check(f.BossHp==hp && f.Seats[seat].Mp==mp,"unlocked raid order");
                    lines.Add(string.Join("/",jobs)+$" open={f.Elapsed} MP={mp} core={hp}");
                }
                raid.Step(RaidPilot.Next(f,0),jobs.Length==2 ? RaidPilot.Next(f,1):default);
                f=raid.Snapshot();
            }
            Check(tested && f.State==TrialState.Cleared,"raid clear "+f.Failure);
            lines.Add(string.Join("/",jobs)+$" cleared={f.Elapsed} contributions="+string.Join("+",f.Seats.Select(x=>x.CoreDamage)));
        }
        File.WriteAllLines("raid.txt",lines);
        Console.WriteLine("PASS unchanged global prices, raid 1/2 seats, both job orders, no optional casts, three clears");
    }
}
