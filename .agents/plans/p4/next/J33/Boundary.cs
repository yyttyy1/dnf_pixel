using System;
using System.IO;
using System.Linq;
using System.Threading;
using DnfPixel.Input;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal static class J33Probe { public static void Main(string[] args) => M4Game.Loopback.Test(args[0]); }
    public sealed partial class M4Game
    {
        // Same no-render boundary as P74: F1 dispatch is real; the menu owns a flag and an input fence.
        void OpenPreferences() { settingsOpen=true; Fence(); }

        internal sealed partial class Loopback
        {
            static void Deny(Action action,string expected)
            {
                try { action(); }
                catch (ArgumentException e) { Check(e.Message.Contains(expected),e.Message); return; }
                throw new Exception("accepted: "+expected);
            }
            static void Limits()
            {
                var catalog = new ProgressionCatalog(Common);
                const string v=ExpeditionHall.Version;
                var a=RaidProfiles.Create(catalog,"swordsman","A");
                var b=RaidProfiles.Create(catalog,"summoner","B");
                using var gate=new RaidBuildLock(catalog,v,"one");
                Check(!gate.TryEnter(0,"A","old",a,out _,out string reason) && reason.Contains("版本"),"rule version");
                foreach (string job in new[]{a.classId,b.classId})
                {
                    void Reject(string item, Action<GameProfile> change)
                    {
                        var p=RaidProfiles.Create(catalog,job,"C"); change(p);
                        Check(!gate.TryEnter(0,"bad",v,p,out var entry,out var error) && entry==null && !string.IsNullOrEmpty(error),item);
                        Console.WriteLine($"reject {job} {item}: {error}");
                    }
                    Reject("level49",p=>p.level=49);
                    Reject("clear",p=>p.world.worldFlags.Remove("clear:C4-04"));
                    Reject("boss",p=>p.claimedRewards.Remove("c4_c04_boss"));
                    Reject("close",p=>p.claimedRewards.Remove("c4_q05_close"));
                    Reject("other-job",p=>p.unlockedSkills.Add(job==a.classId?"summoner_basic":"swordsman_basic_attack"));
                }
                Check(gate.TryEnter(0,"A",v,a,out var first,out _),"seat 0");
                Check(!gate.TryEnter(1,"A",v,b,out _,out _),"same ID");
                Check(gate.TryEnter(1,"B",v,b,out var second,out _),"seat 1");
                Check(!gate.Seal(1) && gate.Seal(2),"no downsizing by sealing");
                var seats=new[]{first,second};
                var party=new QuayParty("room","A","B",i=>true,id=>true);
                var folder=Path.Combine(Archive,"reject");
                var ledger=new ExpeditionLedger(folder);
                foreach(int n in new[]{1,2,3,4})
                {
                    var orders=Enumerable.Range(0,n).Select(i=>seats[i%2]).ToArray();
                    var jobs=orders.Select(s=>s.ClassId).ToArray();
                    var builds=orders.Select(s=>s.Build).ToArray();
                    var owners=Enumerable.Range(0,n).Select(i=>new ExpeditionOwner("id"+i,"default")).ToArray();
                    Check(ExpeditionOwner.ValidParty(owners)==(n<=2),"owner count");
                    if (n<=2)
                    {
                        var battle=new EraserRaid(Common,103,jobs,builds);
                        Check(battle.Snapshot().Seats.Length==n,"actual roster");
                        Console.WriteLine($"{n} seat(s) accepted: {string.Join("+",jobs)}");
                    }
                    else
                    {
                        int seat=n-1;
                        using var extra=new RaidBuildLock(catalog,v,"fresh");
                        Check(!extra.TryEnter(seat,"X",v,a,out _,out var deny) && deny.Contains("席位无效"),"fresh capacity");
                        Check(!gate.Seal(n) && !gate.TryResume(seat,"A","one",first.Fingerprint,out _),"sealed count");
                        Deny(()=>new EraserRaid(Common,103,jobs,builds),"一或两席");
                        Deny(()=>new ExpeditionLink(true,v,"rules","id","build",1,0,seat),"hostSeat");
                        var t=new QuayTicket("room","X",seat,0,1);
                        Check(!party.Current(t) && !party.Ready(t) && !party.Disconnect(seat) && !party.Reconnect(seat,"X"),"map seats");
                        Console.WriteLine($"{n} seat(s) rejected: owner, admission, resume, link, map, battle");
                    }
                    Check(!ExpeditionSettlement.CommitPair(ledger,"test",n==2,true,owners,out var receipts) && receipts==null,"nonpair or practice");
                }
                Check(!Directory.Exists(folder),"no fabricated ledger");
                Check(party.Disconnect(1) && !party.Ready(party.Ticket(0)) && !party.Reconnect(1,"X") &&
                      party.Reconnect(1,"B") && party.Arrived(party.Ticket(1)),"same seat only");
                Check(party.Leave(party.Ticket(0)) && party.Phase==QuayPhase.Closed && !party.Reconnect(1,"B"),"leave closes room");
                Console.WriteLine("PASS no nonpair/practice payouts; no replacement or 2->1 in room; lobby leave closes room");
            }

            void Handshake(string mode,int flags)
            {
                var before=pair.Select(p=>File.ReadAllBytes(p.path)).ToArray();
                foreach(int i in new[]{host,guest})
                {
                    var p=pair[i];
                    p.captions.Clear(); p.ExpeditionLobby();
                    Check(p.captions.Contains("创建远征 · 双钟院") && p.captions.Contains("加入远征 · 双钟院"),"formal choices");
                    Check(p.captions.Contains("创建练习 · 双剑士")==!p.game.Summoner &&
                          p.captions.Contains("加入练习 · 双剑士")==!p.game.Summoner,"practice choices");
                    p.settingsOpen=true;
                    Check(!p.BeginExpedition(i==host) && !p.expedition.Active &&
                          p.JoinExpedition(new QuayTicket("test","test",0,0,1),(t,c)=>{})==null,"settings guard");
                    p.settingsOpen=false;
                    if(i==guest) p.lobbyPort=((ExpeditionHall)pair[host].expedition).Port.ToString();
                    p.Frame(InputKey.Enter,i==guest?InputKey.LeftShift:InputKey.None);
                    Check(p.openingExpedition,"opening"); p.Frame();
                    if((flags & (i==host?1:2))!=0) p.Frame(InputKey.F1);
                    Check(p.openingExpedition && p.settingsOpen==(mode!="J30" && (flags & (i==host?1:2))!=0),"F1 state");
                }
                bool dropped=false;
                for(int n=0;n<1400 && pair.Any(p=>p.world.Party==null);n++)
                {
                    Tick();
                    if(pair.Any(p=>p.settingsOpen && !p.openingExpedition && p.world.Party==null && !p.expedition.Active))
                    { dropped=true; break; }
                    if(n%32==0) Thread.Sleep(1);
                }
                Check(dropped==(mode=="P74" && flags!=0),"disconnect attribution");
                if(!dropped)
                {
                    foreach(var p in pair)
                    {
                        Check(p.world.Party!=null && p.atlas==AtlasPage.Closed && !p.world.Party.View.Ready,"lobby");
                        if(!p.settingsOpen) continue;
                        p.Frame(); UnityKeyboardAdapter.Down=InputKey.Enter;
                        Check(!p.ExpeditionKeys() && !p.world.Party.View.Ready,"settings input leaked");
                        UnityKeyboardAdapter.Down=InputKey.None; p.settingsOpen=false; p.Fence(); p.Frame();
                    }
                    Stable(QuayPhase.Lobby);
                    KeyBoth(InputKey.Enter);
                    Wait(()=>pair.All(p=>p.world.Party.View.Ready && p.world.Party.View.PartnerReady),"ready after release");
                    Check(Hub.Starts==0,"unexpected battle");
                }
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; p.StopExpedition(); p.CloseLobby(); p.canvas.Dispose();
                    Check(p.world.Party==null && p.game.Service.ActiveAdventures==0 && before[i].SequenceEqual(File.ReadAllBytes(p.path)),"no lock or save");
                }
                Console.WriteLine($"{mode} SM host={host} F1={flags} settings={(mode=="J30"?0:flags)} result={(dropped?"dropped":"paired-ready")} saves=unchanged locks=0");
            }
            // Exercise the ordinary UI claim + ACK path. Only damage synthetic main files in the current run.
            void RecoveryWindow(string mode)
            {
                string[] ids=Connect();
                byte[][] before=pair.Select(p=>File.ReadAllBytes(p.path)).ToArray();
                Travel(); Win();
                string[] tickets=pair.Select(p=>p.expedition.Seat.View.Receipt).ToArray();
                string run=Seat(host).Link.RunId;
                var ledger=new ExpeditionLedger(Path.Combine(Archive,team+host,"Expedition"));
                for(int i=0;i<2;i++) Check(ledger.Pending(run,pair[i].expeditionOwner)==tickets[i],"missing pre-ack");
                Finish(true);
                for(int i=0;i<2;i++)
                {
                    var p=pair[i]; var owner=p.expeditionOwner;
                    Check(ledger.Confirms(owner,tickets[i]) && ledger.Pending(run,owner)==null && !ledger.Undelivered(owner).Any(),"unconfirmed ticket");
                    Check(before[i].SequenceEqual(File.ReadAllBytes(p.path+".bak")),"first win has already been backed up");
                    Check(Path.GetFullPath(p.path).StartsWith(Archive+Path.DirectorySeparatorChar,StringComparison.Ordinal),"outside scratch");
                    File.Copy(p.path,p.path+".intact");
                    File.WriteAllText(p.path,"truncated");
                    var load=new ProfileStorage(p.path).Load();
                    Check(load.Status==ProfileLoadStatus.RecoveredBackup && !load.Profile.world.worldFlags.Contains("ending:ENDGAME_TRIAL") &&
                          !load.Profile.world.claimedWorldRewards.Contains(ExpeditionReceipt.Read(tickets[i]).ClaimKey),"fallback");
                }
                var reopened=new Loopback(team,host);
                Check(ids.SequenceEqual(reopened.Connect()),"reopen same identity");
                for(int i=0;i<2;i++)
                {
                    var p=reopened.pair[i];
                    Check(!p.game.Ended && Count(p)==0 && !p.HasCarry && p.expedition.Seat.View.Undelivered==null &&
                          ledger.Confirms(p.expeditionOwner,tickets[i]),"unexpected automatic restore");
                    Console.WriteLine($"BLOCK {mode} {p.P.classId} host={i==host} win=1 ack=1 backup=prewin recovered=1 ending=0 claims=0 carry=0");
                }
                reopened.Exit();
            }
            internal static void Test(string mode)
            {
                Time.unscaledDeltaTime=1f/120;
                Limits();
                foreach(int flags in new[]{0,1,2,3}) new Loopback("SM",flags%2).Handshake(mode,flags);
                new Loopback("SM",0).RecoveryWindow(mode);
                Console.WriteLine($"REPRODUCED {mode} {checks} checks incl. outstanding first-win recovery blocker");
            }
        }
    }
}
