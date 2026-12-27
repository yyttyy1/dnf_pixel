using System;
using System.IO;
using System.Linq;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal sealed partial class Loopback
        {
            static bool ExactlyOne(GameProfile p,string key) =>
                p.world.worldFlags.Count(f=>f==TrialGate.CompletionFlag)==1 &&
                p.world.claimedWorldRewards.Count(f=>f.StartsWith("expedition.v1.",StringComparison.Ordinal))==1 &&
                p.world.claimedWorldRewards.Contains(key);

            void VerifyBackup(string[] ids,byte[][] before,string[] tickets,string run,ExpeditionLedger ledger)
            {
                var originals=new byte[2][];
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var owner=p.expeditionOwner;
                    Check(ledger.Confirms(owner,tickets[i]) && ledger.Pending(run,owner)==null && !ledger.Undelivered(owner).Any(),"missing ACK");
                    string key=ExpeditionReceipt.Read(tickets[i]).ClaimKey;
                    Check(Path.GetFullPath(p.path).StartsWith(Archive+Path.DirectorySeparatorChar,StringComparison.Ordinal),"outside private archive");
                    originals[i]=File.ReadAllBytes(p.path);
                    Check(!before[i].SequenceEqual(originals[i]) && originals[i].SequenceEqual(File.ReadAllBytes(p.path+".bak")),"backup differs");
                    File.WriteAllText(p.path,"truncated");
                    var fallback=new ProfileStorage(p.path).WithCatalog(p.game.Service.Catalog).Load();
                    Check(fallback.Status==ProfileLoadStatus.RecoveredBackup && ExactlyOne(fallback.Profile,key),"lost victory");
                }
                var reopened=new Loopback(team,host);
                Check(ids.SequenceEqual(reopened.Connect()),"reopen original identities");
                for(int i=0;i<2;i++)
                {
                    var p=reopened.pair[i]; var owner=p.expeditionOwner; var service=p.game.Service;
                    string key=ExpeditionReceipt.Read(tickets[i]).ClaimKey;
                    Check(p.game.Ended && ExactlyOne(p.P,key) && !p.HasCarry && p.expedition.Seat.View.Undelivered==null &&
                          ledger.Confirms(owner,tickets[i]),"unexpected recovery");
                    ExpeditionClaim Retry() => ExpeditionSettlement.Resume(service,owner,tickets[i],ledger.Confirms);
                    Check(Retry()==ExpeditionClaim.Retry && File.ReadAllText(p.path)=="truncated" && ExactlyOne(p.P,key),"damaged main must not issue a new first-win");
                    Check(service.SaveNow(out _) && originals[i].SequenceEqual(File.ReadAllBytes(p.path)),"save restored profile");
                    var retry=Retry();
                    Check(retry==ExpeditionClaim.AlreadyCompleted && ExpeditionSettlement.TryConfirm(service,owner.PlayerId,run,tickets[i],retry,out bool first) &&
                          first && ledger.Acknowledge(owner,tickets[i]),"original receipt retry");
                    var again=new Campaign(Common,p.path);
                    Check(again.Ended && ExactlyOne(again.P,key) && !ledger.Undelivered(owner).Any() &&
                          originals[i].SequenceEqual(File.ReadAllBytes(p.path)) && originals[i].SequenceEqual(File.ReadAllBytes(p.path+".bak")),"duplicate payout");
                    Console.WriteLine($"PASS {p.P.classId} host={i==host} ACK then corrupt; same ID restored ending=1 claims=1 carry=0; retry while damaged=Retry; save, resend=AlreadyCompleted; main+backup identical");
                }
                reopened.Exit();
            }
        }
    }
}
