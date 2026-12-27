namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal sealed partial class Loopback
        {
            static string PrivatePath(M4Game p)
            {
                string path=Path.GetFullPath(p.path);
                Check(path.StartsWith(Archive+Path.DirectorySeparatorChar,StringComparison.Ordinal) &&
                      Path.GetFileName(path)=="save.json","not a synthetic save");
                return path;
            }
            void Copies(string point)
            {
                for(int i=0;i<2;i++)
                {
                    var path=PrivatePath(pair[i]);
                    File.Copy(path,$"copies/{team}-{point}-{i}.json");
                    File.Copy(path+".bak",$"copies/{team}-{point}-{i}.bak");
                }
            }
            static bool Single(GameProfile p,string claim)=>p.world.worldFlags.Count(x=>x==TrialGate.CompletionFlag)==1 &&
                p.world.claimedWorldRewards.Where(x=>x.StartsWith("expedition.v1.")).SequenceEqual(new[]{claim});
            void BothNew()
            {
                var ids=Connect(); Fight(); VerifyPair();
                var prior=pair.Select(p=>p.expedition.Seat.View).ToArray(); string run=H.RunId;
                var ledger=Ledger;
                for(int i=0;i<2;i++) ClaimAndCheck(i,ExpeditionClaim.FirstWin);
                Save("first"); Copies("first");
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; string ticket=prior[i].Receipt;
                    Check(Single(p.P,ExpeditionReceipt.Read(ticket).ClaimKey) && Disk(p)!=File.ReadAllText(p.path+".bak"),"precondition");
                    using(p.Lock()) Check(!p.ConfirmExpedition(),"early confirmation despite unavailable backup");
                    Check(ledger.Pending(run,Owner(i))==ticket,"lost ticket before backup");
                    results[i]="BackupBlocked";
                }
                Save("blocked"); Copies("blocked");
                Cut("pending");
                for(int i=0;i<2;i++) ClaimAndCheck(i,ExpeditionClaim.AlreadyCompleted);
                Save("retry"); KeyBoth(InputKey.Z); Stable(QuayPhase.Lobby);
                for(int i=0;i<2;i++)
                {
                    var p=pair[i];
                    Check(p.visitPage==VisitPage.SouthGate && p.world.Nav.X==720 && p.world.Nav.Y==728 &&
                        !ledger.Undelivered(Owner(i)).Any() && Disk(p)==File.ReadAllText(p.path+".bak"),"unprotected ACK");
                    p.CloseVisit();
                }
                Save("acked"); Copies("acked"); var originals=pair.Select(Disk).ToArray(); Exit();
                // Both main files fail after their real acknowledgements. The only usable source is .bak.
                for(int i=0;i<2;i++) File.WriteAllText(PrivatePath(pair[i]),"G11-truncated-"+i);
                Copies("damaged");
                var reopened=new Loopback(team,host);
                reopened.Repair(ids,prior,originals,ledger);
                reopened.ChangeBuild();
                new Loopback(team,guest).Swap(ids,prior,ledger);
                Console.WriteLine("PASS "+team+" two new, two blocked, two restored, repeat after host swap");
            }
            void Repair(string[] ids,ExpeditionView[] prior,string[] originals,ExpeditionLedger original)
            {
                stage="restore";
                // Connect() traces the lobby, so restore current files through the reopened service first.
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var service=p.game.Service; var path=PrivatePath(p);
                    var ticket=prior[i].Receipt; var receipt=ExpeditionReceipt.Read(ticket);
                    var fallback=new ProfileStorage(path).WithCatalog(service.Catalog).Load();
                    Check(fallback.Status==ProfileLoadStatus.RecoveredBackup && Single(fallback.Profile,receipt.ClaimKey) &&
                        Single(p.P,receipt.ClaimKey) && p.game.Ended,"fallback lost key");
                    Check(ExpeditionSettlement.Resume(service,receipt.Owner,ticket,original.Confirms)==ExpeditionClaim.Retry &&
                        !ExpeditionSettlement.TryConfirm(service,receipt.Owner.PlayerId,receipt.RunId,ticket,ExpeditionClaim.AlreadyCompleted,out _) &&
                        Disk(p)=="G11-truncated-"+i,"damaged file replayed or overwritten");
                    Check(service.SaveNow(out _) && originals[i]==Disk(p),"failed to restore");
                    var rejected=Directory.GetFiles(Path.GetDirectoryName(path),"save.json.rejected-*").Single();
                    Check(File.ReadAllText(rejected)=="G11-truncated-"+i,"damaged original lost");
                    File.Copy(rejected,$"copies/{team}-rejected-{i}.txt");
                    results[i]="RecoveredBackup+Retry";
                }
                Save("restored",false); Copies("restored");
                Check(ids.SequenceEqual(Connect()) && pair.All(p=>!p.HasCarry),"identity or unexpected carry");
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var s=p.game.Service; var ticket=prior[i].Receipt; var r=ExpeditionReceipt.Read(ticket);
                    var again=ExpeditionSettlement.Resume(s,Owner(i),ticket,original.Confirms);
                    Check(again==ExpeditionClaim.AlreadyCompleted && ExpeditionSettlement.TryConfirm(s,ids[i],r.RunId,ticket,again,out bool first)
                        && first && original.Acknowledge(Owner(i),ticket) && !original.Undelivered(Owner(i)).Any() &&
                        Disk(p)==originals[i] && File.ReadAllText(p.path+".bak")==originals[i],"re-issued after restore");
                    results[i]=again.ToString();
                }
                Save("resent"); Copies("resent"); Exit();
            }
            internal static void Matrix()
            {
                CultureInfo.DefaultThreadCurrentCulture=CultureInfo.InvariantCulture;
                Time.unscaledDeltaTime=1f/120; Directory.CreateDirectory("saves"); Directory.CreateDirectory("copies");
                using var steps=tape=new StreamWriter(new GZipStream(File.Create("frames.csv.gz"),CompressionLevel.SmallestSize));
                using var log=events=new StreamWriter("recovery.csv"){AutoFlush=true};
                tape.WriteLine("case,run,elapsed,step,away,seat0,seat1,actual,control");
                events.WriteLine("case,event,client,host,seat,player,character,job,preset,gold,echo,cord,ended,claims,disk,build,room,run,tick,phase,epoch,elapsed,step,hp,mp,cooldown,bond,fox,owl,stone,swaps,damage,frame,locks,ticket,pending,result,x,y");
                mode="backup";
                foreach(var t in new[]{"SS","SM","MM"}) new Loopback(t,t=="SM"?1:0).BothNew();
            }
        }
    }
}
