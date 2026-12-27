using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using M4.SoloTrial;
using static DnfPixel.Expedition.ExpeditionClaim;

static class ReceiptReplay
{
    static int checks;
    static void Need(bool ok,string message) { if(!ok) throw new Exception(message); checks++; }
    static CombatConfig config;
    static void Case(string job, bool stale)
    {
        string root=Path.GetFullPath(job+(stale?"stale":"first"));
        var owner=new ExpeditionOwner(Guid.NewGuid().ToString("N"),"default");
        var peer=new ExpeditionOwner(Guid.NewGuid().ToString("N"),"default");
        var ledger=new ExpeditionLedger(Path.Combine(root,"Expedition"));
        var local=ExpeditionFixture.Open(config,root,owner,job);
        var store=new ProfileStorage(local.StorageDescription);
        Need(ExpeditionSettlement.CommitPair(ledger,"A",false,true,new[]{owner,peer},out var tickets),"host commit");
        var receipt=ExpeditionReceipt.Read(tickets[0]);
        var result=ExpeditionSettlement.Resume(local,owner,tickets[0],ledger.Confirms);
        bool Confirm() => ExpeditionSettlement.TryConfirm(local,owner.PlayerId,"A",tickets[0],result,out bool first) && first;
        Need(result==FirstWin && !new ProfileStorage(store.BackupPath).Load().Profile.world.worldFlags.Contains(TrialGate.CompletionFlag),"first persisted, backup predates victory");
        string main=File.ReadAllText(store.SavePath),backup=File.ReadAllText(store.BackupPath);
#if BEFORE
        Need(Confirm() && ledger.Acknowledge(owner,tickets[0]),"original ACK");
        File.WriteAllText(store.SavePath,"damaged");
        var recovered=store.Load();
        Need(recovered.Status==ProfileLoadStatus.RecoveredBackup && !recovered.Profile.world.worldFlags.Contains(TrialGate.CompletionFlag) &&
            !recovered.Profile.world.claimedWorldRewards.Contains(receipt.ClaimKey) && !ledger.Undelivered(owner).Any(),"reproduce lost ending");
#else
        if(stale)
        {
            var another=ExpeditionFixture.Reload(config,root,owner,job);
            Need(another.TryCommitAtomic(p=>{p.gold+=19;return null;},out _),"newer session");
            string fresh=File.ReadAllText(store.SavePath),prior=File.ReadAllText(store.BackupPath);
            Need(!Confirm() && fresh!=main && File.ReadAllText(store.SavePath)==fresh && File.ReadAllText(store.BackupPath)==prior &&
                ledger.Pending("A",owner)==tickets[0],"stale service cannot write or acknowledge");
            local=another;
        }
        else
        {
            using(File.Open(store.SavePath+".writer",FileMode.CreateNew,FileAccess.ReadWrite,FileShare.None))
                Need(!Confirm() && main==File.ReadAllText(store.SavePath) && backup==File.ReadAllText(store.BackupPath) &&
                    ledger.Pending("A",owner)==tickets[0],"write lock before ACK");
            File.Delete(store.SavePath+".writer");
            local=ExpeditionFixture.Reload(config,root,owner,job);
        }
        result=ExpeditionSettlement.Resume(local,owner,tickets[0],ledger.Confirms);
        var now=File.ReadAllText(store.SavePath);
        Need(result==AlreadyCompleted && Confirm() && ledger.Acknowledge(owner,tickets[0]),"recover original ticket");
        var finalBackup=File.ReadAllText(store.BackupPath);
        Need(Confirm() && File.ReadAllText(store.SavePath)==now && File.ReadAllText(store.BackupPath)==finalBackup,"second ACK no write");
        Need(ExpeditionSettlement.CommitPair(ledger,"B",false,true,new[]{owner,peer},out var again),"second host commit");
        var other=ExpeditionSettlement.Resume(local,owner,again[0],ledger.Confirms);
        Need(other==AlreadyCompleted && ExpeditionSettlement.TryConfirm(local,owner.PlayerId,"B",again[0],other,out bool isFirst) &&
            !isFirst && ledger.Acknowledge(owner,again[0]) && File.ReadAllText(store.SavePath)==now,"second win no first reward");
        File.WriteAllText(store.SavePath,"damaged");
        var recovered=store.WithCatalog(local.Catalog).Load();
        Need(recovered.Status==ProfileLoadStatus.RecoveredBackup && recovered.Profile.world.worldFlags.Contains(TrialGate.CompletionFlag) &&
            recovered.Profile.world.claimedWorldRewards.Count(x=>x==receipt.ClaimKey)==1 && !ledger.Undelivered(owner).Any(),"ACK preserves exactly one victory in backup");
#endif
    }
    static void Main()
    {
        var folder=new DirectoryInfo(".");
        if(folder.Name!="Project" || folder.Parent.Parent.Parent.Name!="p4-prep-p89" || !folder.Parent.Parent.Name.StartsWith("receipt-"))
            throw new Exception("synthetic path required");
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),new JsonSerializerOptions { IncludeFields=true });
        foreach(var job in new[]{"swordsman","summoner"})
        {
            Case(job,false);
#if !BEFORE
            Case(job,true);
#endif
        }
        Console.WriteLine("PASS "+folder.Parent.Name+" "+checks+" receipt assertions");
    }
}
