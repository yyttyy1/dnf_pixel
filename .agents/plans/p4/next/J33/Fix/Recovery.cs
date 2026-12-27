using System;
using System.IO;
using System.Linq;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal sealed partial class Loopback
        {
            const string Ending = "ending:ENDGAME_TRIAL";
            static bool Unique(GameProfile profile, string key) =>
                profile.world.worldFlags.Count(f=>f==Ending)==1 &&
                profile.world.claimedWorldRewards.SequenceEqual(new[]{key});

            void RecoveryWindow()
            {
                var ids=Connect();
                byte[][] before=pair.Select(p=>File.ReadAllBytes(p.path)).ToArray();
                Travel(); Win();
                string[] tickets=pair.Select(p=>p.expedition.Seat.View.Receipt).ToArray();
                string run=Seat(host).Link.RunId;
                var ledger=new ExpeditionLedger(Path.Combine(Archive,team+host,"Expedition"));
                for(int i=0;i<2;i++) Check(ledger.Pending(run,pair[i].expeditionOwner)==tickets[i],"missing pre-ack");
                Finish(true);
                var written=pair.Select(p=>File.ReadAllBytes(p.path)).ToArray();
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var owner=p.expeditionOwner;
                    Check(ledger.Confirms(owner,tickets[i]) && ledger.Pending(run,owner)==null && !ledger.Undelivered(owner).Any(),"missing ACK");
                    Check(Path.GetFullPath(p.path).StartsWith(Archive+Path.DirectorySeparatorChar,StringComparison.Ordinal),"outside scratch");
                    Check(!before[i].SequenceEqual(written[i]) && written[i].SequenceEqual(File.ReadAllBytes(p.path+".bak")),"unprotected first win");
                    File.Copy(p.path,p.path+".intact");
                    File.WriteAllText(p.path,"truncated");
                    var load=new ProfileStorage(p.path).WithCatalog(p.game.Service.Catalog).Load();
                    Check(load.Status==ProfileLoadStatus.RecoveredBackup && Unique(load.Profile,ExpeditionReceipt.Read(tickets[i]).ClaimKey),"backup lost first win");
                }
                var next=new Loopback(team,host);
                Check(ids.SequenceEqual(next.Connect()) && next.Seat(host).Link.RunId!=run,"new connection same identities");
                for(int i=0;i<2;i++)
                {
                    var p=next.pair[i]; var owner=p.expeditionOwner; var service=p.game.Service;
                    string key=ExpeditionReceipt.Read(tickets[i]).ClaimKey;
                    Check(p.game.Ended && Unique(p.P,key) && !p.HasCarry && p.expedition.Seat.View.Undelivered==null,"restored identity");
                    ExpeditionClaim Replay(int seat) => ExpeditionSettlement.Resume(service,owner,tickets[seat],ledger.Confirms);
                    bool Confirm(int seat,out bool first) => ExpeditionSettlement.TryConfirm(service,owner.PlayerId,run,tickets[seat],ExpeditionClaim.AlreadyCompleted,out first);
                    Check(Replay(i)==ExpeditionClaim.Retry && !Confirm(i,out _) && File.ReadAllText(p.path)=="truncated","invalid main accepted");
                    Check(service.SaveNow(out _) && written[i].SequenceEqual(File.ReadAllBytes(p.path)),"save recovered backup");
                    Check(Replay(1-i)==ExpeditionClaim.Rejected && !Confirm(1-i,out _),"partner ticket accepted");
                    Check(Replay(i)==ExpeditionClaim.AlreadyCompleted && Confirm(i,out bool first) && first && ledger.Acknowledge(owner,tickets[i]),"resend ACK");
                    var again=new Campaign(Common,p.path);
                    Check(again.Ended && Unique(again.P,key) && !ledger.Undelivered(owner).Any() &&
                          written[i].SequenceEqual(File.ReadAllBytes(p.path)) && written[i].SequenceEqual(File.ReadAllBytes(p.path+".bak")),"second delivery");
                    Console.WriteLine($"PASS {team} client={i} {p.P.classId} host={i==host} ACK+damage RecoveredBackup ending=1 claims=1 carry=0 damaged=Retry wrongSeat=Rejected resend=AlreadyCompleted main=backup=intact");
                }
                next.Exit();
            }

            internal static void Test(string mode)
            {
                Time.unscaledDeltaTime=1f/120;
                Limits();
                foreach(int flags in new[]{0,1,2,3}) new Loopback("SM",flags%2).Handshake(mode,flags);
                foreach(string team in new[]{"SS","SM","MM"})
                    foreach(int h in new[]{0,1}) new Loopback(team+"-host"+h,h).RecoveryWindow();
                Console.WriteLine($"PASS J33/Fix {checks} checks; 6 fresh pairs, 12 recovered first wins on 127.0.0.1");
            }
        }
    }
}
