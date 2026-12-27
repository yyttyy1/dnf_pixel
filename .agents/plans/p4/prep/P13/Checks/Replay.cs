using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;

static partial class Replay
{
    const string Sword = "swordsman", Mage = "summoner";
    static CombatConfig config;
    static int checks;
    static StreamWriter csv;
    static void Assert(bool ok, string why)
    {
        if (!ok) throw new Exception(why);
        checks++;
    }
    static CombatBuild Build(string job)
    {
        var data = SummonGrowth.Project(config, job);
        return new CombatBuild(data.progression[0].unlocks.Where(s=>s.StartsWith("skill.")).Select(s=>s.Substring(6)).ToArray());
    }
    static EraserRaid Create(params string[] jobs) => new EraserRaid(config,1,jobs,jobs.Select(Build).ToArray());
    static void Main()
    {
        config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions {IncludeFields=true});
        using (csv = new StreamWriter("runs.csv") {AutoFlush = true})
        {
            csv.WriteLine("team,seed,delay,step,tick,hp,aX,aY,aHP,aMP,bX,bY,bHP,bMP");
            foreach (var jobs in new[]{new[]{Sword},new[]{Mage},new[]{Sword,Sword},new[]{Sword,Mage},new[]{Mage,Sword},new[]{Mage,Mage}})
            foreach (ulong seed in new ulong[]{1,2})
            foreach (int delay in new[]{0,20}) Play(jobs,seed,delay);
        }
        Boundaries();
        Console.WriteLine($"PASS {checks} assertions");
    }
    static void Play(string[] jobs, ulong seed, int delay)
    {
        var room = new EraserRaid(config,seed,jobs,jobs.Select(Build).ToArray());
        var keys = new[]{new UnityKeyboardAdapter(0),new UnityKeyboardAdapter(1)};
        var seen = 0;
        var frames = new System.Collections.Generic.List<RaidFrame>();
        RaidFrame f = room.Snapshot();
        string id = string.Join("+",jobs);
        while (f.State==TrialState.Fighting && f.Elapsed<4500)
        {
            seen |= 1<<f.Step;
            frames.Add(f);
            RaidPress Next(int i) => keys[i].Sample(RaidPilot.Next(frames[Math.Max(0, (f.Elapsed-delay)/(delay==0?1:6)*(delay==0?1:6))],i));
            room.Step(Next(0), jobs.Length==2?Next(1):default);
            var n = room.Snapshot();
            if (n.Step!=f.Step || n.State!=TrialState.Fighting)
            {
                var a=n.Seats[0];var b=n.Seats.Last();
                csv.WriteLine($"{id},{seed},{delay},{f.Name},{f.LocalTick+1},{n.BossHp},{a.X:F1},{a.Y:F1},{a.Hp},{a.Mp},{b.X:F1},{b.Y:F1},{b.Hp},{b.Mp}");
            }
            f=n;
        }
        Assert(seen==63 && f.State==TrialState.Cleared, $"{id} delay {delay} seed {seed} {JsonSerializer.Serialize(f,new JsonSerializerOptions{IncludeFields=true})}");
        Assert(f.Seats.Sum(s=>s.Beats)==4 && f.Seats.All(s=>s.Swaps==2) && f.Seats.Sum(s=>s.Interrupts)>=1,"contributions");
        Assert(f.Seats.All(s=>s.CoreDamage>0),"core participation");
        Assert(jobs.Length==1 || f.Seats.All(s=>s.Flanks>0) && f.ExtraTicks>0,"paired strikes extended core");
        Assert(!room.Retry(),"terminal");
        Console.WriteLine($"PASS {id} seed={seed} delay={delay} elapsed={f.Elapsed} extension={f.ExtraTicks}");
    }
}
