using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using ProbeUnity;

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal void Contact() => ReceiveEnemyHit(Enemies[0],Enemies[0].Attacks[0]);
    }
}
namespace Probe
{
    static class CombatSliceView { internal static Vector3 Position(float x,float y) => new Vector3(x,y,0); }
    static class Mathf { internal static int RoundToInt(float f) => (int)Math.Round(f); }
    public sealed partial class M4Game
    {
        internal static (string clip,int slot) rendered;
        static IEnumerable<(string,int)> Sweep()
        {
            for(int i=0;i<316;i++) if(i<38 || i>=64) yield return ("town",i);
            foreach(var p in new[]{("combatIdle",6),("walk",24),("run",14),("jump",35),("hurt",10),
                ("A",25),("S",29),("D",17),("cut",24),("j14",63)})
                for(int i=0;i<p.Item2;i++) yield return (p.Item1,i);
        }
        static void CheckLayers(SpriteRenderer[] parts,WornAppearance w,string clip,int slot,WornBook b)
        {
            Require(parts[3].enabled==(w.Hand.Visual!="none"),"weapon visibility");
            var book=b.Source;
            var f=WornBook.FrameAt(book,clip=="idle" ? "angled" : clip,slot);
            int sword=Array.IndexOf(book.weapons,w.Hand.Visual);
            Require(b.Id[3]==f.weapon[sword],"equipped weapon");
            Require(b.Id[7]==(f.ghosts?[5*w.Look.Sleeve+sword] ?? -1) && b.Id[9]==(f.glints?[sword] ?? -1),"wrong ghost or glint");
            Require(b.Id[0]==(f.rearByWeapon?[sword] ?? (f.rearFx>0 ? f.rearFx : -1)),"rear FX");
            Require(b.Id[6]==(f.frontByWeapon?[sword] ?? (f.frontFx>0 ? f.frontFx : -1)),"front FX");
            int prev=-1;
            foreach(int i in f.behind ? new[]{0,7,3,1,2,8,9,4,5,6} : new[]{0,7,1,2,8,9,3,4,5,6})
            {
                if(!parts[i].enabled) continue;
                Require(parts[i].sortingOrder>prev,"layer ordering "+clip);
                prev=parts[i].sortingOrder;
            }
        }
        void Battles()
        {
            Setup("swordsman"); InitWardrobe();
            SpriteRenderer Make() => new GameObject("fixture").AddComponent<SpriteRenderer>();
            var body=Make(); var shadow=Make(); var aura=Make();
            int first=GameObject.Created.Count;
            using var hero=new BattleHeroArt();
            using var view=new LayeredHeroSprites(body.transform,body);
            var parts=GameObject.Created.Skip(first+1).Cast<SpriteRenderer>().ToArray();
            var b=new WornBook(); var worn=Appearance;
            int frames=0,hits=0,baseHits=0;
            foreach(string row in File.ReadAllLines("../town.tsv"))
            {
                string[] item=row.Split('\t');
                int slot=int.Parse(item[1]);
                Require(TownMotion.Look(item[0],0).Slot==slot && TownMotion.Look(item[0],1).Slot==slot,"town slot "+item[0]);
            }
            void Draw(BattleSimulation sim,string clip=null)
            {
                var old=(sim.X,sim.Y,sim.ActionProgress,sim.ElapsedMs,sim.Hp,sim.Mp,sim.Facing);
                rendered=default; aura.enabled=false;
                hero.Draw(sim,body.transform,body,shadow,aura,view,worn);
                Require((sim.X,sim.Y,sim.ActionProgress,sim.ElapsedMs,sim.Hp,sim.Mp,sim.Facing)==old,"view mutated battle");
                Require(rendered.clip!=null && (clip==null || clip==rendered.clip),$"expected {clip} got {rendered}");
                Require(b.Prepare(worn,rendered.clip,rendered.slot,sim.Facing) && b.Status==WornBook.Result.Exact,"non-native pose");
                Require(aura.enabled==(sim.WindTicks>0 || sim.Windborne),"wind");
                CheckLayers(parts,worn,rendered.clip,rendered.slot,b);
                Require(body.transform.position.x==sim.X && body.transform.position.y==sim.Y-sim.JumpHeight,"foot moved");
                frames++;
            }
            foreach(int face in new[]{1,-1})
            {
                var sim=new BattleSimulation(config,false);
                Draw(sim,"combatIdle");
                for(int t=0;t<50;t++) { sim.Tick(new CombatCommand(horizontal:face)); Draw(sim,t<18 ? "walk" : "run"); }
                sim.Tick(new CombatCommand(updraft:true,jump:true)); Draw(sim,"jump");
                sim.RetryRoom(); Draw(sim,"combatIdle");
                for(int n=1;n<=3;n++)
                {
                    sim.Enemies[0].X=sim.X+face*30; sim.Enemies[0].Y=sim.Y;
                    sim.Tick(new CombatCommand(horizontal:face,traverse:true));
                    int prev=0,hold=0,elapsed=0; var slots=new HashSet<int>();
                    while(sim.Traversing && elapsed++<80)
                    {
                        Draw(sim,"cut");
                        int tick=sim.CrossingTick;
                        if(tick==prev) hold++;
                        int i=Array.FindLastIndex(new[]{1,4,6,10,13,17,20,n==3?29:24},v=>v<=tick);
                        Require(rendered.slot==8*(n-1)+i,"cut timing");
                        slots.Add(rendered.slot); prev=tick;
                        sim.Tick(default);
                    }
                    Require(prev==(n==3?35:26) && slots.Count==8 && hold==(n==3?5:2),$"cut {n} tick {prev} hold {hold}");
                    Draw(sim,"combatIdle");
                }
                sim.StartRoom(1); Draw(sim,"combatIdle");
                sim.Tick(new CombatCommand(horizontal:face,traverse:true));
                for(int i=0;i<8;i++) sim.Tick(default);
                Draw(sim,"cut"); sim.Contact(); Draw(sim,"hurt");
                sim.RetryRoom(); Draw(sim,"combatIdle");
                for(int i=0;i<30;i++) { sim.Tick(new CombatCommand(guard:i==0)); Draw(sim,"D"); }
                sim.StartRoom(2); Draw(sim,"combatIdle");
                foreach(bool heavy in new[]{false,true})
                {
                    sim=new BattleSimulation(config,false);
                    int contacts=0,hold=-1;
                    for(int i=0;i<180;i++)
                    {
                        sim.Enemies[0].X=sim.X+face*42; sim.Enemies[0].Y=sim.Y;
                        sim.Tick(new CombatCommand(horizontal:face,basicAttack:i==0&&!heavy,@break:i==0&&heavy,
                            chase:!heavy && sim.CanChase && hold<0));
                        Draw(sim);
                        if(hold>=0) { Require(hold==rendered.slot,"base hit stop"); hold=-1; }
                        while(sim.TryDrainEvent(out var ev))
                        {
                            if(ev.Type!=CombatEventType.Hit)continue;
                            string action=heavy ? "S" : contacts==0 ? "X" : "A";
                            float ms=heavy ? 343 : contacts==0 ? 249 : 128.5f;
                            Require(rendered.clip==action && WornBook.FrameAt(b.Source,action,rendered.slot).ms==ms,"contact "+action);
                            contacts++; baseHits++; hold=rendered.slot;
                        }
                        if(sim.Action==CombatAction.None && contacts==(heavy?1:2)) break;
                    }
                    Require(contacts==(heavy?1:2),"base strikes "+contacts);
                }
                foreach(var p in new[]{("whirlwind",63,2),("parry",62,1),("skyfall",116,1),("edge_storm",108,3)})
                {
                    string id="swordsman_"+p.Item1;
                    sim=new BattleSimulation(config,false,new CombatBuild(new[]{id,"swordsman_guard"}),new[]{id});
                    var enemy=sim.Enemies[0];
                    if(p.Item1=="parry")
                    {
                        enemy.X=sim.X+50*face;
                        sim.Tick(new CombatCommand(horizontal:face,guard:true)); sim.Contact();
                        for(int i=0;i<70 && sim.Action!=CombatAction.None;i++)sim.Tick(default);
                    }
                    enemy.X=sim.X+face*p.Item2;enemy.Y=sim.Y;
                    int hold=-1,landed=0;
                    for(int i=0;i<180;i++)
                    {
                        sim.Tick(i==0 ? new CombatCommand(horizontal:face,equippedSkillId:id) : default);
                        if(sim.Action==CombatAction.None)break;
                        Draw(sim,"j14");
                        if(hold>=0) { Require(rendered.slot==hold,"hit stop changed pose"); hold=-1; }
                        while(sim.TryDrainEvent(out var ev))
                        {
                            if(ev.Type!=CombatEventType.Hit)continue;
                            var seg=config.Skill(id).segments.Single(x=>x.id==sim.SegmentId);
                            var contact=seg.events.Single(x=>Math.Abs(x.at-sim.ActionProgress)<.0001f);
                            float ms=WornBook.FrameAt(b.Source,"j14",rendered.slot).ms;
                            var animation=config.Animation(seg.anim);
                            Require(Math.Abs(ms-contact.at*animation.frameMs*animation.frames.Length)<.001f && ev.Detail==id,"contact clock "+id);
                            hold=rendered.slot;landed++;hits++;
                        }
                    }
                    Require(landed==p.Item3 && sim.Action==CombatAction.None,id+" missing hit");
                    sim.RetryRoom(); Draw(sim,"combatIdle");
                }
            }
            Console.WriteLine($"PASS 296 native town slots, {frames} actual battle draws, 6 crossings and interruptions, rooms/retry/wind, {baseHits} base + {hits} equipped hits and holds");
        }
    }
}
