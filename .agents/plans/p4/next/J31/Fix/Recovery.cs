namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal sealed partial class Loopback
        {
            readonly string[] tickets=new string[2],preBackup=new string[2];

            string CopyName(int i,string eventName) => $"backups/{id}-{round}-{i}-{eventName}.json";
            static bool SingleEnding(GameProfile p,string claim) =>
                p.world.worldFlags.Count(k=>k==TrialGate.CompletionFlag)==1 &&
                p.world.claimedWorldRewards.Where(k=>k.StartsWith("expedition.v1.",StringComparison.Ordinal)).Single()==claim;

            void BeforeAck(bool first)
            {
                Directory.CreateDirectory("backups");
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var owner=p.expeditionOwner; var s=Seat(i);
                    tickets[i]=s.View.Receipt;
                    var disk=Disk(p);
                    var prev=preBackup[i]=File.ReadAllText(p.path+".bak");
                    File.Copy(p.path+".bak",CopyName(i,"before"));
                    if(first)
                    {
                        var old=new ProfileStorage(p.path+".bak").WithCatalog(p.game.Service.Catalog).Load();
                        Check(old.Status==ProfileLoadStatus.Current && !old.Profile.world.worldFlags.Contains(TrialGate.CompletionFlag),"expected pre-win backup");
                        // Both seats have written a first victory. Prevent the backup refresh;
                        // neither side may send the resulting confirmation to the authority.
                        using(p.Lock()) Check(!s.View.Confirm(s.Link,p.game.Service,ExpeditionClaim.FirstWin),"unprotected ACK");
                    }
                    Check(Disk(p)==disk && prev==File.ReadAllText(p.path+".bak") && Ledger.Pending(H.RunId,owner)==tickets[i],"pending pair changed");
                }
            }

            void AfterAck(bool first)
            {
                const string log="recovery.csv";
                if(!File.Exists(log)) File.WriteAllText(log,"case,round,client,seat,player,character,run,receipt,claim,first,lockedAck,main,before,backup,status,recovered,damagedClaim,replay,firstRun,liveBridge,restoredBridge,pending\n");
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var owner=p.expeditionOwner; string ticket=tickets[i];
                    var ledger=Ledger; string run=H.RunId; var disk=Disk(p); var backup=File.ReadAllText(p.path+".bak");
                    Check(!ledger.Undelivered(owner).Any() && ledger.Pending(run,owner)==null && ledger.Confirms(owner,ticket),"failed ACK");
                    if(first) Check(backup==disk && preBackup[i]!=backup,"backup did not advance");
                    File.Copy(p.path+".bak",CopyName(i,"after"));
                    // Exercise actual fallback and SaveNow using isolated copies; keep the live
                    // two-client archives intact so the next host still inherits the exact files.
                    var root=Path.Combine(Archive,"restore-"+id+"-"+round+"-"+i);
                    var dir=owner.CharacterId=="default"?root:Path.Combine(root,"Characters",owner.CharacterId);
                    Directory.CreateDirectory(dir);
                    var file=Path.GetFullPath(Path.Combine(dir,"save.json"));
                    Check(file.StartsWith(Archive+Path.DirectorySeparatorChar,StringComparison.Ordinal) && file!=p.path,"private copy");
                    File.Copy(p.path,file); File.Copy(p.path+".bak",file+".bak");
                    File.WriteAllText(file,"truncated");
                    var load=new ProfileStorage(file).WithCatalog(p.game.Service.Catalog).Load();
                    Check(load.Status==ProfileLoadStatus.RecoveredBackup && SingleEnding(load.Profile,Key(p)),"lost ending on recovery");
                    var reopened=new Campaign(Common,file);
                    Check(reopened.Ended && ProfileCodec.Encode(reopened.P)==ProfileCodec.Encode(load.Profile),"different restored hero");
                    ExpeditionClaim Retry() => ExpeditionSettlement.Resume(reopened.Service,owner,ticket,ledger.Confirms);
                    var damaged=Retry();
                    Check(damaged==ExpeditionClaim.Retry && File.ReadAllText(file)=="truncated" && !ledger.Undelivered(owner).Any(),"invalid main replay");
                    Check(reopened.Service.SaveNow(out _) && File.ReadAllText(file)==backup,"restore failed");
                    var replay=Retry();
                    bool ok=ExpeditionSettlement.TryConfirm(reopened.Service,owner.PlayerId,run,ticket,replay,out bool firstRun);
                    Check(replay==ExpeditionClaim.AlreadyCompleted && ok && firstRun==first && ledger.Acknowledge(owner,ticket),"lost ACK replay");
                    var after=new Campaign(Common,file);
                    Check(after.Ended && SingleEnding(after.P,Key(p)) && File.ReadAllText(file)==backup && File.ReadAllText(file+".bak")==backup &&
                        Disk(p)==disk && !ledger.Undelivered(owner).Any(),"duplicate award");
                    File.Copy(file,CopyName(i,"restored"));
                    File.AppendAllText(log,string.Join(",",id,round,i,Side(i),owner.PlayerId,owner.CharacterId,run,ticket,Key(p),first,
                        first?"blocked":"na",Hash(disk),Hash(preBackup[i]),Hash(backup),load.Status,Hash(File.ReadAllText(file)),damaged,
                        replay,firstRun,p.P.world.landmarkChoice,after.P.world.landmarkChoice,ledger.Undelivered(owner).Count())+"\n");
                }
            }
        }
    }
}
