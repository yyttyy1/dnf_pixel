using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using M4.SoloTrial;
using static DnfPixel.Input.InputActionId;
using static DnfPixel.Combat.SwordForms;

// J25/Trial prefix: only required world evidence is seeded. Gates, trial, timing,
// equipment and chapter commands run through the real services and adapters.
static class SoloCheck
{
    static int checks;
    static void Need(bool ok,string msg) { if (!ok) throw new Exception(msg); checks++; }
    static void Play(CombatConfig cfg,string id)
    {
        var file=Path.GetFullPath("synthetic/solo-"+(id??"original")+".json");
        var game=new Campaign(cfg,file,"swordsman");
        Need(game.Service.TryCommitAtomic(p=>{
            p.world.worldFlags.AddRange(new[]{"choice:C2-A","choice:C3-B","choice:C4-A"});
            foreach(var row in CampaignTables.Ledger.Where(x=>x.Required==1))
            {
                game.Service.AddExperience(p,row.XP);
                p.claimedRewards.Add(row.RewardId);
                if(row.Kind=="encounter") p.world.worldFlags.Add(row.Trigger);
            }
            return null;
        },out string reason),reason);
        Need(game.SetSkill(SkillSlotF,null,"swordsman_whirlwind"),"old equip");
        if(id!=null) Need(game.SetSkill(SkillSlotH,null,id),"new equip");
        game=new Campaign(cfg,file,"swordsman");
        game.Refresh();
        var t=game.Trial;
        Need(game.StartSoloTrial() && t.Build.attackScale==1 && t.Hp==100 && t.Mp==100,"admission");
        Need(!game.SetSkill(SkillSlotG,null,Arc),"trial lock");
        string original=File.ReadAllText(file);
        var pilot=new TrialInputs("guard");
        int cast=-1, hit=-1,seen=0; float mp=0,hp=0;
        var detached=t.EquippedSkills; detached[2]="swordsman_parry";
        for(int k=1;k<=5000 && game.Running;++k)
        {
            seen|=1<<t.Step;
            var input=pilot.Next(t);
            var request=game.Command(0,0,key=>key==SkillSlotH || key==SkillSlotF);
            Need(request.EquippedSkillId==null,"original not enabled in trial");
            if (t.Step!=5 || t.LocalTick<60)
            {
                Need(request.ThirdSkillId==null && t.FormId==null,"early key visible");
                // Injection on every earlier beat must not precharge a form, cut drain, or pay MP.
                game.Tick(new CombatCommand(input.Horizontal,input.Depth,input.BasicAttack,input.Chase,input.Break,
                    input.Guard,input.Jump,thirdSkillId:id??Arc));
                Need(t.FormId==null,"forged early input");
                continue;
            }
            Need(request.ThirdSkillId==id,"snapshot drift");
            if(t.LocalTick==94)
            {
                float oldMp=t.Mp;
                game.Tick(new CombatCommand(equippedSkillId:id??Arc,thirdSkillId:id==Arc?Lift:Arc));
                Need(t.Mp==oldMp && t.FormId==null,"forged swapped slot");
            }
            else if(id!=null && t.LocalTick==114)
            {
                mp=t.Mp; hp=t.BossHp; cast=k;
                game.Tick(game.Command(1,0,key=>key==SkillSlotH));
                Need(t.FormId==id && mp-t.Mp==cfg.Skill(id).mp,"start/fee");
            }
            else
            {
                if (cast>0 && k-cast<65) input=new CombatCommand(k-cast<=24?-1:0);
                game.Tick(input);
                if(cast>0 && hit<0 && t.BossHp<hp)
                {
                    hit=k-cast+1;
                    Need(hit==(id==Lift?12:23) && hp-t.BossHp==(id==Lift?12:20),"core damage/tick");
                    Need(t.FormCooldown(id)>0 && t.Facing==1 && t.VisualSegment=="strike","cooldown/face");
                }
            }
        }
        Need(seen==63 && game.Cleared && t.BossHp==0 && (id==null || hit>0),"trial not cleared: "+t.Failure);
        Need(original==File.ReadAllText(file) && !game.Ended,"unconfirmed victory grant");
        Console.WriteLine($"core {id??"original"}: all 6 stages cleared in {t.Elapsed} ticks, impact {hit}, pending confirmation");
    }
    static void Main()
    {
        var cfg=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions{IncludeFields=true});
        Directory.CreateDirectory("synthetic");
        foreach(var id in new[]{null,Lift,Arc}) Play(cfg,id);
        Console.WriteLine("PASS "+checks);
    }
}
