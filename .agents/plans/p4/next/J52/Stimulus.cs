// Test-only. Add physical impacts without running the editor or changing the campaign source.
using System;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using ProbeUnity;
using ProbeUnity.Rendering;

namespace ProbeUnity
{
    struct Quaternion { internal static Quaternion identity => default; }
    static class Mathf
    {
        internal const float PI = MathF.PI;
        internal static float Sin(float v) => MathF.Sin(v);
        internal static float Lerp(float x,float y,float t) => x + (y-x)*t;
        internal static int RoundToInt(float x) => (int)MathF.Round(x);
        internal static int Min(int x,int y) => Math.Min(x,y);
    }
}

namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        internal void HitProbe(bool front=true,int damage=10) => ReceiveEnemyHit(Enemies[0],
            new EnemyAttackDefinition { id="j52",damage=damage },front);
    }
}

namespace Probe
{
    static class CombatSliceView
    {
        internal static Vector3 Position(float x,float y) => new Vector3(
            (MathF.Round(x)-BattleSimulation.Width/2)/32,(BattleSimulation.Height/2-MathF.Round(y))/32,0);
    }

    public sealed partial class M4Game
    {
        int receipts, samples;

        void ActionChecks()
        {
            Orders();
            Setup("summoner"); InitWardrobe();
            var sprite=new GameObject("mage").AddComponent<SpriteRenderer>();
            var shadow=new GameObject("shade").AddComponent<SpriteRenderer>();
            int start=GameObject.Created.Count;
            using(var view=new LayeredHeroSprites(sprite.transform,sprite))
            {
                var group=(SortingGroup)GameObject.Created[start];
                var layers=GameObject.Created.Skip(start+1).Cast<SpriteRenderer>().ToArray();
                int parts=GameObject.Created.Count;
                var caster=new SummonArt(sprite.transform);
                var fx=GameObject.Created.Skip(parts).Cast<SpriteRenderer>().ToArray();
                var b=Room();
                var book=new WornBook();
                int matrix=0;
                for(int w=0;w<5;w++)
                {
                    var service=game.Service;
                    if(w==4) Require(service.Unequip("weapon").Ok,"unequip");
                    else if(w>0) Require(service.Equip(Instance(w).instanceId,"weapon").Ok,"equip");
                    for(int tone=0;tone<6;tone++)
                    {
                        var look=new WardrobeLook(0,tone);
                        var worn=appearances.Read(RosterId,service,look,look.SkinId,false);
                        foreach(string clip in new[]{"action","stride"})
                        for(int i=0;i<(clip=="action"?376:2048);++i)
                        {
                            if(clip=="action" && (i==314 || i==315 || i==326 || i==327)) continue;
                            Require(book.Prepare(worn,clip,i,1) && book.Status==WornBook.Result.Exact,"missing pose "+clip+" "+i);
                            Require(view.Draw(worn,clip,i,-1) && !sprite.enabled && group.gameObject.active,"layers");
                            Require(layers[3].enabled==(w!=4) && (layers[3].sprite!=null)==(w!=4),"residue");
                            for(int k=0;k<layers.Length;k++)
                            {
                                var layer=layers[k];
                                Require(layer.enabled==(book.Id[k]>0),"hidden pose");
                                if(!layer.enabled) continue;
                                var c=book.Source.cells[book.Id[k]-1];
                                Require(!layer.flipX && layer.sprite.x==c.x && layer.sprite.y==c.y &&
                                    layer.transform.localPosition.x*32==c.dx && layer.transform.localPosition.y*32==c.dy,"layer position");
                            }
                            matrix++;
                        }
                    }
                }
                Require(game.Service.Equip(Instance(3).instanceId,"weapon").Ok,"gatebreaker");
                void Draw()
                {
                    int before=receipts;
                    caster.Draw(b,sprite.transform,sprite,shadow,view,Appearance);
                    var held=layers.Select(l=>l.sprite).ToArray();
                    caster.Draw(b,sprite.transform,sprite,shadow,view,Appearance);
                    Require(receipts==before && held.SequenceEqual(layers.Select(l=>l.sprite)),"repeated samples");
                    Require(sprite.transform.position.Equals(CombatSliceView.Position(b.X,b.Y-(b.Hp>0?b.JumpHeight:0))) &&
                        shadow.transform.position.Equals(CombatSliceView.Position(b.X,b.Y)),"root and shadow");
                    Require(group.gameObject.active!=b.Summon.Phased && (layers[3].sprite!=null)!=b.Summon.Phased,"transit");
                    if(b.Summon.Phased) Require(layers.All(l=>!l.enabled && l.sprite==null),"stale body");
                }
                foreach(bool wind in new[]{false,true})
                {
                    b=Room(); b.Tick(new CombatCommand(jump:true,updraft:wind));
                    int ticks=0;
                    while(b.IsJumping)
                    {
                        Expect(b,wind?Signal.JumpWind:Signal.JumpNormal,ticks);
                        Draw(); Require(fx[5].enabled==wind,"wind");
                        b.Tick(ticks==18?new CombatCommand(-1,0):default); ticks++;
                    }
                    Require(ticks==(wind?96:67),"jump duration "+ticks);
                }
                b=Room(); b.Tick(new CombatCommand(updraft:true)); Expect(b,null,0);
                b.Tick(new CombatCommand(chase:true)); Expect(b,Signal.EmberSummon,0);
                var blink=new CombatCommand(traverse:true,traverseX:1,traverseY:1);
                b.Tick(blink);
                for(int i=0;i<26;i++)
                {
                    Expect(b,Signal.BlinkCast,i); Draw();
                    var s=b.Summon;
                    Require(fx[5].enabled && fx[6].enabled && fx[5].transform.localPosition.Equals(CombatSliceView.Position(s.FromX,s.FromY)) &&
                            fx[6].transform.localPosition.Equals(CombatSliceView.Position(s.ToX,s.ToY)),"portals");
                    Require(fx[3].enabled==(i<3 || i>=14) && fx[4].enabled==fx[3].enabled && fx[0].enabled,"attached visibility");
                    b.Tick(default);
                }
                Expect(b,null,0); Draw(); Require(!fx[3].enabled && !fx[6].enabled,"end transit");
                for(int i=0;i<26;i++)
                {
                    b=Room(); b.Tick(blink); Wait(b,i); b.HitProbe(); Draw();
                    Expect(b,i>=5&&i<12 ? Signal.BlinkCast : Signal.HurtGround,i>=5&&i<12 ? i : 0);
                    b.RetryRoom(); Expect(b,null,0); Draw(); Require(!fx.Any(l=>l.enabled),"retry");
                }
                b=Room(); b.Tick(new CombatCommand(chase:true)); b.HitProbe();
                Wait(b,44); Expect(b,null,0); // Interrupted 60-tick command cannot resume.
                b=Room(); b.Tick(new CombatCommand(jump:true)); Wait(b,50); b.HitProbe();
                for(int i=0;i<44;i++) { Expect(b,b.IsJumping?Signal.HurtAir:Signal.HurtGround,i); Draw(); b.Tick(default); }
                b=Room(); b.Tick(new CombatCommand(jump:true)); Wait(b,15); b.HitProbe(true,10000);
                Expect(b,Signal.DownDefeated,0); Draw(); Require(!fx.Any(l=>l.enabled),"death");
                b=Room(); b.Tick(new CombatCommand(chase:true,@break:true,guard:true)); Draw();
                Require(fx[0].sortingOrder<group.sortingOrder && fx[1].sortingOrder<group.sortingOrder &&
                    fx[2].sortingOrder>group.sortingOrder && fx[3].sortingOrder<group.sortingOrder,"pet depth");
                b.SuspendSummons(); Expect(b,null,0); Draw(); Require(!fx.Any(l=>l.enabled),"focus");
                b.Tick(new CombatCommand(chase:true)); b.DismissSummons(); Expect(b,null,0); Draw();
                b=Room(); b.Tick(new CombatCommand(1,0,chase:true));
                var steps=new System.Collections.Generic.HashSet<Sprite>();
                for(int t=0;t<60;t++)
                {
                    Expect(b,Signal.EmberSummon,t); Draw();
                    Require(layers[2].enabled && !layers[2].flipX,"casting gait");
                    steps.Add(layers[1].sprite); b.Tick(new CombatCommand(t>=27?-1:1));
                }
                Require(steps.Count==16,"both gait cycles "+steps.Count);
                caster.Hide(); Require(!fx.Any(l=>l.enabled),"hide"); caster.Dispose();
                Console.WriteLine($"PASS {matrix} layer replays, {samples} real state samples; 26 blink interruptions; retry, focus, defeat, gait, pet depth, pause");
            }
            Require(Sprite.alive==0,"leak");
        }

        BattleSimulation Room(params string[] slots)
        {
            var build=new CombatBuild(slots.Append("summoner_basic").ToArray()) { maxMp=800 };
            var b=new BattleSimulation(config,false,build,slots);
            b.StartRoom(1);
            b.EnableSummoner();
            b.SummonSignal+=e=>receipts++;
            foreach (var e in b.Enemies)
            {
                e.State=EnemyState.Recovering; e.StateDurationMs=50000;
                e.X=b.X+50; e.Y=b.Y; e.Health=10000;
            }
            return b;
        }

        static void Wait(BattleSimulation b,int n) { while(n-->0) b.Tick(default); }

        void Expect(BattleSimulation b,Signal signal,int age)
        {
            int count=receipts;
            var seen=Signal.Sample(b,out int tick);
            Require(seen==signal && tick==age,$"Expected {signal?.Name}/{age}, got {seen?.Name}/{tick} at {b.Summon.Age}");
            Require(Signal.Sample(b,out int again)==seen && again==tick && count==receipts,"redraw changed state");
            samples++;
        }

        void Timeline(BattleSimulation b,Signal action,CombatCommand command)
        {
            b.Tick(command);
            for(int t=0;t<action.Duration;t++) { Expect(b,action,t); b.Tick(default); }
            Expect(b,null,0);
        }

        void Orders()
        {
            var b=Room();
            Timeline(b,Signal.BasicCast,new CombatCommand(basicAttack:true));
            Timeline(b,Signal.EmberSummon,new CombatCommand(chase:true));
            Timeline(b,Signal.EmberPursuit,new CombatCommand(chase:true));
            Timeline(b,Signal.MistCastAndSummon,new CombatCommand(@break:true));
            b.Summon.OwlCooldown=0;
            Timeline(b,Signal.MistIntercept,new CombatCommand(@break:true));
            Timeline(b,Signal.StoneSummon,new CombatCommand(guard:true));
            Timeline(b,Signal.StoneBash,new CombatCommand(guard:true));
            b.Tick(new CombatCommand(chase:true)); Expect(b,null,0); // Cooldown. No phantom command.
            b.Tick(new CombatCommand(basicAttack:true,guard:true,ward:true)); Expect(b,Signal.BasicCast,0);
            b.HitProbe(); Expect(b,Signal.BasicCast,0); // An older WardSequence cannot replace the newer order.
            Wait(b,40); Expect(b,Signal.WardCast,40);
            foreach(bool front in new[]{true,false})
            {
                b=Room(); b.Tick(new CombatCommand(ward:true)); Expect(b,Signal.WardCast,0);
                b.HitProbe(front);
                var accent=front?Signal.GuardPerfect:Signal.GuardSuccess;
                for(int i=0;i<accent.Duration;++i) { Expect(b,accent,i); b.Tick(default); b.HitProbe(front); }
                Expect(b,Signal.WardCast,accent.Duration);
                Wait(b,108-accent.Duration); Expect(b,null,0);
            }
            b=Room(); b.Tick(new CombatCommand(ward:true)); Wait(b,107); b.HitProbe();
            Expect(b,Signal.GuardSuccess,0); b.Tick(default); Expect(b,null,0);
            b=Room(); b.Tick(new CombatCommand(basicAttack:true,chase:true,@break:true,guard:true));
            Expect(b,Signal.StoneSummon,0);
            for(int i=0;i<4;i++)
            {
                var held=(SummonHold)(1<<i);
                b=Room(); b.Summon.Bond=100;
                b.Summon.Remaining[Math.Max(i-1,0)]=250;
                var arm=new CombatCommand(basicAttack:i==0,chase:i==1,@break:i==2,guard:i==3,held:held);
                var finish=new[]{Signal.RallyCast,Signal.EmberRenew,Signal.MistRenew,Signal.StoneRenew}[i];
                var prepare=new[]{Signal.RallyHold,Signal.EmberHold,Signal.MistHold,Signal.StoneHold}[i];
                for(int t=0;t<35;t++)
                {
                    b.Tick(t==0 ? arm : new CombatCommand(held:held));
#if J25
                    Expect(b,prepare,t);
#else
                    Expect(b,null,0);
#endif
                }
                b.Tick(new CombatCommand(held:held));
                for(int t=0;t<60;t++) { Expect(b,finish,t); b.Tick(default); }
                Expect(b,null,0);
                b.Summon.Remaining[Math.Max(i-1,0)]=250; b.Summon.Bond=100;
                b.Tick(arm); b.ClearPendingInput(); b.Tick(default); Expect(b,null,0);
                b.Tick(arm); b.Tick(default);
                Expect(b,new[]{Signal.BasicCast,Signal.EmberPursuit,Signal.MistIntercept,Signal.StoneBash}[i],0);
            }
            Console.WriteLine("PASS accepted commands, first guards, late ward, press/hold/release and cancellation");
#if J25
            foreach(var id in new[]{"drive","recall","feather","shelter"})
            {
                var skill="summoner_"+id;
                b=Room(skill);
                var request=new CombatCommand(equippedSkillId:skill);
                b.Tick(request); Expect(b,null,0);
                b.Tick(new CombatCommand(chase:true,@break:true,guard:true));
                var pose=id=="drive"?Signal.DriveCast:id=="recall"?Signal.RecallCast:id=="feather"?Signal.FeatherCast:Signal.ShelterCast;
                Timeline(b,pose,request);
                b.Tick(request); Expect(b,null,0);
            }
            Console.WriteLine("PASS J25 four unlocked skills x 60 actual ticks, missing partner and cooldown");
#endif
        }
    }
}
