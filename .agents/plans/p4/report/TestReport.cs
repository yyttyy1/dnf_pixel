using System;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;

public static class TestReport
{
    static void Assert(bool value, string label) { if (!value) throw new Exception(label); }

    public static void Check(CombatConfig config)
    {
        var state = new BattleReport();
        int outgoing = 0, incoming = 0, runs = 0;
        foreach (var room in config.chapterRooms)
        {
            var b = new BattleSimulation(config,true,new CombatBuild { maxHp=5000, maxMp=400, damageReductionPercent=38, attackScale=16 });
            string id=room.nodeId;
            string branch=!id.StartsWith("C1") && (id.EndsWith("03") || id.EndsWith("04")) ? id.Substring(0,2)+"-A" : null;
            b.StartEncounter(id,branch);
            state.Bind(b);
            float total=0;
            for (int i=0; i<4000 && b.RoomActive; i++)
            {
                float oldHp = b.Hp;
                b.Tick(i<390 ? default : BattlePilot.Next(b,i));
                while (b.TryDrainEvent(out var e)) state.Read(e);
                if (oldHp > b.Hp)
                {
                    incoming++;
                    Assert(state.Numbers.Take(state.Count).Any(p=>p.Actor==-1 && Math.Abs(p.Amount-(oldHp-b.Hp))<.002f), id+" blocked reduction");
                }
                float damage = b.Enemies.Sum(x=>x.MaxHealth-x.Health);
                if (damage>total)
                {
                    outgoing++;
                    Assert(state.Numbers.Take(state.Count).Any(p=>p.Actor>=0 && p.Age==0),id+" missed damage");
                    total=damage;
                }
                state.Step(1f/120);
            }
            b.RetryRoom(); state.Bind(b);
            Assert(state.Count==0 && state.Combo==0 && state.Best==0 && state.LastAttack==null,id+" retry stale");
            runs++;
        }
        Assert(incoming>0 && outgoing>0,"no combat");
        var scene=new BattleSimulation(config);
        state.Bind(scene);
        state.Read(new CombatEvent(CombatEventType.Blocked,"mine-1",detail:"mine.link"));
        Assert(state.Guards==0 && state.Combo==0,"enemy shield");
        state.Read(new CombatEvent(CombatEventType.PerfectBlocked,"player"));
        Assert(state.Perfect==1 && state.Notice=="精准防御","perfect");
        state.Read(new CombatEvent(CombatEventType.Interrupted,"player","boss"));
        Assert(state.Breaks==1 && state.Notice=="破招","break");
        var hit = new CombatEvent(CombatEventType.Hit,"player");
        state.Read(hit); state.Read(hit);
        Assert(state.Combo==2 && state.Best==2,"combo");
        for(int i=0;i<220;i++) scene.Tick(default);
        state.Step(.05f);
        Assert(state.Combo==0 && state.Best==2,"timeout");
        foreach(string id in config.enemyAttacks.Select(a=>a.id).Concat(new[]{"mine_vent","court_echo"}))
        {
            state.Read(new CombatEvent(CombatEventType.PlayerHurt,"enemy","player",detail:id));
            Assert(!state.Advice("D","S","C").StartsWith("先看地面"),id+" missing tactic");
        }
        Console.WriteLine($"PASS {runs} encounters, {outgoing} outgoing, {incoming} reduced damage; shield, perfect, break, combo timeout, retry, {config.enemyAttacks.Length+2} tips");
    }
}
