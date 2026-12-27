// Offline silhouette QA only. The private harness starts bosses in phase two to exercise their reads.
using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        partial void ResetBoss1();
        partial void StepBoss1(float ms);
        public void CrossThreshold(CombatEnemy boss) => DamageEnemy(boss,boss.MaxHealth*.52f,"visual-probe");
    }
}

public static class SceneProbe
{
    public static void Run(CombatConfig config, string path)
    {
        using var writer = File.CreateText(path);
        foreach (var room in config.chapterRooms)
        {
            string id = room.nodeId;
            string route = id[1] > '1' && id[4] >= '3' ? id.Substring(0,2)+"-A" : null;
            Play(writer, config, id, route, false);
            if (id == "C3-02") Play(writer, config, id, route, true);
        }
    }

    static void Play(StreamWriter writer, CombatConfig config, string room, string route, bool offset)
    {
        var b = new BattleSimulation(config, true, new CombatBuild { maxHp=10000, attackScale=.1f });
        b.StartEncounter(room,route);
        if (offset) b.Enemies[1].X = 510;
        var hero = new BattleHeroPose();
        var enemies = b.Enemies.Select(e=>new EnemyPose()).ToArray();
        var boss = b.Enemies.FirstOrDefault(e=>e.Definition.kind=="boss");
        for (int t=0; t<=1200; ++t)
        {
            if (t==1 && boss!=null) b.CrossThreshold(boss);
            if (t>0)
            {
                var target = boss ?? b.Enemies.First(e=>e.IsAlive);
                float dx=target.X-b.X, dy=target.Y-b.Y;
                int horizontal = Math.Abs(dx)>139 || b.Facing*dx<0 ? Math.Sign(dx) : 0;
                int depth = Math.Abs(dy)>7 ? Math.Sign(dy) : 0;
                bool close = Math.Abs(dx)<150;
                b.Tick(new CombatCommand(horizontal, depth, basicAttack:close && t%90==0,
                    @break:close && t%352==280, guard:t%314==142, jump:t%401==352));
            }
            hero.Sample(b);
            for (int i=0;i<enemies.Length;i++) enemies[i].Read(b.Enemies[i], b.ElapsedMs);
            if (t % 12 != 0) continue;
            writer.WriteLine(JsonSerializer.Serialize(new {
                room=room+(offset?"-proposal":""), t,
                hero = new { b.X,b.Y,b.Facing,b.JumpHeight,b.HurtMs,hero.Clip,hero.Ms },
                enemies=b.Enemies.Select((e,i)=>new { e.X,e.Y,e.Facing,e.FlashMs,e.IsAlive,e.Phase,
                    id=e.Definition.id, enemies[i].Path,enemies[i].Row,enemies[i].Column })
            }));
        }
    }
}
