using System;
using System.IO;
using System.Linq;
using System.Threading;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using static DnfPixel.Expedition.QuayCommand;

// Exercise the live public lobby before using J28's controls on the adopted sockets.
sealed partial class Controls
{
    const string Local = "127.0.0.1";
    readonly ExpeditionHall[] hall = new ExpeditionHall[2];
    readonly string[][] locked = new string[2][];
    readonly string[] paths = new string[2];

    Controls(int hostSeat, bool old)
    {
        host = hostSeat;
        guest = 1-host;
        folder = (old ? "old" : "forms") + host;
        for (int i=0; i<2; i++)
        {
            var path = paths[i] = Path.GetFullPath(Path.Combine(folder,"seat"+i));
            var roster = new CharacterRoster(path);
            var p = RaidProfiles.Create(Shared,Sword,i==0 ? "A" : "B");
            if (old) Legacy(p);
            else Equip(p,i==0 ? new[] { null, "swordsman_parry", SwordForms.Lift } :
                                  new[] { SwordForms.Arc, null, "swordsman_parry" });
            roster.Create("同名勇士",Sword,file => new ProfileStorage(file).Save(p));
            var file = roster.SavePath(roster.Selected);
            File.WriteAllText(Path.Combine(Path.GetDirectoryName(file),"expedition.id"),(i+1).ToString("x32"));
            var service = profile[i] = new ProgressionService(Config,new ProfileStorage(file),Sword);
            locked[i] = service.Profile.skillLoadout.Snapshot(service.CreateBuild());
            var store = new InputSettingsStore(Path.Combine(path,"input.json"));
            var map = new InputRouter(store);
            Check(map.Assign(InputActionId.SkillSlotH, InputKey.U).Changed,"U binding");
            router[i] = new InputRouter(store);
            hall[i] = new ExpeditionHall(path,Data,Config,service,router[i],actions[i].Add,Local)
                { Nickname = "同名勇士", RoomName = "双钟院" };
        }
    }

    static void Spin(Action poll, Func<bool> done, Func<string> detail)
    {
        for(int t=0; t<550 && !done(); ++t) { poll(); if ((t&7)==0) Thread.Sleep(1); }
        Check(done(),detail());
    }

    void Mismatch(bool oldHost)
    {
        int i = oldHost ? host : guest;
        var prior = new LegacyHall(paths[i],Data,Config,profile[i],router[i],actions[i].Add,Local)
            { Nickname="旧版", RoomName="双钟院" };
        var current = hall[1-i];
        try
        {
            if (oldHost) { prior.Open(true,Local,"0"); current.Open(false,Local,prior.Port.ToString()); }
            else { current.Open(true,Local,"0"); prior.Open(false,Local,current.Port.ToString()); }
            Spin(() => { prior.Poll(1f/120,true,false); current.Poll(1f/120,true,false); },
                () => !prior.Active && !current.Active, () => prior.Status+" / "+current.Status);
            Check(prior.Seat==null && current.Seat==null && prior.Status.Contains("版本") && current.Status.Contains("版本") &&
                profile.All(x => x.ActiveAdventures==0),"missed lobby mismatch "+prior.Status+" / "+current.Status);
            Console.WriteLine($"PASS lobby oldHost={oldHost} {LegacyHall.Version} <> {ExpeditionHall.Version}, neither admitted");
        }
        finally { prior.Close(); current.Close(); }
    }

    void PollHalls()
    {
        Keyboard.Use(Empty,Empty);
        hall[guest].Poll(1f/120,true,false);
        hall[host].Poll(1f/120,true,false);
    }

    void Connect()
    {
        hall[host].Open(true,Local,"0");
        hall[guest].Open(false,Local,hall[host].Port.ToString());
        Spin(PollHalls,() => hall.All(h => h.Seat?.Link.Joined==true), () => hall[0].Status+" / "+hall[1].Status);
        for (int i=0; i<2; ++i)
        {
            owner[i]=hall[i].Owner;
            seat[i]=hall[i].Seat;
            var s=seat[i];
            Check(s.Link.LocalSeat==i && s.Link.Host==(i==host) && s.View.Slots.SequenceEqual(locked[i]) &&
                  s.View.Quay.Ticket.PlayerId==owner[i].PlayerId,"wrong admission");
        }
        Check(!G.Send(H.View.Quay.Ticket,Ready),"cross seat ticket accepted");
        OpenRoom();
    }

    void Swords(bool old)
    {
        var all = new[] { InputKey.U,InputKey.F,InputKey.G };
        Tick(all,all); Tick();
        Drive(true);
        int Hits(RaidSeat s) => s.LiftContacts+s.ArcContacts;
        float Cd(RaidSeat s) => s.LiftCooldownMs+s.ArcCooldownMs;
        Check(Frame.Seats.All(s => Hits(s)==0 && Cd(s)==0),"early sword edge");
        var starts=new int[2]; var hits=new int[2]; var seen=new bool[2];
        InputKey[] Keys(int i, int tick)
        {
            var m=Frame.Seats[i];
            if (old) return all;
            if (starts[i]!=0) return Empty;
            var face=m.X<Frame.TargetX ? InputKey.RightArrow : InputKey.LeftArrow;
            if (Math.Abs(m.X-Frame.TargetX)>86) return new[] { face };
            if (Math.Abs(m.Y-Frame.TargetY)>24) return new[] { m.Y<Frame.TargetY ? InputKey.DownArrow : InputKey.UpArrow };
            if (tick%2!=0) return Empty;
            if (m.Mp<Config.Skill(i==0 ? SwordForms.Lift : SwordForms.Arc).mp) return new[] { face,InputKey.X };
            return new[] { face, i==0 ? InputKey.U : InputKey.F };
        }
        for (int tick=0;tick<230;++tick)
        {
            var before=Frame;
            Tick(Keys(host,tick),Keys(guest,tick));
            for (int i=0; i<2; ++i)
            {
                var m=Frame.Seats[i]; var previous=before.Seats[i];
                string id=i==0 ? SwordForms.Lift : SwordForms.Arc;
                var replay=G.View.Battle.Seats[i];
                if (replay.FormId!=null) { Check(replay.FormId==id && Cd(replay)>0,"wrong replicated form"); seen[i]=true; }
                if (m.FormId==null) continue;
                Check(!old && m.FormId==id && m.Orders==null,"wrong local form");
                if (previous.FormId==null)
                {
                    Check(starts[i]==0 && previous.Mp-m.Mp==Config.Skill(id).mp,"duplicate MP cost");
                    starts[i]=Frame.Elapsed;
                }
                if (Hits(m)==Hits(previous)) continue;
                hits[i]=Frame.Elapsed-starts[i]+1;
                Check(Hits(m)==1 && hits[i]==(i==0 ? 12 : 23) && m.CoreDamage-previous.CoreDamage==(i==0 ? 12 : 20),"sword credit");
            }
            if (old && tick==3 || hits.All(t => t>0) && seen.All(x => x)) break;
        }
        if (old) Check(Frame.Seats.All(s => Hits(s)==0 && Cd(s)==0),"legacy recast");
        else
        {
            Check(hits.SequenceEqual(new[] {12,23}) && seen.All(x => x),"sword misses: "+string.Join(",",hits)+
                " starts="+string.Join(",",starts)+" xy/mp: "+string.Join(";",Frame.Seats.Select(m=>$"{m.X},{m.Y},{m.Mp} {m.Feedback}"))+
                $" target={Frame.TargetX}/{Frame.TargetY}");
            var run=G.Link.RunId;
            var state=Mine;
            G.Link.Interrupt();
            Check(G.View==null && !G.Send(Arrived),"stale guest input");
            Spin(PollHalls,() => H.Authority.Resumes==1 && H.Link.Joined && G.Link.Joined && !G.Link.WaitingRelease,
                () => H.Message+" / "+G.Message);
            Check(G.Link.RunId==run && H.Authority.Starts==1 && Remote.Mp==state.Mp && Remote.CoreDamage==state.CoreDamage &&
                Hits(Remote)==1 && Cd(Remote)>0 && Cd(Remote)<Cd(state) && G.View.Slots.SequenceEqual(locked[guest]),"lost sword lock");
            Check(G.Send(Arrived),"guest arrival");
            Wait(() => G.View.Quay.Arrived,"guest arrival ack");
        }
        Drive(false);
        Wait(() => G.View.Quay.Phase==QuayPhase.Settlement,"settlement");
        Check(Frame.Seats.All(s => Hits(s)==(old ? 0 : 1)),"late cast");
        for (int i=0; i<2; ++i)
        {
            var s=seat[i]; var view=s.View;
            Check(view.Claim(s.Link,profile[1-i],owner[1-i],s.Authority)==ExpeditionClaim.Rejected,"cross claim");
            var award=view.Claim(s.Link,profile[i],owner[i],s.Authority);
            Check(award==ExpeditionClaim.FirstWin && view.Claim(s.Link,profile[i],owner[i],s.Authority)==ExpeditionClaim.AlreadyCompleted &&
                  view.Confirm(s.Link,profile[i],award),"duplicate or missing win: "+award);
        }
        Wait(() => G.View.Quay.Phase==QuayPhase.Loading && H.View.Quay.Phase==QuayPhase.Loading,"return");
        Both(Loaded); Both(Arrived);
        for (int i=0; i<2; i++)
        {
            var copy=new ProgressionService(Config,new ProfileStorage(profile[i].StorageDescription),Sword);
            Check(seat[i].View.Quay.Phase==QuayPhase.Lobby && profile[i].ActiveAdventures==0 &&
                copy.Profile.world.worldFlags.Contains(TrialGate.CompletionFlag) &&
                copy.Profile.skillLoadout.Snapshot(copy.CreateBuild()).SequenceEqual(locked[i]) &&
                (!old || !copy.Profile.unlockedSkills.Any(SwordForms.Includes)),"return profile drift");
        }
        Console.WriteLine($"PASS formal hall host={host} legacy={old} hit={hits[0]}/{hits[1]} reconnect={H.Authority.Resumes}, first win once each, back to town, slots reloaded");
    }

    static void Main()
    {
        foreach(bool old in new[]{false,true}) foreach(int host in new[]{0,1})
        {
            var pair=new Controls(host,old);
            try
            {
                if (!old) pair.Mismatch(host==0);
                pair.Connect();
                pair.Swords(old);
            }
            finally { foreach(var h in pair.hall) h.Close(); }
        }
    }
}
