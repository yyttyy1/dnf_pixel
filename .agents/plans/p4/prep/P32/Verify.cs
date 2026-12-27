using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using ProbeUnity;

namespace Probe
{
    public sealed partial class M4Game
    {
        void Forms()
        {
            Setup("swordsman"); InitWardrobe();
            var worn = Appearance;
            SpriteRenderer Make() => new GameObject("P32").AddComponent<SpriteRenderer>();
            var body=Make(); var shadow=Make(); var aura=Make();
            int first=GameObject.Created.Count;
            using var hero=new BattleHeroArt();
            using var view=new LayeredHeroSprites(body.transform,body);
            var layers=GameObject.Created.Skip(first+1).Cast<SpriteRenderer>().ToArray();
            var drill=new SwordDrillArt();
            var book=new WornBook();
            var report=new List<string>{"skill,face,inRange,tick,segment,age,slot,hit"};
            int draws=0,holds=0,contacts=0;
            foreach (string skill in new[]{SwordForms.Lift,SwordForms.Arc})
            {
                int row=SwordForms.Row(skill);
                var move=SwordYard.Book[row];
                int contact=skill==SwordForms.Lift ? 12 : 23;
                Require(book.Prepare(worn,skill,0,1),skill);
                var frames=book.Source.clips.Single(x=>x.id==skill).frames;
                for (int ms=0;ms<move.End;ms++)
                {
                    int want=Array.FindLastIndex(frames,f=>f.ms<=ms);
                    Require(SwordFormPose.TryYard(row,ms,out var id,out int n) && id==skill && n==want,"yard "+ms);
                }
                Require(!SwordFormPose.TryYard(row,move.End,out _,out _),"exit");
                foreach (int face in new[]{1,-1}) foreach(bool near in new[]{true,false})
                {
                    var sim=BattleSimulation.SwordDrill(config);
                    int landed=0,held=0;
                    var reached=new HashSet<int>();
                    for(int tick=1;tick<=80;tick++)
                    {
                        var dummy=sim.Enemies[0]; dummy.X=sim.X+face*(near ? 83 : 218); dummy.Y=sim.Y;
                        sim.Tick(tick==1 ? new CombatCommand(horizontal:face,equippedSkillId:skill) : default);
                        bool hit=false;
                        while(sim.TryDrainEvent(out var e)) if(e.Type==CombatEventType.Hit) hit=true;
                        if(hit) { Require(near && tick==contact,"wrong contact "+tick); landed++; contacts++; }
                        var before=(sim.FormAge,sim.ActionProgress,sim.Facing,sim.X,sim.Y,sim.Hp,sim.Mp);
                        rendered=default;
                        hero.Draw(sim,body.transform,body,shadow,aura,view,worn);
                        int gui=GUI.calls;
                        drill.Draw(new Rect(0,0,256,192),sim,worn);
                        Require(GUI.calls>gui && before==(sim.FormAge,sim.ActionProgress,sim.Facing,sim.X,sim.Y,sim.Hp,sim.Mp),"drill changed rule");
                        if(sim.Action==CombatAction.None)
                        {
                            Require(!SwordForms.Includes(rendered.clip) && new[]{0,6,7,8,9}.All(i=>!layers[i].enabled),"stale");
                            break;
                        }
                        int slot=Array.FindLastIndex(frames,f=>f.ms<=sim.FormAge+.0001f);
                        Require(rendered==(skill,slot) && sim.Facing==face,$"{skill} {tick} {sim.SegmentId} {sim.FormAge} {rendered} != {slot}");
                        Require(body.transform.position.x==sim.X && body.transform.position.y==sim.Y,"foot");
                        Require(book.Prepare(worn,skill,slot,face) && book.Status==WornBook.Result.Exact,"standing fallback");
                        CheckLayers(layers,worn,skill,slot,book);
                        if(hit || near && tick>contact && tick<=contact+3)
                        {
                            Require(frames[slot].ms==move.Wind && layers[0].enabled && layers[9].enabled,"hold "+tick);
                            if(!hit){held++;holds++;}
                        }
                        report.Add($"{skill},{face},{near},{tick},{sim.SegmentId},{sim.FormAge:0.000},{slot},{hit}");
                        draws++; reached.Add(slot);
                    }
                    Require(sim.Action==CombatAction.None && landed==(near?1:0) && held==(near?3:0),"contact and release");
                    Require(reached.Count==frames.Length,$"{skill} reached {reached.Count}/{frames.Length}: "+string.Join(",",Enumerable.Range(0,frames.Length).Except(reached)));
                }
                int core=0;
                var steps=new HashSet<int>();
                SoloCheck.Play(config,skill,(t,hit)=>{
                    rendered=default;
                    hero.DrawTrial(t,view,worn);
                    if(t.FormId!=skill) Require(!SwordForms.Includes(rendered.clip),"stale trial form");
                    else
                    {
                        Require(rendered.clip==skill,"trial pose");
                        steps.Add(rendered.slot);
                        if(hit)
                        {
                            Require(frames[rendered.slot].ms==move.Wind && layers[0].enabled && layers[9].enabled,"core flash");
                            core++;
                        }
                    }
                });
                Require(core==1 && steps.Count==frames.Length,"trial coverage "+steps.Count);
            }
            File.WriteAllLines("../form-ticks.csv", report);
            Console.WriteLine($"PASS P32 {draws} live pose pairs, {contacts} hits at 12/23, {holds} held draws, 885 ms timeline, no stale layers");
        }
    }
}
