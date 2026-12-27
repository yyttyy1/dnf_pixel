using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.MirrorHall;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using static DnfPixel.Expedition.QuayCommand;

sealed class MirrorCheck : IDisposable
{
    static readonly byte[] tables=File.ReadAllBytes("Assets/Data/Campaign.json");
    static readonly byte[] mask=File.ReadAllBytes("Assets/Resources/TownV02/Quay/bell_quay_walkmask.bytes");
    static readonly CombatConfig config=JsonSerializer.Deserialize<CombatConfig>(tables,new JsonSerializerOptions { IncludeFields=true });
    static StreamWriter summary, trace;
    readonly ExpeditionOwner[] owner=new ExpeditionOwner[2];
    readonly ProgressionService[] local=new ProgressionService[2];
    readonly string[] baseline=new string[2];
    readonly MirrorPair[] pair=new MirrorPair[2];
    readonly string name, condition, journal;
    readonly ExpeditionLoop loop;
    readonly int host, peer;
    MirrorPair H=>pair[host];
    MirrorPair G=>pair[peer];
    ExpeditionSession room=>H.Session;
    MirrorFrame F=>room.Mirror.Value;
    int drops, wins, turns, breaks, ticks, attempts;
    string Root(int i)=>Path.Combine(name,"profile"+i);
    ProgressionService Reload(int i)=>ExpeditionFixture.Reload(config,Root(i),owner[i],local[i].Profile.classId);

    MirrorCheck(string team,int seat,string mode,string guestVersion="15",string reuse=null,bool swap=false)
    {
        name=reuse ?? team+"-"+seat+"-"+mode; condition=mode; host=seat; peer=1-host;
        journal=Path.Combine(name,"journal");
        for(int i=0;i<2;i++) owner[i]=new ExpeditionOwner("player"+i,new string((char)('1'+i),32));
        for(int i=0;i<2;i++)
        {
            string job=team[i]=='S'?"swordsman":"summoner";
            var profile=RaidProfiles.Create(new ProgressionCatalog(config),job,i==0?"A":"B");
            local[i]=ExpeditionFixture.Open(config,Root(i),owner[i],job,profile);
            baseline[i]=ProfileCodec.Encode(local[i].Profile);
            var keys=new InputRouter(new InputSettingsStore(Path.GetFullPath(Path.Combine(Root(i),"keys.json"))));
            pair[i]=new MirrorPair(i==host,swap?1-host:host,name,i==host?"15":guestVersion,tables,config,keys,
                local[i],owner[i],owner[1-i],mask,i==host?journal:null,true);
        }
        int jitter=mode=="jitter"?35:0;
        loop=new ExpeditionLoop(H.Link,G.Link,mode=="rtt120" || jitter>0?120:0,jitter);
    }

    public void Dispose() { H.Dispose(); G.Dispose(); loop.Dispose(); }

    void Check(bool condition,string what)
    {
        if (!condition) throw new Exception($"{name} {what}: {ticks} {H.Message}/{G.Message} {room.Party.Phase}/{G.View?.Quay.Phase} {room.Mirror?.Round} t={room.Mirror?.RoundTick} op={room.Mirror?.Operator} aim={room.Mirror?.Aimed} boss={room.Mirror?.BossHp} accepted={room.Accepted} rejected={room.Rejected}");
    }

    void Record(string action)
    {
        foreach (var side in pair)
        {
            var q=side.View.Quay; var f=side.View.Frame; var l=side.Link;
            trace.WriteLine(string.Join(",",name,action,l.LocalSeat,l.PlayerId,q.RunId,q.Phase,side.View.Map,q.X,q.Y,
                q.Ticket.Epoch,q.Ticket.Transfer,l.HostSequence,l.GuestSequence,f?.Tick,f?.Round,f?.Owner,f?.MarkX,
                f?.MarkY,f?.Direction,f?.Screen,f?.Operator,f?.LitTick,f?.BrokenMask,f?.BossHp,side.View.Ticket!=null));
        }
    }

    void Tick(int a=0,int b=0)
    {
        loop.Tick(host==0?a:b,host==0?b:a);
        ticks++;
        Check(!H.Closed && !G.Closed && G.Link.HostSequence<=H.Link.HostSequence && G.Link.GuestSequence<=H.Link.GuestSequence,"closed or input order");
    }

    void Wait(Func<bool> ok,string what,int limit=300)
    {
        for(int i=0;i<limit && !ok();i++) Tick();
        Check(ok(),what);
    }

    void Sync(int next,string why)
    {
        Wait(()=>room.Accepted==next,why+" accepted");
        long rev=H.View.Quay.Revision;
        Wait(()=>G.View?.Quay.Revision>=rev && !H.Link.WaitingRelease && !G.Link.WaitingRelease,why+" seen");
        Check(H.View.Map==G.View.Map && H.View.Quay.Phase==G.View.Quay.Phase,why+" mismatch");
        Record(why);
    }

    void Both(QuayCommand cmd)
    {
        int next=room.Accepted+2;
        foreach(var side in pair)
        {
            var t=side.View.Quay.Ticket;
            Check(cmd==Open || cmd==NearGate ? side.Board(t,408,164,cmd==Open,true) : side.Travel(t,cmd),cmd+" queued");
        }
        Sync(next,cmd.ToString());
    }

    void Gather()
    {
        Both(Ready); Both(NearRing); Both(ConfirmRing); Both(Loaded); Both(Arrived);
        foreach(var side in pair)
        {
            var t=side.View.Quay.Ticket;
            Check(side.View.Quay.X==296+48*t.Seat && side.View.Quay.Y==224 && !side.Travel(t,Open) &&
                !side.Board(t,320,140,true,true) && !side.Board(t,408,164,true,false),"north gate or missing map");
        }
        Both(NearGate); Both(Open);
    }

    void Drop(string why)
    {
        string id=H.Link.RunId;
        var old=G.View.Quay.Ticket;
        long hs=H.Link.HostSequence, gs=H.Link.GuestSequence;
        int t=F.Tick;
        loop.Drop(); drops++;
        for(int i=0;i<24;i++) Tick();
        Check(G.Reconnect(),"reconnect request");
        Wait(()=>G.Joined && H.Joined && !G.Link.WaitingRelease && G.View.Quay.Ticket.Epoch>old.Epoch,"resume");
        int next=room.Accepted+1;
        Check(!G.Travel(old,Arrived) && G.Travel(G.View.Quay.Ticket,Arrived),"epoch fence");
        Sync(next,why);
        Check(G.Link.RunId==id && H.Link.RunId==id && G.Link.HostSequence>=hs && G.Link.GuestSequence>=gs &&
            F.Tick>=t && room.Resumes==drops && room.Starts==attempts,"reset on resume");
    }

    // No state writes: tap only mapped bits. Leave ample slack for either side's first neutral sample.
    static int Play(int i,int t)
    {
        if (t>=17 && t<=41) return 4;
        if (t==80 || t==86) return 16;
        if (t>=100 && t<=116) return 8;
        if (t>=301 && t<=371) return i==0?6:5;
        if (t==399 || t==445) return 32;
        return 0;
    }

    void Battle(bool win)
    {
        attempts++;
        Check(room.Starts==attempts && H.View.Map==FerryBoard.Mirror && G.View.Map==FerryBoard.Mirror &&
            local.All(l=>l.ActiveAdventures==1),"battle locks");
        int dial=0,broken=0,hit=0;
        var seen=new System.Collections.Generic.HashSet<int>();
        using var blocker=condition=="drop" && win ? new FileStream(journal,FileMode.CreateNew,FileAccess.Write,
            FileShare.None,1,FileOptions.DeleteOnClose) : null;
        for(int n=0;n<1800 && room.Party.Phase==QuayPhase.Battle;n++)
        {
            int t=F.RoundTick+1;
            Tick(win?Play(0,t):0,win?Play(1,t):0);
            foreach(var e in G.View.Recent)
            {
                Check(G.View.Frame.Value.Tick-e.Tick>=0 && G.View.Frame.Value.Tick-e.Tick<=12,"stale cues");
                if (e.Cue==MirrorCue.Turn) seen.Add(e.Tick);
            }
            foreach(var e in F.Events)
            {
                if (e.Cue==MirrorCue.Turn) { dial++; Check(e.Seat==F.DialSeat && F.LitTick==F.Tick,"dial"); }
                if (e.Cue==MirrorCue.Break) broken++;
                if (e.Cue==MirrorCue.Hit) hit++;
            }
            if (win && condition=="drop" && F.RoundTick==160 && drops==0) Drop("mid-round");
            if (room.JournalBlocked)
            {
                Wait(()=>G.View.Frame?.Won==true,"blocked win");
                Check(blocker!=null && H.View.Ticket==null && G.View.Ticket==null,"premature journal");
                Record("blocked"); blocker.Dispose();
                Wait(()=>!room.JournalBlocked,"journal resumed");
            }
        }
        Check(room.Party.Phase==(win?QuayPhase.Settlement:QuayPhase.Results),"terminal");
        Wait(()=>G.View.Quay.Phase==room.Party.Phase,"guest terminal");
        Check(local.All(l=>l.ActiveAdventures==0) && F.Won==win && ExpeditionJson<MirrorSample>.Write(new MirrorSample(F))==
            ExpeditionJson<MirrorSample>.Write(new MirrorSample(G.View.Frame.Value)),"terminal mismatch");
        Record(win?"won":"lost");
        if (!win) { Check(pair.All(p=>p.View.Ticket==null && p.Claim()==SideResult.Rejected),"failure paid"); return; }
        Check(dial==2 && seen.Count==2 && broken==2 && hit==4 && F.BrokenMask==3,"duplicate or missing action");
        turns+=dial; breaks+=broken; wins++;
    }

    void LeaveGuest()
    {
        Check(loop.Open(name),"leave handshake"); Gather();
        Wait(()=>F.RoundTick>=75,"first lock");
        Check(G.Travel(G.View.Quay.Ticket,Leave),"request leave");
        for (int i=0;i<50 && !H.Detached;i++) loop.Tick();
        Check(H.Detached && F.LeavingMask==1<<peer && F.ActiveMask==3,"early seat shuffle");
        G.Dispose();
        for (int i=0;i<1500 && !F.Ended;i++)
        {
            int t=F.RoundTick+1;
            int toward=-F.Screen;
            MirrorInput input=default;
            if (t==481 || (F.Stop!=MirrorStop.None && t==391) || t<=25) input=new MirrorInput(0,-1);
            else if(t>60 && t<=206) input=new MirrorInput(toward);
            else if(t==207) input=new MirrorInput(interact:true);
            else if(t>207 && t<=236) input=new MirrorInput(0,1);
            else if(t>300 && t<=372) input=new MirrorInput(-toward,-1);
            else if(t==373 || t==409) input=new MirrorInput(attack:true);
            H.ContinueAlone(1.0/120,input);
            Check(F.Round==1 ? F.ActiveMask==3 : F.ActiveMask==1<<host && F.Owner==host,"wrong survivor");
        }
        Check(F.Won && H.Claim()==SideResult.Applied && H.Claim()==SideResult.AlreadyApplied &&
            !MirrorClaim.Recover(journal,owner[peer]).Any() && !MirrorClaim.Recover(journal,owner[host]).Any() &&
            ProfileCodec.Encode(Reload(peer).Profile)==baseline[peer],"left seat paid");
        Check(H.Return(ExpeditionDestination.Town,_=>{}) && !H.Return(ExpeditionDestination.Lobby,_=>{}),"double navigation");
        Console.WriteLine("PASS leave at next mark, solo clear, no departed ticket: "+host);
    }

    void Recovery()
    {
        Check(loop.Open(name),"recovery handshake"); Gather(); Battle(true);
        string id=H.Link.RunId, h=H.View.Ticket, g=G.View.Ticket;
        Check(H.Claim(false)==SideResult.Applied,"host commit");
        // Hold the guest profile after the pending request is durable, then recreate both processes' entire state.
        using (var blocker=new FileStream(local[peer].StorageDescription+".tmp",FileMode.OpenOrCreate,
            FileAccess.Write,FileShare.None,1,FileOptions.DeleteOnClose))
            Check(G.Claim()==SideResult.Retry,"guest commit blocked");
        Check(new SideStore(Reload(peer),owner[peer].CharacterId).PairPending,"pending not persisted");
        Dispose();
        using (var wrong=new MirrorCheck("SM",host,"wrong",reuse:name,swap:true))
        {
            Check(wrong.loop.Open(name) && wrong.pair.All(p=>p.View.Ticket==null),"swapped seat got old ticket");
        }
        using var retry=new MirrorCheck("SM",host,"retry",reuse:name);
        Check(retry.loop.Open(name) && retry.H.View.Ticket==h && retry.G.View.Ticket==g &&
            retry.H.View.Frame==null && retry.G.View.Frame==null && retry.H.Link.RunId=="","old battle restored");
        Check(retry.H.Claim()==SideResult.AlreadyApplied && retry.G.Claim()==SideResult.Applied,"recover claim");
        retry.Wait(()=>retry.pair.All(p=>p.View.Ticket==null),"recovery ACK");
        Check(owner.All(o=>!MirrorClaim.Recover(journal,o).Any()) &&
            !new SideStore(Reload(peer),owner[peer].CharacterId).PairPending,"recovery pending");
        File.WriteAllLines("sample-ticket-"+host+".txt",new[]{id,h,g});
        Console.WriteLine("PASS restart blocked save + lost ACK, wrong fixed roster rejected: "+host);
    }

    void HostExit()
    {
        Check(loop.Open(name),"host exit handshake"); Gather();
        H.Dispose();
        for(int i=0;i<240 && !G.Closed && !G.Reconnecting;i++) G.Link.Advance(1.0/120);
        Check((G.Closed || G.Reconnecting) && G.Return(ExpeditionDestination.Lobby,_=>{}) &&
            local.All(s=>s.ActiveAdventures==0) && owner.All(o=>!MirrorClaim.Recover(journal,o).Any()),"unexpected claim on exit");
        Console.WriteLine("PASS host exit and release: "+host);
    }

    void Refuse()
    {
        Check(!loop.Open(name) && !G.Joined && !H.Joined && room.Starts==0 && H.Link.RunId=="","wrong version");
        Console.WriteLine("PASS wrong version refused");
    }

    void FormalRoom(bool formalHost)
    {
        int i=formalHost?host:peer;
        var keys=new InputRouter(new InputSettingsStore(Path.GetFullPath(Path.Combine(Root(i),"formal-keys.json"))));
        using var formal=new ExpeditionSeat(formalHost,host,name,"15",tables,config,keys,local[i],owner[i],owner[1-i],
            formalHost?new ExpeditionLedger(journal):null);
        using var mixed=new ExpeditionLoop(formalHost?formal.Link:H.Link,formalHost?G.Link:formal.Link);
        Check(!mixed.Open(name) && !formal.Link.Joined && !pair[1-i].Joined && !Directory.Exists(journal),"cross-room handshake");
        var practice=new MirrorRun(2,MirrorMode.Break);
        var f=practice.Step(new MirrorInput(attack:true),new MirrorInput(attack:true));
        Check(f.Won && !f.Eligible && !new MirrorSample(f).Decode(out _) &&
            !FerryBoard.CanBoard(new FerryTrip(FerryBoard.Mirror,FerryMode.Practice,true),true,true) &&
            pair.All(p=>p.Claim()==SideResult.Rejected),"practice paid");
        Console.WriteLine("PASS practice refused and formal/mirror separated, formalHost="+formalHost);
    }

    void Settle()
    {
        if (condition=="drop") Drop("before-save");
        string run=H.Link.RunId;
        var formal=new ExpeditionLedger(journal);
        for(int i=0;i<2;i++)
        {
            string ticket=pair[i].View.Ticket;
            var claim=MirrorClaim.Recover(journal,owner[i]).Single();
            Check(claim.Ticket==ticket && claim.RunId==run && claim.Confirms(run,owner[i].CharacterId,ticket) &&
                !claim.Confirms(run,owner[1-i].CharacterId,ticket) && !claim.Confirms(run,owner[i].CharacterId,pair[1-i].View.Ticket) &&
                !claim.Confirms(Guid.NewGuid().ToString("N"),owner[i].CharacterId,ticket) && ExpeditionReceipt.Read(ticket)==null &&
                !formal.Confirms(owner[i],ticket) && !formal.Undelivered(owner[i]).Any() &&
                ExpeditionSettlement.Resume(local[i],owner[i],ticket,(_,__)=>true)==ExpeditionClaim.Rejected,"wrong domain/owner/run");
            if(condition=="drop" && i==peer)
            {
                using (var writer=new FileStream(local[i].StorageDescription+".side.pending.writer",FileMode.OpenOrCreate,
                    FileAccess.Write,FileShare.None,1,FileOptions.DeleteOnClose))
                    Check(pair[i].Claim()==SideResult.Retry && MirrorClaim.Recover(journal,owner[i]).Single().Ticket==ticket &&
                        !pair[i].Return(ExpeditionDestination.Town,_=>{}),"write-lock bypass");
            }
            Check(pair[i].Claim(false)==(wins==1?SideResult.Applied:SideResult.AlreadyApplied),"award");
        }
        if (condition=="drop") Drop("after-save");
        int next=room.Accepted+2;
        for(int i=0;i<2;i++) Check(pair[i].Claim()==SideResult.AlreadyApplied,"lost ACK");
        Sync(next,"confirmed");
        for(int i=0;i<2;i++)
        {
            var q=pair[i].View.Quay;
            var reloaded=Reload(i);
            var s=new SideStore(reloaded,owner[i].CharacterId);
            Check(q.Phase==QuayPhase.Results && q.X==296+48*i && q.Y==224 && !q.FirstWin &&
                !MirrorClaim.Recover(journal,owner[i]).Any() && !s.Pending && s.State.MirrorBadge &&
                s.FinishSolo(SideActivity.MirrorHall,Guid.NewGuid().ToString("N"),true,false)==SideResult.AlreadyApplied,
                "badge persistence or landing");
            var copy=reloaded.Profile.Clone();
            Check(copy.unlockedFeatures.RemoveAll(x=>x.EndsWith(".mirror_hall.first"))==1 &&
                ProfileCodec.Encode(copy)==baseline[i],"non-badge progression changed");
        }
        Both(Home); Both(Loaded); Both(Arrived);
        Check(pair.All(p=>p.View.Quay.Phase==QuayPhase.Lobby && p.View.Map==FerryBoard.Town && p.View.Frame==null),"home");
    }

    void Run()
    {
        Check(loop.Open(name),"handshake");
        Check(G.Link.LocalSeat==peer && H.Link.LocalSeat==host && !MirrorPair.Available(),"release gate");
        int rejected=room.Rejected;
        Check(G.Link.Request(ExpeditionJson<ExpeditionRequest>.Write(new ExpeditionRequest {
            Ticket=G.View.Quay.Ticket,Action=ExpeditionAction.RepairBridge })),"formal request queued");
        Wait(()=>room.Rejected>rejected,"formal request accepted");
        Check(room.SharedRequests==0 && room.Frame==null && H.Claim()==SideResult.Rejected,"formal mode leak");
        Gather(); Battle(false);
        string old=H.Link.RunId;
        Both(Retry);
        Check(old!=H.Link.RunId,"stale run");
        int count=condition=="returns"?3:1;
        for(int i=0;i<count;i++) { if(i!=0) Gather(); Battle(true); Settle(); }
        Check(wins==count && room.Rejected==1 && drops==(condition=="drop"?3:0) &&
            (condition!="jitter" || loop.MinDelayTicks<7 && loop.MaxDelayTicks>8) &&
            (condition!="rtt120" || Math.Abs((double)loop.DelaySum/loop.Bursts-7.2)<0.1),"matrix coverage");
        summary.WriteLine(string.Join(",",name,host,local[0].Profile.classId,local[1].Profile.classId,
            loop.Bursts==0?0:loop.MinDelayTicks,loop.MaxDelayTicks,loop.Bursts,attempts,1,wins,drops,turns,breaks,
            H.Link.HostSequence,H.Link.GuestSequence,G.Link.HostSequence,G.Link.GuestSequence,"PASS"));
    }

    static void Main(string[] args)
    {
        using var a=summary=new StreamWriter("pairs.csv") { AutoFlush=true };
        using var b=trace=new StreamWriter("stages.csv") { AutoFlush=true };
        a.WriteLine("case,host,class0,class1,minDelay,maxDelay,bursts,starts,losses,wins,drops,turns,breaks,hostSeq,guestSeq,guestSawHost,guestSawSelf,result");
        b.WriteLine("case,event,seat,player,run,phase,map,x,y,epoch,transfer,hostSeq,guestSeq,tick,round,owner,markX,markY,dir,screen,operator,litTick,broken,boss,ticket");
        int count=0;
        foreach(string team in new[]{"SS","SM","MM"}) foreach(int seat in new[]{0,1})
        foreach(string mode in new[]{"normal","rtt120","jitter","drop","returns"})
        {
            if (args.Contains("--smoke") && (team!="SM" || seat==0)) continue;
            using var c=new MirrorCheck(team,seat,mode);
            c.Run(); count++;
            Console.WriteLine("PASS "+c.name);
        }
        Console.WriteLine("PASS mirror matrix "+count);
        using(var wrong=new MirrorCheck("SM",0,"old","14")) wrong.Refuse();
        foreach(int seat in new[]{0,1})
        {
            using(var mixed=new MirrorCheck("SM",seat,"formal")) mixed.FormalRoom(seat==0);
            using(var exit=new MirrorCheck("SM",seat,"hostExit")) exit.HostExit();
            using(var leave=new MirrorCheck("SM",seat,"leave")) leave.LeaveGuest();
            using(var retry=new MirrorCheck("SM",seat,"restart")) retry.Recovery();
        }
    }
}
