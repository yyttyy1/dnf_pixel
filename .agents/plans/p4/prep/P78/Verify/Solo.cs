using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using static DnfPixel.Combat.SwordForms;

static class Solo
{
    static void Require(bool ok, string reason) { if (!ok) throw new Exception(reason); }

    static void Main()
    {
        var cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllBytes("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields=true });
        foreach (string id in new[] {Lift,Arc})
            for (int i=0;i<3;i++) Fight(cfg,id,i);
    }

    static void Fight(CombatConfig cfg,string id,int slot)
    {
        var path = Path.GetFullPath(id+slot+".json");
        var profile = RaidProfiles.Create(new ProgressionCatalog(cfg),"swordsman","C");
        new ProfileStorage(path).Save(profile);
        var game = new Campaign(cfg,path);
        var key = Campaign.Slots[slot];
        var prior = game.P.skillLoadout.Resolve(key,game.Service.CreateBuild());
        Require(game.SetSkill(key,prior,id),game.Message);
        game = new Campaign(cfg,path);
        Require(game.StartSoloTrial(),"admission: "+game.Message);
        var t = game.Trial;
        Require(!game.SetSkill(key,id,prior),"loadout changed in room");
        t.EquippedSkills[slot] = null;
        for (int i=0;game.Running && i<6000;i++) game.Tick(default);
        Require(game.Defeated,"no idle loss");
        game.Retry();
        Require(t.Elapsed==0 && t.Mp==100 && t.EquippedSkills[slot]==id,"reset");
        int seen=0,cast=-1,hit=-1,frame=-1,face=0;
        bool denied=false;
        while (game.Running && t.Elapsed<8000)
        {
            var f=t.Sample;
            var seat=f.Seats.Single();
            seen |= 1<<t.Step;
            var input=RaidPilot.Next(f,0).Combat;
            var mp=t.Mp;
            if (t.Step!=5 || t.LocalTick<f.OpenTick)
            {
                Require(t.FormSlot(slot)==null && t.FormId==null,"early form");
                input = new CombatCommand(input.Horizontal,input.Depth,input.BasicAttack,input.Chase,input.Break,
                    input.Guard,input.Jump,id,id,id);
            }
            else if (cast<0 && Math.Abs(t.X-t.TargetX)<=90 && Math.Abs(t.Y-t.TargetY)<=22 &&
                     t.Action==CombatAction.None && mp>=cfg.Skill(id).mp && f.PulseIn>70)
            {
                Require(t.FormSlot(slot)==id,"wrong locked slot");
                if (!denied)
                {
                    game.Tick(new CombatCommand(equippedSkillId:slot==0?null:id,secondSkillId:slot==1?null:id,thirdSkillId:slot==2?null:id));
                    Require(t.FormId==null && t.Mp==mp,"forged slot");
                    denied=true;
                    continue;
                }
                face=Math.Sign(t.TargetX-t.X);
                input=game.Command(face,0,k=>k==key);
                cast=t.Elapsed;
            }
            else if (cast>=0 && hit<0) input = new CombatCommand(-face);
            game.Tick(input);
            if (cast>=0 && t.Elapsed==cast+1) Require(t.FormId==id && mp-t.Mp==cfg.Skill(id).mp,"cast cost");
            if (t.FormId!=null)
            {
                var active=t.Sample.Seats.Single();
                Require(active.FormId==id && active.Facing==face && t.FormCooldown(id)>0,"cast drift");
                Require(SwordFormPose.TryFrame(active.FormId,active.FormSegment,active.FormProgress,out frame),"pose missing");
                if (f.BossHp>t.BossHp)
                {
                    Require(hit<0 && f.BossHp-t.BossHp==(id==Lift?12:20),"bad hit");
                    hit=t.Elapsed-cast;
                    Require(hit==(id==Lift?12:23) && frame==(id==Lift?8:11),"wrong pose");
                }
            }
        }
        var last=t.Sample.Seats.Single();
        Require(hit>0 && seen==63 && game.Cleared && t.PendingEndingId!=null && !game.Ended &&
            last.LiftContacts+last.ArcContacts==1,$"ending: {seen} {hit} {t.Failure}");
        game.Confirm();
        var loaded=new Campaign(cfg,path);
        Require(loaded.Ended && loaded.P.skillLoadout.Resolve(key,loaded.Service.CreateBuild())==id,"reload");
        Console.WriteLine($"PASS {id} {key}: retry, 6 phases, wrong slot denied, hit={hit}, contacts=1, ending reloaded");
    }
}
