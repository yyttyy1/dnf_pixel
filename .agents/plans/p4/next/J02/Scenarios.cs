using System;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;

public sealed partial class RescueProbe
{
    static readonly Dictionary<string,(RescueProbe original,string file,string node)> entries=new();
    J02 trace;
    public static void InitJ02(string folder) => J02.Init(folder);
    void StartTrace()
    {
        var b=g.Battle;
        if (trace!=null || !b.EncounterId.EndsWith("-04",StringComparison.Ordinal)) return;
        trace=new J02(g,name,"natural",way);
        string key=name.Split('-')[0]+"-"+(b.EncounterId=="C1-04" ? way : b.EncounterBranch);
        if (entries.ContainsKey(key)) return;
        string copy=Path.Combine(J02.Dir,key+".entry");
        File.Copy(path,copy);
        entries.Add(key,(this,copy,b.EncounterId));
    }
    void Before(InputKey key,int x,int y) => trace?.Before(key,x,y);
    void After()
    {
        trace?.After();
        if (trace?.Mode=="natural" && !g.Running)
        {
            trace.Finish(g,g.Defeated ? "defeat" : "victory");
            trace=null;
        }
    }
    public static void Cases()
    {
        Console.WriteLine("Captured "+entries.Count+" boss checkpoints");
        foreach (var entry in entries)
        {
            var (src,copy,node)=entry.Value;
            string key=entry.Key;
            var modes=new List<string>{"fast","idle","counter","evade","break","cross"};
            if (node=="C1-04")
            {
                modes.AddRange(new[]{"edge","wall","edgeR","wallR","quake"});
                if (src.way=="clock") modes.Add("tower");
            }
            if (node=="C2-04") modes.Add("guard");
            if (key.StartsWith("flow-")) modes=new List<string>{"fast"};
            foreach (string mode in modes)
            {
                var test=new RescueProbe(src.config,J02.Dir,src.way,key+"-"+mode,src.operations);
                File.Copy(copy,test.path,true);
                test.g=null;
                test.Load();
                if (node=="C1-04" && key.StartsWith("chase-"))
                {
                    var s=test.g.Service;
                    test.Check(s.Craft("tempered_blade",key+"-craft").Ok,"blade craft");
                    test.Check(s.Equip(test.P.inventory.Single(i=>i.itemId=="tempered_blade").instanceId,"weapon").Ok,"blade equip");
                    test.Load();
                }
                if (mode=="tower")
                {
                    test.confirm=InputKey.Q;
                    test.Check(test.keys.Assign(InputActionId.Interact,test.confirm).Changed,"rebind");
                    test.Load();
                }
                test.Choose(node);
                test.Check(test.g.Running && test.g.Battle.EncounterId==node,"checkpoint start");
                string result=test.Attempt(mode);
                if (mode=="idle")
                {
                    test.Check(test.g.Defeated,"idle should lose");
                    test.Press(InputKey.R);
                    test.Check(test.g.Running && test.g.Battle.Hp==test.g.Battle.MaxHp,"retry");
                    test.Check(result==test.Attempt("retry"),"different replay");
                }
            }
        }
    }
    string Attempt(string mode)
    {
        var b=g.Battle;
        trace=new J02(g,name,mode,way);
        int before=XP;
        bool idle=mode=="idle" || mode=="retry";
        for (int t=0;t<24000 && g.Running;t++)
        {
            var boss=b.Enemies.Single(e=>e.Definition.kind=="boss");
            if (idle) Press();
            else if (mode=="fast") Fast(t,b,boss);
            else if (boss.Phase<2)
            {
                if ((mode=="edge" || mode=="wall") && t<750) Press(x:-1);
                else if ((mode=="edgeR" || mode=="wallR") && t<910) Press(x:1);
                else Pilot(t);
            }
            else if (mode=="cross") { if (t>0) break; }
            else Play(b,boss,mode);
            if (idle || mode=="fast") continue;
            if (mode=="break" || mode=="tower")
            {
                if (trace.moves.Any(m=>m.phase==2 && m.cancel!=null && m.end>0)) break;
            }
            else if (mode=="quake")
            {
                if (trace.moves.Any(m=>m.kind=="quake" && m.end>0)) break;
            }
            else if (trace.moves.Any(m=>m.Special && m.end>0)) break;
            if (t>=5200) break;
        }
        bool hidden=P.claimedRewards.Contains(Hidden);
        if (!idle && b.EncounterId=="C1-04")
        {
            Check(hidden==(trace.wall>0) && hidden==g.First.HiddenEventResolved,"wall and claim");
            if (hidden) Check(XP==before+80 && P.world.facilities.Any(f=>f.id=="town.lamp" && f.state=="all_lit"),"rescue state");
        }
        var result=trace.Finish(g,g.Defeated ? "defeat" : g.Cleared ? "victory" : "sample-stop");
        trace=null;
        if (mode is "edge" or "edgeR" or "counter" or "wall" or "wallR" or "tower")
        {
            if (g.InRoom) g.Leave();
            Load();
            Check(P.claimedRewards.Contains(Hidden)==hidden,"reload lost event");
        }
        return result;
    }
    void Fast(int tick,BattleSimulation b,CombatEnemy boss)
    {
        if (b.Enemies.Any(e=>e.IsAlive && e!=boss)) {Pilot(tick); return;}
        int face=Math.Sign(boss.X-b.X);
        if (b.CanChase) {Press(InputKey.A,face); return;}
        if (Math.Abs(boss.X-b.X)<=100 && Math.Abs(boss.Y-b.Y)<20 && b.Action==CombatAction.None)
        {
            foreach (var skill in new[]{("swordsman_edge_storm",InputKey.G),("swordsman_skyfall",InputKey.H),("swordsman_whirlwind",InputKey.F)})
            {
                if (b.GetSkillAvailability(skill.Item1)!=SkillAvailability.Ready) continue;
                Press(skill.Item2,face);
                return;
            }
        }
        Pilot(tick);
    }
    void Play(BattleSimulation b,CombatEnemy e,string mode)
    {
        static int To(float v,float target,float eps=2) => Math.Abs(v-target)<=eps ? 0 : Math.Sign(target-v);
        int x=To(b.X,e.X,45), y=To(b.Y,e.Y,6), face=Math.Sign(e.X-b.X);
        int sidestep=e.Y>503 ? -1 : 1;
        if (mode=="tower" && e.IsWarning && g.First.BellAvailable) {Press(confirm); return;}
        if (mode=="break" || mode=="tower")
        {
            if (e.IsInterruptible && Math.Abs(b.X-e.X)<95 && y==0 && b.BreakCooldownMs<=0)
                Press(InputKey.S,face);
            else Press(x:x,y:y);
            return;
        }
        switch (b.EncounterId)
        {
            case "C1-04":
                if (b.BellStep==GateBellStep.Quake) Press(x:b.BellFissureX<600 ? 1 : -1);
                else if (b.BellStep==GateBellStep.Locked) Press(y:sidestep);
                else if (b.BellStep==GateBellStep.Lure)
                    Press(x:mode is "edge" or "wall" ? -1 : mode is "edgeR" or "wallR" ? 1 : 0,
                        y:mode is "edge" or "edgeR" or "counter" ? To(b.Y,b.BellY) : 0);
                else Press();
                break;
            case "C2-04":
                if (mode=="evade")
                {
                    if (b.MineVenting) Press(y:b.MineInnerVent ? sidestep : To(b.Y,e.TargetY));
                    else Press(y:e.IsWarning || e.IsAttacking ? sidestep : 0);
                }
                else if (b.MineVenting && e.IsWarning && e.StateDurationMs-e.StateMs < (mode=="guard" ? 55 : 225))
                    Press(mode=="guard" ? InputKey.D : InputKey.C,mode=="guard" ? face : 0);
                else Press();
                break;
            case "C3-04":
                if (mode=="evade") Press(y:b.RiftBranch=="C3-A" ? -1 : 1);
                else if (b.RiftStamp && b.RiftSealed) Press(x:b.RiftAimX>600 ? -1 : 1);
                else if (e.CurrentAttack?.id=="rift_flash" && e.IsWarning) Press(y:e.TargetY>503 ? -1 : 1);
                else Press(x:x,y:y);
                break;
            default:
                if (!b.CourtEchoPending) Press();
                else if (mode=="evade") Press(x:b.CourtDialX>b.CourtEchoX ? -1 : 1);
                else Press(x:To(b.X,b.CourtDialX),y:To(b.Y,b.CourtDialY));
                break;
        }
    }
}
