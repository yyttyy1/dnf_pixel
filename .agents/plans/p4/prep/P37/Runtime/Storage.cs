using System;
using System.IO;
using System.Linq;
using System.Text.Json.Nodes;
using DnfPixel.Adventure;
using DnfPixel.Progression;
using DnfPixel.World;
using static System.IO.Path;
using static DnfPixel.Adventure.CampaignTables;

namespace P37
{
    internal sealed partial class Journey
    {
        // Construct the historical *input* from a controlled journey. Never downgrade a live tree.
        void Upgrade(string delivery,int chapter)
        {
            string id=$"C{chapter}-upgrade";
            var start=Read(FileAt(delivery,"before"));
            var raw=JsonNode.Parse(State(start)).AsObject();
            raw.Remove("classId");
            (int level,int threshold)=new[]{(9,1460),(34,16319),(63,42062),(88,73493)}[chapter-1];
            raw["level"]=level;
            raw["experience"]=XP(start.P)-threshold;
            string old=SaveEnvelope.Create(raw.ToJsonString(),5);
            Write(FileAt(id,"before"),old);
            Copy(FileAt(delivery,"after"),FileAt(id,"after"));
            string root=GetFullPath(Combine("work",route,id));
            string data=Directory.CreateDirectory(Combine(root,"安装","游戏_Data")).FullName;
            string origin=Write(Combine(root,"安装","CampaignProfile","save.json"),old);
            string user=Combine(root,"用户");
            string live=CampaignDataFolder.Open(data,user,false);
            string backup=Combine(Directory.GetDirectories(user,"CampaignProfile.backup-*").Single(),"save.json");
            string f=Combine(live,"save.json"), archive=f+".v5.original";
            Need(File.ReadAllText(f)==old && File.ReadAllText(backup)==old,"import mismatch");
            var g=new Campaign(config,f);
            Need(State(g)==State(start) && g.Objective==start.Objective && File.ReadAllText(f)==old,"v5 preview");
            using(Block(f)) Need(!g.Service.SaveNow(out _) && File.ReadAllText(f)==old && !File.Exists(f+".bak"),"migration lock");
            Need(g.Service.SaveNow(out var why),why);
            var migrated=Read(f);
            Need(State(migrated)==State(start) && migrated.Objective==start.Objective,"XP or quest changed");
            Step(migrated,false);
            string pair=Disk(f);
            Need(CampaignDataFolder.Open(data,user,false,out var notice)==live && notice.Contains("未合并") &&
                Disk(f)==pair && File.ReadAllText(origin)==old && File.ReadAllText(backup)==old &&
                File.GetAttributes(archive).HasFlag(FileAttributes.ReadOnly) && File.ReadAllText(archive)==old,
                "existing destination overwritten");
            string separate=Copy(backup,Scratch(id+"-rollback"));
            var rollback=new Campaign(config,separate);
            Need(State(rollback)==State(start) && File.ReadAllText(separate)==old && Disk(f)==pair,"rollback failed");
            Result(id,chapter,"upgrade",Read(f),0,$"v5 Lv{level}+{XP(start.P)-threshold} → v6 Lv{start.P.level}+{start.P.experience}");
        }

        void Damage(string delivery,int chapter)
        {
            string id=$"C{chapter}-gap";
            var intact=Read(FileAt(delivery,"before"));
            var p=intact.P.Clone();
            string node=$"C{chapter}-04";
            Need(p.world.worldFlags.Remove("clear:"+node),"no boss clear");
            string bad=Write(FileAt(id,"before"),Export(p));
            string backup=Copy(FileAt(delivery,"before"),bad+".bak");
            Copy(FileAt(delivery,"after"),FileAt(id,"after"));
            string f=Copy(bad,Scratch(id));
            Copy(backup,f+".bak");
            string pair=Disk(f);
            var g=Read(f);
            var graph=new ChapterGraph(Regions,Nodes,Ledger.Select(x=>new RewardLink{RewardId=x.RewardId,Trigger=x.Trigger}).ToArray());
            var issue=graph.Read(g.P);
            Need(issue.Main.Count==0 && issue.LockedReason.Length>0 && !g.ReadSummit().Ready && !g.CanEcho,"invalid clear accepted");
            if(chapter==1) Need(!g.First.ClaimChapter(lane,"claim:chapter_close","invalid").Ok,"C1 issued without clear");
            Need(Disk(f)==pair,"changed inconsistent pair");
            // Logical gaps may still have valid checksums. Rehearse a separately authenticated
            // pre-fault backup on another path. Do not infer a clear, award, or mutate the bad pair.
            string copy=Write(Scratch(id+"-backup"),"truncated");
            Copy(f+".bak",copy+".bak");
            Need(new ProfileStorage(copy).Load().Status==ProfileLoadStatus.RecoveredBackup,"backup ignored");
            var recovered=new Campaign(config,copy);
            Need(State(recovered)==State(intact) && intact.Objective==recovered.Objective,"backup progress");
            Step(recovered,false);
            Need(File.ReadAllText(Directory.GetFiles(GetDirectoryName(copy),"*.rejected-*").Single())=="truncated" &&
                Bytes(copy+".bak")==Bytes(backup) && pair==Disk(f),"damaged evidence lost");
            Result(id,chapter,"gap",Read(copy),0,issue.LockedReason);
            if(chapter==4) Dual(backup);
        }

        void Dual(string good)
        {
            string file=Write(Scratch("dual"),"broken-main");
            Write(file+".bak","broken-backup");
            string root=GetDirectoryName(file), pair=Disk(file);
            var roster=new CharacterRoster(root);
            var catalog=Read(good).Service.Catalog;
            Rejected<IOException>(()=>new Campaign(config,file,job));
            var offer=ProfileRecovery.Capture(file,catalog);
            Need(offer!=null && Disk(file)==pair,"no recovery offer");
            void New() => roster.CreateCampaign("隔离续玩",job,config);
            using(Block(file)) Rejected<IOException>(()=>offer.Confirm(New));
            Need(roster.Count==1 && Disk(file)==pair,"draft published");
            offer.Confirm(New);
            Rejected<InvalidOperationException>(()=>offer.Confirm(New));
            Need(roster.Count==2 && Disk(Combine(offer.ArchiveDirectory,"save.json"))==pair && Disk(file)==pair &&
                Read(roster.SavePath(roster.Selected)).P.claimedRewards.Count==0,"double loss reset original");
            string future=Write(Scratch("future"),SaveEnvelope.Create(State(Read(good)),7));
            Copy(good,future+".bak");
            string both=Disk(future);
            var g=new Campaign(config,future,job);
            Need(ProfileRecovery.Capture(future,catalog)==null && !g.Service.SaveNow(out _) && Disk(future)==both,
                "future version overwritten");
        }

        void SwitchSeats(Journey other)
        {
            foreach(int c in Enumerable.Range(1,4))
            {
                string id=$"C{c}-delivery";
                string file=Copy(FileAt(id,"before"),Scratch("seats"+c));
                string root=GetDirectoryName(file), first=Disk(file);
                var roster=new CharacterRoster(root);
                roster.Create("异席","summoner",dest=>Copy(other.FileAt(id,"before"),dest));
                string staff=roster.Selected, slot=roster.SavePath(staff);
                var g=Read(slot);
                Need(g.Walking && g.Summoner && g.Objective==Read(other.FileAt(id,"before")).Objective,"other goal");
                other.Step(g,false);
                string second=Disk(slot);
                Need(Export(Read(slot).P)==File.ReadAllText(other.FileAt(id,"after")) && Disk(file)==first,"cross-seat payment");
                roster.Select(CharacterRoster.Original);
                var reloaded=new CharacterRoster(root);
                var main=Read(reloaded.SavePath(reloaded.Selected));
                Need(main.Walking && !main.Summoner && main.Objective==Read(FileAt(id,"before")).Objective,"first goal");
                Step(main,false);
                reloaded.Select(staff);
                Need(Export(Read(file).P)==File.ReadAllText(FileAt(id,"after")) && Disk(slot)==second &&
                    new CharacterRoster(root).Selected==staff,"other seat changed");
            }
        }
    }
}
