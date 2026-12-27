using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using UnityEngine;

class Replay
{
    static void Main(string[] args)
    {
        var sim = new BattleSimulation(JsonUtility.FromJson<CombatConfig>(File.ReadAllText(args[0])));
        Resources.json = File.ReadAllText(args[1]);
        using var fx = new MonsterSkillFx(new Transform());
        var names = new Dictionary<(float,float),string>();
        foreach (var c in JsonDocument.Parse(Resources.json).RootElement.GetProperty("clips").EnumerateArray())
        {
            var f = c.GetProperty("frames");
            for (int i=0; i<f.GetArrayLength(); i+=7)
                names.Add((f[i+1].GetInt32(), f[i+2].GetInt32()),c.GetProperty("id").GetString());
        }
        string Id(SpriteRenderer r) => names[(r.sprite.rect.x,r.sprite.rect.y)];
        IEnumerable<SpriteRenderer> Active() => SpriteRenderer.All.Where(x => x.enabled);
        bool Has(string name) => Active().Any(r=>Id(r)==name);
        void Check(bool condition,string reason) { if (!condition) throw new Exception(reason+": "+string.Join(',',Active().Select(Id))); }
        var seen = new HashSet<string>();
        void Draw()
        {
            while (sim.TryDrainEvent(out var e)) fx.Signal(e);
            fx.Draw(sim,false);
            var before = Active().Select(r=>(r.sprite,r.transform.position)).ToArray();
            fx.Draw(sim,true);
            Check(before.SequenceEqual(Active().Select(r=>(r.sprite,r.transform.position))),"pause");
            foreach (var r in Active()) seen.Add(Id(r));
        }
        void Reset(string room)
        {
            sim.StartEncounter(room);
            Draw();
            Check(!Active().Any(),"restart");
        }
        Reset("C1-02");
        foreach (var e in sim.Enemies) { e.X=700; e.Y=460; }
        for (int i=0;i<130;i++)
        {
            sim.Tick(default);
            // Deliberately miss the 1 ms attacking pose at the display boundary.
            if (sim.Enemies[0].IsAttacking) continue;
            Draw();
            var a = sim.Enemies[0];
            if (a.IsWarning && a.StateMs>=450)
                Check(Active().Count(r=>Id(r)=="stone")==2 && !Has("geode"),"two airborne");
            if (a.State==EnemyState.Recovering && a.StateMs<200)
                Check(Has("geode") && !Has("stone"),"landing after skipped frame");
        }
        Reset("C1-02");
        foreach (var e in sim.Enemies) { e.X=700; e.Y=460; }
        for (int i=0;i<70;i++) sim.Tick(default);
        Draw();
        EnemyBrain.Interrupt(sim.Enemies[0],900);
        Draw();
        Check(Has("broken") && Active().Count(r=>Id(r)=="stone")==1,"individual interrupt");
        sim.Enemies[1].State=EnemyState.Dead;
        Draw(); Check(!Has("stone"),"death in flight");
        foreach (string id in new[]{"watcher_charge","gate_charge","gate_slam","gate_wall_charge"})
        {
            Reset(id.StartsWith("watcher") ? "C1-01" : "C1-04");
            var a = sim.Enemies[0];
            a.X = id=="gate_slam" ? 320 : id=="gate_wall_charge" ? 345 : 485;
            if (id=="gate_slam") a.AttackSequence=1;
            if (id=="gate_wall_charge") a.Phase=2;
            for(int i=0;i<265;i++)
            {
                sim.Tick(default); Draw();
                if (i==0) Check(a.CurrentAttack?.id==id,"initial AI "+id);
                if (a.IsWarning) Check(!Has("fault") && !Has("recoil") && !Has("anvil"),"premature impact");
                if (a.ChargeHitWall && a.State==EnemyState.Staggered)
                    Check(Has("giddy") && !Has("shred") && !Has("brake"),"wall stop");
            }
        }
        Reset("C1-04");
        sim.Enemies[0].X=400;
        for(int i=0;i<75;i++) sim.Tick(default);
        Draw(); Check(Has("latch") && sim.RingBell(),"bell during cast");
        Draw(); Check(!Has("latch") && Has("broken"),"cast cancelled");
        Reset("C1-01");
        sim.Enemies[0].X=320;
        for (int i=0;i<125;i++) { sim.Tick(new CombatCommand(guard:i==103)); Draw(); }
        Reset("C2-01");
        for(int i=0;i<250;i++) { sim.Tick(default); Draw(); Check(!Active().Any(),"outside C1"); }
        fx.Clear();
        Check(!Active().Any(),"clear");
        Console.WriteLine("Observed: "+string.Join(", ",seen));
        Check(seen.Count==20,"missing "+string.Join(",",names.Values.Distinct().Except(seen)));
    }
}
