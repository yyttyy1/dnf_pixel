using System;
using System.IO;
using System.Linq;
using DnfPixel.Adventure;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using static System.IO.Path;
using static DnfPixel.Expedition.ExpeditionSettlement;

static partial class Audit
{
    const string Sword = CharacterRoster.Original;
    const string Folder = "CampaignProfile";
    static ExpeditionLedger Journal(string root) => new ExpeditionLedger(Combine(root,"Expedition"));
    static Campaign Seat(string root,string id)
    {
        var roster=new CharacterRoster(root);
        if(roster.Selected!=id) roster.Select(id);
        Need(!roster.Locked && new CharacterRoster(root).Selected==id,"seat not selected");
        return new Campaign(config,roster.SavePath(id),roster.Get(id).ClassId);
    }
    static void Denied(Action attempt,string reason)
    {
        try { attempt(); }
        catch(InvalidOperationException e) when(e.Message.Contains(reason)) { return; }
        throw new InvalidDataException("accepted "+reason);
    }

    static Preferences Settings(string root, bool updated)
    {
        var expected=Preferences.Default(new ScreenMode(1366,768));
        expected.Sound.Master=updated?46:27;
        expected.Sound.Muted=updated;
        var loaded=new PreferenceStore(root).Load(default,out string notice);
        var keys=new InputSettingsStore(Combine(root,"input.json")).Load();
        Need(loaded.Equals(expected) && notice=="" && !keys.UsedDefaults && keys.Profile.GetKey(InputActionId.BasicAttack)==
            (updated?InputKey.F1:InputKey.C),"settings replaced");
        return loaded;
    }

    static void ChangeSettings(string root)
    {
        string input=Combine(root,"input.json"), audio=Combine(root,"preferences.json");
        string original=Hash(input), prefs=Hash(audio);
        var store=new PreferenceStore(root);
        var p=Settings(root,false);
        p.Sound.Muted=true; p.Sound.Master=46;
        using(File.Open(audio,FileMode.Open,FileAccess.Read,FileShare.None))
            Need(!store.Save(p,out _),"locked preferences overwritten");
        var keys=new InputRouter(new InputSettingsStore(input));
        using(File.Open(input,FileMode.Open,FileAccess.Read,FileShare.None))
            Need(keys.Assign(InputActionId.BasicAttack,InputKey.F1).Changed && keys.Unsaved,"locked input overwritten");
        Need(Hash(input)==original && Hash(audio)==prefs && keys.RetrySave() && store.Save(p,out _) &&
            Hash(input+".bak")==original && Hash(audio+".bak")==prefs,"retry did not preserve last settings");
        Settings(root,true);
    }

    // Use a separate working tree for every rejected import. Keep all incomplete staging trees for inspection.
    static void BrokenImport(string root,string src,string kind,string reason,Action<string> corrupt)
    {
        string data=Fresh(Combine(root,kind,"安装","游戏_Data")), user=Combine(root,kind,"用户");
        string old=Combine(GetDirectoryName(data),Folder);
        Clone(src,old); corrupt(old);
        string before=Tree(old);
        Denied(()=>CampaignDataFolder.Open(data,user,false),reason);
        Need(Tree(old)==before && !Directory.Exists(Combine(user,Folder)) &&
            Directory.GetDirectories(user,Folder+".backup-*").Length==0,"published failed migration");
    }

    static void Migrate(StreamWriter csv,int tier,int patterns,int stock)
    {
        string name=$"v5-L{tier}-E{patterns}-S{stock}";
        string root=Fresh(Combine("work","transfer",name));
        string data=Fresh(Combine(root,"旧版 安装","游戏_Data")), user=Combine(root,"用户");
        string old=Fresh(Combine(GetDirectoryName(data),Folder));
        var roster=new CharacterRoster(old);
        string first=roster.SavePath(Sword);
        File.Copy(Combine("..","p21","fixtures",name+".json"),first);
        File.Copy(first,first+".bak");
        string expected=ProfileCodec.Encode(roster.Preview(Sword,config));
        // Older v5 data and a later outbox coexist in this synthetic install. Never open the old
        // sword through Campaign here: doing so would generate the migration archive too early.
        var ownerA=new ExpeditionOwner(Guid.NewGuid().ToString("N"),Sword);
        File.WriteAllText(Combine(old,"expedition.id"),ownerA.PlayerId);
        SaveEnvelope.Decode(File.ReadAllText(first),out int version,out _);
        Need(version==5 && !File.Exists(first+".v5.original"),"changed legacy slot");
        bool pending=stock==1;
        string entry=Story("summoner","bridge",pending?"echo":"delivery",pending?"before":"after");
        roster.Create("青铃","summoner",f=>{
            Directory.CreateDirectory(GetDirectoryName(f));
            File.Copy(entry,f); File.Copy(entry,f+".bak");
        });
        string staff=roster.Selected;
        var b=Seat(old,staff);
        var ownerB=ExpeditionIdentity.Selected(old,b.Service);
        string input=Combine(old,"input.json");
        var keys=InputProfile.CreateDefault();
        var prefs=Preferences.Default(new ScreenMode(1366,768)); prefs.Sound.Master=27;
        Need(keys.Assign(InputActionId.BasicAttack,InputKey.C,BindingConflictResolution.Swap).Changed &&
            new InputSettingsStore(input).Save(keys) && new PreferenceStore(old).Save(prefs,out _),"settings seed");
        var journal=Journal(old);
        var seats=new[]{ownerA,ownerB};
        Need(!CommitPair(journal,name,true,true,seats,out _) && !CommitPair(journal,name,false,false,seats,out _) &&
            !Directory.Exists(Combine(old,"Expedition")),"practice paid");
        Need(CommitPair(journal,name,false,true,seats,out var tickets),"commit pair");
        bool paid=patterns==7 && !pending;
        if(paid)
        {
            Need(Resume(b.Service,ownerB,tickets[1],journal.Confirms)==ExpeditionClaim.FirstWin &&
                TryConfirm(b.Service,ownerB.PlayerId,name,tickets[1],ExpeditionClaim.FirstWin,out bool initial) && initial &&
                journal.Acknowledge(ownerB,tickets[1]),"pre-ACK");
        }
        string oldTree=Tree(old);
        if(tier==0 && paid)
        {
            BrokenImport(root,old,"bad-win","远征凭据",s=>File.AppendAllText(Directory.GetFiles(Combine(s,"Expedition"),"*.win").Single(),"!"));
            BrokenImport(root,old,"orphan","远征凭据",s=>File.Move(Directory.GetFiles(Combine(s,"Expedition"),"*.win").Single(),Combine(s,"quarantine")));
            BrokenImport(root,old,"duplicate","远征编号",s=>File.WriteAllText(Combine(s,"Characters",staff,"expedition.id"),ownerA.PlayerId));
        }
        string win=Directory.GetFiles(Combine(old,"Expedition"),"*.win").Single();
        using(File.Open(win,FileMode.Open,FileAccess.Read,FileShare.None))
            Denied(()=>CampaignDataFolder.Open(data,user,false),"旧档迁入未完成");
        Need(!Directory.Exists(Combine(user,Folder)) && Tree(old)==oldTree,"partial destination");
        string live=CampaignDataFolder.Open(data,user,false,out string notice);
        string backup=Directory.GetDirectories(user,Folder+".backup-*").Single();
        Need(notice.Contains("迁入") && Tree(live)==oldTree && Tree(backup)==oldTree,"missing legacy files");
        roster=new CharacterRoster(live);
        Need(roster.Selected==staff && !roster.Locked && roster.Count==2,"roster mismatch");
        string swordPath=roster.SavePath(Sword), magePath=roster.SavePath(staff);
        string unchanged=Disk(magePath), legacy=Disk(swordPath);
        ChangeSettings(live);
        Need(Disk(magePath)==unchanged && Disk(swordPath)==legacy,"settings changed seats");
        var a=Seat(live,Sword);
        Need(!a.Ended && a.P.level==50 && a.P.claimedRewards.Count==36 && a.P.weaponForge.level==tier &&
            a.P.echo.Bought.Count==patterns && State(a)==expected && ExpeditionIdentity.Selected(live,a.Service).Key==ownerA.Key,
            "sword identity/rights drift");
        using(Block(swordPath)) Need(!a.Service.SaveNow(out _) && State(a)==expected && Disk(swordPath)==legacy,"v5 lock");
        Need(a.Service.SaveNow(out var why),why);
        Need(Hash(swordPath+".v5.original")==Hash(first) && File.GetAttributes(swordPath+".v5.original").HasFlag(FileAttributes.ReadOnly),"archive drift");
        journal=Journal(live);
        Need(!journal.Acknowledge(ownerA,tickets[1]) &&
            Resume(a.Service,ownerA,tickets[1],journal.Confirms)==ExpeditionClaim.Rejected &&
            Resume(a.Service,ownerB,tickets[1],journal.Confirms)==ExpeditionClaim.Rejected,"cross-seat payment");
        Claim(live,name,ownerA,tickets[0],false);
        Need(unchanged==Disk(magePath),"sword spent staff");
        string swordFinal=Disk(swordPath);
        b=Seat(live,staff);
        Need(b.EchoPending==pending && b.Ended==paid && ExpeditionIdentity.Selected(live,b.Service).Key==ownerB.Key,
            "staff identity/rights drift");
        if(pending)
        {
            Need(Resume(b.Service,ownerB,tickets[1],journal.Confirms)==ExpeditionClaim.Retry && Disk(magePath)==unchanged,
                "skipped pending echo");
            b.Confirm();
            Need(!b.Pending && State(b)==ProfileCodec.Encode(SaveEnvelope.Decode(
                File.ReadAllText(Story("summoner","bridge","echo","after")),out _,out _)),"echo recovery drift");
        }
        Claim(live,name,ownerB,tickets[1],paid);
        Need(Disk(swordPath)==swordFinal && !CommitPair(journal,name,false,true,seats,out _),"reissued pair");
        journal.ValidateMigration();
        string current=Tree(live);
        Need(CampaignDataFolder.Open(data,user,false,out notice)==live && notice.Contains("未合并") &&
            Tree(live)==current && Directory.GetDirectories(user,Folder+".backup-*").Single()==backup,"legacy overwrote live");
        Settings(live,true);
        // Restore the whole historical tree in a separate location. No v6 writes touch this copy.
        string rollback=Combine(root,"回退",Folder);
        Clone(backup,rollback);
        var previous=new CharacterRoster(rollback);
        var outbox=Journal(rollback);
        outbox.ValidateMigration();
        Settings(rollback,false);
        Need(!previous.Locked && previous.Selected==staff && ProfileCodec.Encode(previous.Preview(Sword,config))==expected &&
            previous.Preview(staff,config).world.worldFlags.Contains(TrialGate.CompletionFlag)==paid &&
            outbox.Pending(name,ownerA)==tickets[0] && outbox.Pending(name,ownerB)==(paid?null:tickets[1]) &&
            Tree(rollback)==oldTree && Tree(old)==oldTree && Tree(backup)==oldTree && Tree(live)==current,"rollback crossed trees");
        csv.WriteLine($"{name},{tier},{patterns},{stock},{(paid?1:0)},{(pending?1:0)},90+0,50,36,2,46-muted,F1,original");
        Console.WriteLine("PASS "+name);
    }

    static void Claim(string root,string run,ExpeditionOwner owner,string ticket,bool paid)
    {
        var journal=Journal(root);
        var g=Seat(root,owner.CharacterId);
        var s=g.Service;
        string path=s.StorageDescription, before=State(g), disk=Disk(path);
        Need(journal.Pending(run,owner)==(paid?null:ticket) && g.Ended==paid,"lost pending receipt");
        if(!paid)
        {
            using(Block(path)) Need(Resume(s,owner,ticket,journal.Confirms)==ExpeditionClaim.Retry &&
                !TryConfirm(s,owner.PlayerId,run,ticket,ExpeditionClaim.FirstWin,out _),"locked receipt issued");
            Need(State(g)==before && Disk(path)==disk && journal.Undelivered(owner).Single()==ticket,"failed credit lost");
            Need(Resume(s,owner,ticket,journal.Confirms)==ExpeditionClaim.FirstWin,"missing award");
            var p=g.P.Clone();
            Need(p.world.claimedWorldRewards.Remove(ExpeditionReceipt.Read(ticket).ClaimKey) &&
                p.world.worldFlags.Remove(TrialGate.CompletionFlag) && ProfileCodec.Encode(p)==before,"extra payment");
            string ack=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(ExpeditionOwner.Utf8.GetBytes(ticket)))+".ack";
            using(Block(Combine(root,"Expedition",ack)))
                Need(!journal.Acknowledge(owner,ticket) && journal.Pending(run,owner)==ticket,"lost blocked ACK");
            disk=Disk(path);
        }
        var again=Seat(root,owner.CharacterId);
        journal=Journal(root);
        var outcome=Resume(again.Service,owner,ticket,journal.Confirms);
        Need(outcome==ExpeditionClaim.AlreadyCompleted && TryConfirm(again.Service,owner.PlayerId,run,ticket,outcome,out bool first) &&
            first && journal.Acknowledge(owner,ticket) && journal.Acknowledge(owner,ticket) && !journal.Undelivered(owner).Any() &&
            again.Ended && State(g)==State(again) && Disk(path)==disk,"duplicate or stale ACK");
    }
}
