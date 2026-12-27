using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
#if SIDES
using DnfPixel.SideAdventures;
using static DnfPixel.SideAdventures.SideActivity;
using static DnfPixel.SideAdventures.SideResult;
#endif
using static System.IO.Path;

static class Replay
{
    static CombatConfig config;
    static string root, install, user, action;
    static int checks;
#if BEFORE
    static int Version => 15;
#else
    static int Version => CampaignDataFolder.ReaderVersion;
#endif
    static void Need(bool ok, string label)
    {
        if (!ok) throw new Exception(label);
        checks++;
    }
    static void Reject(Action op, string label)
    {
        try { op(); }
        catch (Exception e) when (e is IOException || e is InvalidDataException || e is InvalidOperationException)
        { Need(true,label); return; }
        throw new Exception(label);
    }
    static FileStream Block(string path) => new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.None,1,FileOptions.DeleteOnClose);
    static CharacterRoster Roster => new CharacterRoster(root);
    static string Other => Roster.Slots.Single(s=>s.Id!="default").Id;
    static ExpeditionLedger Ledger => new ExpeditionLedger(Combine(root,"Expedition"));
    static string Save(string id) => Roster.SavePath(id);
    static string[] Slots(Campaign c) => c.P.skillLoadout.Snapshot(c.Service.CreateBuild());
    static Campaign Read(string id)
    {
        var c = new Campaign(config,Save(id),Roster.Get(id).ClassId);
#if SIDES
        c.Sides = new SideStore(c.Service,id,Version);
#endif
        return c;
    }
    static ExpeditionOwner Owner(string id) => new ExpeditionOwner(File.ReadAllText(Combine(GetDirectoryName(Save(id)),"expedition.id")),id);
    static string Open() => CampaignDataFolder.Open(install,user,false);
    static string Boot()
    {
        root=Open();
#if BOOK
        string backup = CampaignDataFolder.UpgradeAdventures(root,config,Version);
        var active = new Campaign(config,Save(Roster.Selected),Roster.Get(Roster.Selected).ClassId);
        CampaignDataFolder.MarkFirstCampaign(root,Version);
#if SIDES
        active.Sides = new SideStore(active.Service,Roster.Selected,Version);
#endif
        return backup;
#else
        Read(Roster.Selected);
        return null;
#endif
    }

    static void Seed()
    {
        root=Directory.CreateDirectory(Combine(GetDirectoryName(install),"CampaignProfile")).FullName;
        var roster=Roster;
        foreach (var job in new[]{"swordsman","summoner"})
        {
            bool mage=job=="summoner";
            if (mage) roster.Create("暮潮",job,file=>ExpeditionFixture.Open(config,root,new ExpeditionOwner("seed",GetFileName(GetDirectoryName(file))),job));
            else ExpeditionFixture.Open(config,root,new ExpeditionOwner("seed","default"),job);
            string id=roster.Selected;
            var c=Read(id);
            var chosen=new[]{0,1,2}.Select(i=>c.SkillChoices[mage?i:i*2].skill.id).ToArray();
            Need(c.P.level==50 && c.P.claimedRewards.Count==36 && c.P.inventory.Count>0,"four chapters");
            for(int i=0;i<3;i++) Need(c.SetSkill(Campaign.Slots[i],null,chosen[i]),"legacy loadout");
            // These are fixture flags, not combat wins. The reader is the real HuntCampaign.
            Need(c.Service.TryCommitAtomic(p=>{
                for(int i=1;i<=(mage?2:4);i++) p.unlockedFeatures.Add("cosmetic.side_hunt."+i);
                return null;
            },out _),"seed medals");
            var wardrobe=new WardrobeStore(Save(id));
            wardrobe.Load(out _); wardrobe.Save(new WardrobeLook(mage?2:1,mage?5:2));
            Need(c.Marks.Save(mage?2:0),"save bounty");
            var owner=ExpeditionIdentity.Selected(root,c.Service);
            var peer=new ExpeditionOwner(Guid.NewGuid().ToString("N"),"default");
            Need(ExpeditionSettlement.CommitPair(Ledger,job,false,true,new[]{owner,peer},out var tickets),"victory");
            if (!mage)
            {
                Need(Pay(c,owner,tickets[0])==ExpeditionClaim.FirstWin,"first win");
                Need(c.Service.SaveNow(out _),"keep reward in both copies");
            }
        }
        roster.Rename("default","暮山");
        roster.Rename(Other,"归客");
        roster.Rename("default","暮潮"); // same display name as the old mage, independent stable IDs
        Validate();
    }
    static ExpeditionClaim Pay(Campaign c,ExpeditionOwner owner,string ticket)
    {
        var result=ExpeditionSettlement.Resume(c.Service,owner,ticket,Ledger.Confirms);
        var receipt=ExpeditionReceipt.Read(ticket);
        Need(ExpeditionSettlement.TryConfirm(c.Service,owner.PlayerId,receipt.RunId,ticket,result,out bool first) && first,"reread receipt before ACK");
        Need(Ledger.Acknowledge(owner,ticket),"ACK");
        return result;
    }
    static void Validate()
    {
        Need(Roster.Slots.Count==2 && Roster.Get("default").Name=="暮潮" && Roster.Get(Other).Name=="归客","independent names");
        foreach (var id in new[]{"default",Other})
        {
            var c=Read(id);
            bool mage=id==Other;
            Need(mage==c.Summoner && c.P.level==50 && c.P.claimedRewards.Count==36 && c.P.inventory.Count>0,"job and ledger");
            Need(c.HasSeal(1) && c.HasSeal(2) && c.HasSeal(3)!=mage && c.HasSeal(4)!=mage,"stable hunt seals");
            Need(c.Marks.Claimed(mage?2:0) && !c.Marks.Claimed(mage?0:2),"bounty sidecar");
            Need(new WardrobeStore(Save(id)).Load(out _).Tone==(mage?5:2),"wardrobe skin");
            Need(Slots(c).Distinct().Count()==3 && Slots(c).All(x=>x!=null),"three equipped skills");
            Need(!c.HasJournalPin && c.ReadJournal().Tasks.Any(t=>t.Done && t.Id.StartsWith("medal:")),"read-only journal");
            var owner=Owner(id);
            Need(owner.CharacterId==id && Ledger.Undelivered(owner).Count()==(c.Ended?0:1),"expedition outbox");
            Need(c.P.world.claimedWorldRewards.Count(x=>x.StartsWith("expedition.v1."))==(c.Ended?1:0),"unique world claim");
        }
    }

#if BOOK
    static void Learn()
    {
        var c=Read(Other);
        var book=c.Book;
        var old=Slots(c);
        var next=c.SkillChoices[1].skill.id;
        Need(next=="summoner_return_arc" && !c.P.unlockedSkills.Contains(next),"no auto study");
        book.Review(1);
        using (Block(Save(Other)+".writer")) Need(book.Study && !book.Confirm(),"locked study");
        Need(old.SequenceEqual(Slots(Read(Other))),"preserve old layout");
        book.Review(1);
        Need(book.Study && book.Confirm() && !book.Confirm(),"explicit study once");
        Need(Slots(Read(Other)).SequenceEqual(new[]{next,old[1],old[2]}),"one slot changed");
    }
#endif

#if SIDES
    static string RunId() => Guid.NewGuid().ToString("N");
    static void Event()
    {
        var c=Read(Other);
        var s=c.Sides;
        Need(!Read("default").Sides.State.FerryLamp && !Read("default").Sides.State.MirrorBadge,"other seat clean");
        if (Version==13)
        {
            Need(s.FinishSolo(MirrorHall,RunId(),true,false)==Rejected,"future side rejected");
            using (Block(Save(Other)+".writer"))
            {
                Need(s.FinishSolo(MistCrossing,RunId(),true,false)==Retry && s.Pending && !s.State.FerryLamp,"persist pending");
                Need(!c.TrackJournal("medal:watcher_guard") && !c.SetSkill(Campaign.Slots[0],Slots(c)[0],null),"journal and skill lock");
                Reject(()=>Roster.Select("default"),"switch blocked");
                Reject(()=>Roster.CreateCampaign("候客","swordsman",config),"creation blocked");
            }
        }
        if (Version==14)
        {
            Need(c.Pending && !s.State.FerryLamp && !s.State.QingTang06A,"transfer pending to next version");
            c.Confirm();
            Need(!c.Pending && s.State.FerryLamp && s.FinishSolo(MistCrossing,RunId(),true,false)==AlreadyApplied,"resume original request");
            Need(s.FinishSolo(LanternWalk,RunId(),true,false)==Applied && s.State.Scene==LanternScene.Off,"festival unlock");
            using (Block(Save(Other)+".writer")) Need(s.Choose(LanternScene.CopperLeaf,true)==Retry && !s.State.QingTang06A,"no preview commit");
            Need(s.Choose(LanternScene.PaperKite,true)==Applied,"confirmed changed scene");
            Need(Slots(c)[0]=="summoner_return_arc","loadout survived lantern");
        }
        if (Version==15)
        {
            bool skipped=action=="jump";
            Need(s.State.FerryLamp!=skipped && s.State.LanternUnlocked!=skipped && s.State.QingTang06A!=skipped &&
                s.State.Scene==(skipped?LanternScene.Off:LanternScene.PaperKite),"prior activities never inferred");
            Need(Slots(c)[0]==(skipped?"summoner_drive":"summoner_return_arc"),"original or studied build");
            Need(!s.State.MirrorBadge && s.FinishSolo(MirrorHall,RunId(),true,true)==Rejected &&
                s.FinishSolo(MirrorHall,RunId(),true,false)==Applied,"single-player mirror");
            var owner=ExpeditionIdentity.Selected(root,c.Service);
            string ticket=Ledger.Undelivered(owner).Single();
            Need(ExpeditionSettlement.Resume(c.Service,Owner("default"),ticket,Ledger.Confirms)==ExpeditionClaim.Rejected,"wrong expedition seat");
            using (Block(Save(Other)+".writer")) Need(ExpeditionSettlement.Resume(c.Service,owner,ticket,Ledger.Confirms)==ExpeditionClaim.Retry &&
                !c.Ended && Ledger.Undelivered(owner).Single()==ticket,"J29 lock preserves ticket");
            Need(Pay(c,owner,ticket)==ExpeditionClaim.FirstWin,"original J29 ticket");
            Need(Pay(Read(Other),owner,ticket)==ExpeditionClaim.AlreadyCompleted,"J29 replay");
            Need(Read(Other).Sides.FinishSolo(MirrorHall,RunId(),true,false)==AlreadyApplied,"shared mirror flag");
            Roster.Select("default");
            Need(Read("default").Ended && !Read("default").Sides.State.MirrorBadge,"switch to sword");
            Roster.Select(Other);
            Need(Read(Other).Sides.State.MirrorBadge && Read(Other).Ended,"return to mage");
        }
    }
#endif

    static void Main(string[] args)
    {
        var here = new DirectoryInfo(".");
        if (here.Name!="Project" || here.Parent.Parent.Parent.Name!="p4-prep-p89" ||
            !here.Parent.Parent.Name.StartsWith("run-") || args.Length!=2 || args[1].Any(x=>!char.IsAsciiLetterOrDigit(x)))
            throw new Exception("private test folder only");
        action=args[0];
        string location=Combine(here.Parent.Parent.FullName,"synthetic",args[1]);
        install=Directory.CreateDirectory(Combine(location,"安装","Data")).FullName;
        user=Combine(location,"用户");
        root=Combine(user,"CampaignProfile");
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions { IncludeFields=true });
        if (action=="seed") Seed();
        else if (action=="stale")
        {
            Boot();
            var first=Read("default");
            var second=Read(Other);
            File.WriteAllText(Combine(root,"adventures.version"),"v15");
            foreach(var c in new[]{ first,second })
                Need(!c.Service.TryCommitAtomic(p=>{ p.gold++;return null; },out _),"old process overwrote a newer directory");
        }
        else if (action=="reject") Reject(()=>Boot(),"expected rejection");
        else if (action=="recover")
        {
            root=Open();
            Need(ProfileRecovery.Capture(Save(Other),Roster.CatalogFor(Other,config))!=null,"J20 recovery available");
        }
        else if (action=="block")
        {
            using (Block(Save("default")+".writer")) Reject(()=>Boot(),"inactive writer");
            using (Block(root+".upgrade.lock")) Reject(()=>Boot(),"simultaneous migration");
            using (File.Open(Save(Other)+".bak",FileMode.Open,FileAccess.ReadWrite,FileShare.None)) Reject(()=>Boot(),"exclusive backup");
        }
        else if (action=="legacy")
        {
            var p=new ProfileStorage(Save(Other)).Load();
            Need(p.Status==ProfileLoadStatus.RecoveredBackup,"V11 silently fell back to an obsolete backup");
        }
        else
        {
            string archive=Boot();
            if (action=="new") Need(archive==null && Read("default").P.level==1,"first launch");
            else
            {
                Need((action=="migrate")== (archive!=null),"unexpected version publication");
                Validate();
#if BOOK
                if (action=="study") Learn();
#endif
#if SIDES
                if (action=="event" || action=="jump") Event();
                if (action=="pending")
                {
                    var c=Read(Other);
                    using (Block(Save(Other)+".writer"))
                    {
                        Need(c.Pending && c.Sides.Retry()==Retry && !c.Sides.State.FerryLamp,"reboot retains request");
                        c.Leave(); Need(c.Pending,"cannot abandon");
                    }
                }
#endif
                Validate();
            }
        }
        Console.WriteLine($"PASS\tV{Version}\t{args[1]}\t{action}\t{checks}");
    }
}
