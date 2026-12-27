using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.MistCrossing;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using static DnfPixel.Input.InputActionId;
using static DnfPixel.MistCrossing.PilotEncounter;
using Signal = DnfPixel.MistCrossing.Signal;

static class Replay
{
    const string Maps = "Assets/Resources/TownV02/Mist/", Bank = "Assets/Resources/CampaignSounds/";
    static readonly CombatConfig Config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
        new JsonSerializerOptions { IncludeFields = true });
    static readonly List<string> Log = new List<string>{"group,tick,id,deadlineMs"};
    static readonly HashSet<string> Heard = new HashSet<string>();
    static readonly Dictionary<string,double> Peaks = new Dictionary<string,double>();
    static double ceiling;
    static void Need(bool value,string why) { if (!value) throw new Exception(why); }
    static void Press(MistVoyage v) { v.Input(false,false); v.Input(true,true); }

    sealed class Mix
    {
        internal readonly List<string> Events = new List<string>();
        internal readonly CampaignMixer Mixer = new CampaignMixer();
        readonly string label;
        readonly bool mute;
        internal int T;
        internal Mix(string label,bool mute) { this.label=label; this.mute=mute; Advance(); }
        internal void Advance(int delta=1)
        {
            T += delta;
            var prefs=AudioPrefs.Default;
            prefs.SfxMuted=mute;
            Mixer.Update(T/120.0,Score.Field,prefs,false,true,true);
        }
        internal void Queue(string id,int ms)
        {
            if (id=="Reset") { Mixer.Clear(); return; }
            Events.Add(id);
            var info=SoundBank.Info(id);
            Need(info.ms>0 && (info.rank==0)==(ms>0),"bad sound or deadline: "+id);
            bool ok=Mixer.Emit(id,ms);
            if (mute) { Need(!ok && Mixer.Voices.All(x=>x==null),"muted emitter"); return; }
            Need(ok && Mixer.SfxGain==.64f,"dispatch "+id);
            Heard.Add(id);
            Log.Add($"{label},{T},{id},{ms}");
            ceiling=Math.Max(ceiling,Mixer.Voices.Sum(x=>x==null?0:Peaks[x.Id]));
        }
    }

    static void LoadBank()
    {
        foreach (var file in Directory.GetFiles(Bank,"*.wav"))
        {
            var id=Path.GetFileNameWithoutExtension(file);
            byte[] raw=File.ReadAllBytes(file);
            Need(BitConverter.ToInt32(raw,24)==48000 && raw[22]==1 && raw[34]==16 &&
                Math.Ceiling((raw.Length-44)/96.0)==SoundBank.Info(id).ms,"wav metadata "+id);
            double peak=0;
            for(int i=44;i<raw.Length;i+=2) peak=Math.Max(peak,Math.Abs((int)BitConverter.ToInt16(raw,i))/32768.0);
            Peaks.Add(id,peak);
        }
    }

    // Same owner commands as the upstream P43 and P44 no-damage routes, passed through P42.
    static string Run(string job,bool cable,bool signals,bool mute)
    {
        string name=$"{job}-{(cable?"west":"east")}-{(signals?"lamps":"dodge")}";
        string root = Path.GetFullPath(name+(mute?"-mute":"-live"));
        var owner=new ExpeditionOwner("p67","default");
        var seed=ExpeditionFixture.Open(Config,Path.GetFullPath("seed-"+job),owner,job).Profile.Clone();
        seed.weaponForge.salt=67013; // Two new profiles otherwise have unrelated random forge salts.
        var service=ExpeditionFixture.Open(Config,root,owner,job,seed);
        var game=new Campaign(Config,service.StorageDescription,job);
        game.Sides=new SideStore(game.Service,"default",13);
        var mix=new Mix(name,mute);
        game.AudioCue=mix.Queue;
        var rooms=new MistRooms(game);
        using var voyage=new MistVoyage(File.ReadAllBytes(Maps+"mist-west.bytes"),File.ReadAllBytes(Maps+"mist-east.bytes"),true);
        using var trace=new MemoryStream();
        using var w=new BinaryWriter(trace);
        void Tick(int x=0,int y=0,bool basic=false,bool key=false)
        {
            bool Down(InputActionId k) => k==BasicAttack && basic || k==Interact && key;
            bool Held(InputActionId k) => Down(k) || k==MoveRight && x>0 || k==MoveLeft && x<0 || k==MoveUp && y<0 || k==MoveDown && y>0;
            mix.Advance();
            rooms.Step(voyage,CombatFrameClock.TickMs,Down,Held);
            var b=rooms.Room;
            w.Write(x); w.Write(y); w.Write(basic); w.Write(key);
            w.Write(voyage.Attempt); w.Write((int)voyage.Phase); w.Write((int)voyage.Signal);
            w.Write(b.X); w.Write(b.Y); w.Write(b.Hp); w.Write(b.Mp); w.Write(b.Enemies[0].Health);
            var c=rooms.Crew;
            int n=mix.Events.Count;
            if(c!=null)
            {
                w.Write(c.Tick); w.Write(c.Pose); w.Write(c.Warning); w.Write(c.AimX); w.Write(c.AimY);
                w.Write(c.Locked); w.Write(c.Exposed); w.Write((int)c.Cues); w.Write(c.Lamp);
                rooms.Sounds.Crew(voyage.Attempt,c);
            }
            else
            {
                var p=rooms.Pilot.Pilot;
                w.Write(p.Tick); w.Write(p.Phase); w.Write(p.Pose); w.Write(p.LaneY); w.Write(p.CrestX);
                w.Write(p.GapY); w.Write(p.Hint); w.Write(p.SignalHint); w.Write((int)p.Cues);
                rooms.Sounds.Pilot(voyage.Attempt,p);
            }
            Need(n==mix.Events.Count,"repeated frame");
        }
        int dx=cable?-176:176;
        voyage.Move(dx,0); voyage.Move(0,-56); Press(voyage); Press(voyage);
        rooms.Start(voyage);
        var lost=rooms.Crew;
        for(int t=0;t<1600 && voyage.Fighting;t++) Tick();
        Need(lost.Lost && mix.Events.Last()=="Defeat","wait for loss");
        Press(voyage); rooms.Start(voyage);
        int old=mix.Events.Count;
        rooms.Sounds.Crew(voyage.Attempt-1,lost);
        Need(old==mix.Events.Count,"stale loss");
        for(int t=1;t<7500 && voyage.Fighting;t++)
        {
            int b=(t-1)%360+1;
            bool cut=cable && signals;
            Tick(cable && t<18?1:0,cut?0:b>=199 && b<=227?1:b>=241 && b<=269?-1:0,
                cut ? b==151 || b==232 || b==312 : b==278 || b==354, !cable && signals && b==80);
        }
        Need(rooms.Crew.Won && rooms.Room.Hp==100,"crew route: "+name);
        Need(mix.Events.Contains(cable?"MistSnap":"MistHusk")==signals,"counter: "+name);
        rooms.Clear();
        voyage.Move(0,-48); voyage.Move(-dx,0); Press(voyage);
        rooms.Sounds.Map(voyage); rooms.Sounds.Map(voyage);
        string lamp=cable?"MistFlash":"MistBeam";
        Need(mix.Events.Count(x=>x==lamp)==1,"test lamp");
        voyage.Move(0,-64); Press(voyage); Press(voyage);
        rooms.Start(voyage);
        var p=rooms.Pilot.Pilot;
        var r=rooms.Room;
        for(int t=0;t<18000 && voyage.Fighting;t++)
        {
            int a=p.Age-p.OpenAt;
            bool locked=p.Age>=LockAt+18 && a<0;
            int to=locked || p.Stage==PilotStage.Open ? BossX-68*p.Facing : BossX+68*p.Facing;
            int lane=locked && p.GapVisible ? p.GapY : locked && p.ShowLane ? (p.LaneY<BossY?557:449) : BossY;
            int x=Math.Abs(r.X-to)>4 ? Math.Sign(to-r.X) : 0;
            if(a>=0 && a<Opening && r.Facing!=p.Facing) x=p.Facing;
            Tick(x,Math.Abs(r.Y-lane)>2?Math.Sign(lane-r.Y):0,a==66 || a==150 || game.Summoner && a==196,
                signals && p.Age==LockAt+20 && (cable || p.Phase==2));
        }
        Need(p.Result==PilotResult.Victory && r.Hp==100 && voyage.Phase==MistPhase.Record,"pilot: "+name);
        Need(mix.Events.Contains("MistSwell")==!(cable && signals),"out after flash");
        Need(mix.Events.Contains("MistGap")==!(!cable && signals),"repeat reveal");
        Need(mix.Events.Contains("MistRecede"),"lost return");
        var receipt=new MistRecord(game.Sides);
        using (File.Open(service.StorageDescription+".side.pending.writer",FileMode.CreateNew,FileAccess.ReadWrite,FileShare.None))
        {
            receipt.Save(voyage);
            rooms.Sounds.Map(voyage);
            Need(game.Sides.Pending && !mix.Events.Contains("MistFerryLamp"),"false receipt");
        }
        receipt.Save(voyage);
        rooms.Sounds.Map(voyage); rooms.Sounds.Map(voyage);
        int saved=mix.Events.Count;
        new MistRooms(game).Sounds.Map(voyage);
        Need(saved==mix.Events.Count,"reopening complete screen played an old test signal");
        Need(voyage.Phase==MistPhase.Complete && mix.Events.Count(x=>x=="MistFerryLamp")==1,"lamp not once");
        Press(voyage);
        Need(voyage.Exit==Exit.Quay,"return");
        var disk=ExpeditionFixture.Reload(Config,root,owner,job);
        w.Write(ProfileCodec.Encode(disk.Profile));
        w.Write(string.Join("/",mix.Events));
        w.Flush();
        return $"{name},{mix.T-1},{mix.Events.Count},{Convert.ToHexString(SHA256.HashData(trace.ToArray()))}";
    }

    static void Edges()
    {
        var mix=new Mix("edge",false);
        var sound=new MistAcoustics(mix.Queue,false);
        sound.Map(new MistVoyage(null,null,false));
        Need(mix.Events.Count==0,"missing map");
        foreach(int press in new[]{0,LockAt})
        {
            int attempt=press+1;
            var pilot=new PilotEncounter(Route.Cable,Signal.ShortFlash);
            sound.Begin(attempt);
            mix.Events.Clear();
            for(int t=0;t<=OutAt;t++)
            {
                mix.Advance();
                pilot.Advance(370,500,BossHp,t>=press);
                sound.Pilot(attempt,pilot);
                sound.Pilot(attempt,pilot);
            }
            string[] expected=press==0?new[]{"MistOar","MistSpent","MistPin","MistSwell"}:new[]{"MistOar","MistFlash"};
            Need(mix.Events.SequenceEqual(expected),"held, simultaneous or stale cue");
        }
        var m=mix.Mixer;
        double now=10;
        foreach(string disruption in new[]{"master","sfx","focus","device","pause"})
        {
            var prefs=AudioPrefs.Default;
            m.Update(++now,Score.Field,prefs,false,true,true);
            Need(m.Emit("MistPin",600),"initial pin");
            prefs.Muted=disruption=="master";
            prefs.SfxMuted=disruption=="sfx";
            m.Update(now+=.01,Score.Field,prefs,disruption=="pause",disruption!="focus",disruption!="device");
            Need(m.Voices.All(x=>x==null) && !m.Emit("MistTaut",800),"clear "+disruption);
            m.Update(now+=.01,Score.Field,AudioPrefs.Default,false,true,true);
            Need(m.Voices.All(x=>x==null) && m.Emit("MistSwoop",800),"restore "+disruption);
        }
        Console.WriteLine("PASS missing map; early hold; exact lock; mute/focus/device/pause clear and restore");
    }

    static void CatchUp()
    {
        var owner=new ExpeditionOwner("p67","default");
        var job=CharacterClassCatalog.Swordsman;
        var service=ExpeditionFixture.Open(Config,Path.GetFullPath("catch-up"),owner,job);
        var game=new Campaign(Config,service.StorageDescription,job);
        game.Sides=new SideStore(game.Service,"default",13);
        var mix=new Mix("catch-up",false);
        game.AudioCue=mix.Queue;
        var rooms=new MistRooms(game);
        using var v=new MistVoyage(File.ReadAllBytes(Maps+"mist-west.bytes"),File.ReadAllBytes(Maps+"mist-east.bytes"),true);
        v.Move(-176,0); v.Move(0,-56); Press(v); Press(v);
        rooms.Start(v);
        void Frame(bool pause=false) { mix.Advance(6); rooms.Step(v,50f,_=>false,_=>false,back:pause); }
        for(int frame=0;frame<14;frame++) Frame();
        int tick=rooms.Crew.Tick;
        Need(tick>73 && rooms.Crew.Cues==CrewCue.None && mix.Events.Single()=="MistHaul","skipped intermediate cue");
        Frame(true); Frame(); Frame(true);
        Need(rooms.Crew.Tick==tick && mix.Mixer.Voices.All(q=>q==null),"pause leaked");
        for(int frame=0;frame<12;frame++) Frame();
        Need(mix.Events.SequenceEqual(new[]{"MistHaul","MistTaut"}),"resume replayed");
        Console.WriteLine("PASS 50 ms frames: intermediate cue, pause, resume and next lock");
    }

    public static void Main()
    {
        LoadBank();
        Edges();
        CatchUp();
        foreach(var job in new[]{CharacterClassCatalog.Swordsman,CharacterClassCatalog.Summoner})
        foreach(bool cable in new[]{true,false})
        foreach(bool signals in new[]{true,false})
        {
            string result=Run(job,cable,signals,false);
            Need(result==Run(job,cable,signals,true),"mute changed state "+result);
            Console.WriteLine(result);
        }
        Need(ceiling<1,"peak bound");
        Need(Heard.SetEquals(Peaks.Keys),"missing: "+string.Join(",",Peaks.Keys.Except(Heard)));
        Console.WriteLine($"PASS all {Heard.Count} clips heard by mixer; 8 pairs, matching ticks, HUD, commands, saves");
        File.WriteAllLines("timeline.csv",Log);
        Console.WriteLine($"peak bound {ceiling:F3}");
    }
}
