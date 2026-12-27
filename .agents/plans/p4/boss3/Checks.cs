using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Adventure;
using UnityEngine;

public static class Checks
{
    static BattleSimulation sim;
    static CombatEnemy boss => sim.Enemies[0];
    static RiftCues view;
    static List<CombatEvent> log = new List<CombatEvent>();
    static int frame;
    static void Assert(bool ok, string reason)
    {
        if (!ok) throw new Exception($"{reason}, tick={frame} HP={sim.Hp} MP={sim.Mp}, hero={sim.X},{sim.Y} boss={boss.X},{boss.Y} {boss.CurrentAttack?.id} {boss.State} {boss.StateMs}");
    }
    static void Step(CombatCommand command = default)
    {
        sim.Tick(command);
        view.Draw(sim,false);
        frame++;
        while (sim.TryDrainEvent(out var e)) log.Add(e);
        Assert(frame <= 3000 && sim.RoomActive, "aborted");
    }
    static void To(int end, CombatCommand c=default) { while (frame < end) Step(c); }
    static void Gate(CombatConfig config, string branch, bool half)
    {
        sim=new BattleSimulation(config,true,new CombatBuild {maxHp=633,maxMp=305,attackScale=half ? 81.25f : 8.4f});
        sim.StartEncounter("C3-04",branch);
        frame=0;
        log.Clear();
        To(48); To(90,new CombatCommand(depth:-1)); To(115); To(157,new CombatCommand(depth:1)); To(180);
        Assert(sim.Hp == 633 && boss.CurrentAttack?.id == "rift_reflux", "missed first reflux");
        if(!half) return;
        Step(new CombatCommand(@break:true));
        while (boss.Phase == 1 || !boss.IsWarning) Step();
        Assert(boss.CurrentAttack.id=="rift_flash" && boss.StateDurationMs == 680 && boss.TargetX==sim.X,"leap not locked");
        float anchor = boss.TargetX;
        To(frame+43,new CombatCommand(depth:1));
        Assert(boss.TargetX == anchor && boss.TargetY != sim.Y, "landing followed player");
        while (boss.IsWarning) Step();
        To(frame+43,new CombatCommand(depth:-1));
        while (!boss.IsWarning) Step();
        Assert(boss.CurrentAttack.id=="rift_reflux" && sim.RiftStamp && sim.RiftLinked && sim.Hp==633, "inverted seal");
    }
    static void CheckPixels()
    {
        var water = Component.Active<SpriteRenderer>().Single(r=>r.enabled && r.gameObject.name=="Rift water");
        int left=(int)(BattleSimulation.Width/2+water.transform.position.x*32);
        int top=(int)(BattleSimulation.Height/2-water.transform.position.y*32);
        var tex=water.sprite.texture;
        for(int y=424;y<582;y++) for(int x=68;x<1126;x++)
        {
            int tx=x-left,ty=y-top;
            bool lit=tx>=0 && tx<tex.width && ty>=0 && ty<tex.height && tex.pixels[(tex.height-1-ty)*tex.width+tx].a>0;
            Assert(lit==(!sim.OnDryBank(y+.5f) && sim.InsideRiftStamp(x+.5f,y+.5f)), "stamp clipping");
        }
    }
    public static void Run(CombatConfig config)
    {
        view=new RiftCues(new GameObject("Root").transform);
        foreach(var route in new[]{"C3-A", "C3-B"})
        {
            Gate(config,route,false);
            To(258,new CombatCommand(horizontal:1));
            while(!sim.RiftSealed) Step();
            Assert(!sim.RiftStamp && sim.RiftLinked,"crossing not locked");
            To(frame+80,new CombatCommand(horizontal:-1));
            Assert(sim.RiftRebounded && sim.RiftRestored==0 && boss.StateDurationMs==2350 && sim.Mp==305 && sim.Hp==633, "rebound/clamp");
            Assert(log.Count(e=>e.Detail=="rift_rebound")==1 && !log.Any(e=>e.Type==CombatEventType.MpDrained),"duplicate pulse");
            Console.WriteLine($"PASS {route} 1st phase cross, seal persists, counter once, MP capped, opening {boss.StateDurationMs}ms");

            Gate(config,route,true);
            while(!sim.RiftSealed) Step();
            CheckPixels();
            float sealX=sim.RiftAimX;
            To(frame+70,new CombatCommand(horizontal:1));
            Assert(sim.RiftAimX==sealX && !sim.InsideRiftStamp(sim.X,sim.Y),"stamp followed escape");
            while(boss.IsWarning || boss.IsAttacking) Step();
            Assert(sim.RiftRebounded && sim.RiftRestored==24 && sim.Mp==304 && sim.Hp==633 && boss.StateDurationMs==2350,"inverted counter");
            while(!boss.IsWarning || boss.CurrentAttack.id!="rift_reflux") Step();
            Assert(!sim.RiftStamp && !sim.RiftRebounded,"phase 2 did not alternate");
            Console.WriteLine($"PASS {route} lock, dodge leap, inverted lure, +24 MP, full flood restored, 167164 stamp pixels");

            Gate(config,route,true);
            while(boss.IsWarning || boss.IsAttacking) Step();
            Assert(!sim.RiftRebounded && sim.Hp==517 && sim.Mp==210 && log.Count(e=>e.Type==CombatEventType.MpDrained)==1,"camping on mark must fail");
            sim.RetryRoom(); view.Draw(sim,true);
            Assert(!sim.RiftSealed && !sim.RiftStamp && !sim.RiftLinked && !sim.RiftRebounded && sim.RiftRestored==0,"retry leaked");
            Console.WriteLine($"PASS {route} no dodge = 116 damage + 70 drain; clean retry");

            Gate(config,route,true);
            while(!sim.RiftSealed) Step(new CombatCommand(depth:route=="C3-A" ? -1 : 1));
            Assert(!sim.RiftLinked && sim.OnDryBank(sim.Y),"dry escape should not lure");
            CheckPixels();
            while(boss.IsWarning || boss.IsAttacking) Step();
            Assert(!sim.RiftRebounded && sim.Hp==633 && sim.Mp==280,"dry bank protection");
            Console.WriteLine($"PASS {route} dry-bank fallback, no false reward, 167164 clipped stamp pixels");
        }
        view.Dispose();
    }
}
