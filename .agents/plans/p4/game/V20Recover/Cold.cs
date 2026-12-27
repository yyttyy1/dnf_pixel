using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.P101;
using DnfPixel.P102;
using DnfPixel.P103;
using DnfPixel.P54;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
#if DEVELOPMENT_BUILD && V20_RECOVER_SAMPLES
using DnfPixel.V20Recover;
#endif

static partial class Cold
{
#if DEVELOPMENT_BUILD && V20_RECOVER_SAMPLES
    static CombatConfig config;
    static string phase;
    static int checks;
    static void Need(bool ok, string label)
    {
        if (!ok) throw new InvalidDataException(phase + ": " + label);
        checks++;
    }
    static int first=6;
    static string Root(int n) => Path.GetFullPath("Synthetic/roll"+first+"/seat"+n);
    static string Player(int n) => (n+1).ToString("D32");
    static void Init(int n)
    {
        string root = Root(n);
        var roster = new CharacterRoster(root);
        void Add(string file, string job)
        {
            var profile = RaidProfiles.Create(new ProgressionCatalog(config), job, "C");
            profile.seed = Seed(first);
            new ProfileStorage(file).Save(profile);
            File.WriteAllText(Path.Combine(Path.GetDirectoryName(file),"expedition.id"), Player(n));
        }
        Add(roster.SavePath("default"), "swordsman");
        roster.Create("月", "summoner", path => Add(path,"summoner"));
        if (n == 0) roster.Select("default");
    }
    static int Seed(int first=6)
    {
        var profile = new GameProfile();
        profile.weaponForge.salt = 19;
        var owner = new ExpeditionOwner("control", "default");
        for (int i=100; i<200; ++i)
        {
            profile.seed = i;
            var oracle = new Budget(owner.PlayerId, owner.CharacterId, "swordsman", true, true);
            for (int n=1; n<=6; ++n)
            {
                var req = new WinStamp(owner,"echo:"+n,EchoReceipt.SeedFor(profile,n)).Share;
                oracle.Apply(req,null,_=>true);
                if (oracle.Progress==0) { if(n==first) return i; break; }
            }
        }
        throw new InvalidDataException();
    }
    static Recipient Load(int n, bool reserve=false)
    {
        string root=Root(n);
        var roster = new CharacterRoster(root);
        var id = roster.Slots[reserve ? 1-n : n].Id;
        var owner = new ExpeditionOwner(Player(n), id);
        var g = new Campaign(config, roster.SavePath(id), roster.Get(id).ClassId);
        g.Sides = new SideStore(g.Service, id);
        return new Recipient(root, owner, g, SampleJournal.Open(root+"/Solo/"+id,true));
    }
    static void Inspect(int n, string label, int wins, bool ground=false)
    {
        var target=Load(n);
        using var store=target.Open();
        var s=store.Read();
        var b=SampleBudget.Read(s);
        Need(b.Receipts==wins && s.Progress==wins%first && s.Inventory.Length==wins/first-(ground?1:0) &&
            s.Sand==(ground ? 1 : 0) && (wins==0 || store.Status=="current"), label+"/"+store.Status);
        if (!ground) Need(s.Inventory.SequenceEqual(b.Inventory),"P54 awards");
        var other=Load(n,true);
        using var empty=other.Open();
        Need(other.RecoverSolo()=="inactive" && empty.Read().Revision==0 && !File.Exists(empty.SavePath),"reserve");
        File.AppendAllText("trace.tsv",$"{phase}\t{label}\t{s.Job}\t{b.Receipts}\t{s.Progress}\t{s.Inventory.Length}\t{s.Sand}\t0\n");
    }
    static void Echo(int n, int number, bool stop=false)
    {
        var target=Load(n);
        var game=target.Game;
        Need(SoloRun.Enter(game,target.Owner,0,true)!=null,"echo");
        var pilot=new EchoPilot();
        using (stop ? Projection.Block(game.Service.StorageDescription) : null)
            for(int t=0;t<30000 && game.Running;t++) game.Tick(pilot.Read(game,t));
        var r=game.Echo.Victory;
        Need(r?.Number==number && game.EchoPending==stop,"echo intent");
        var intent=target.Solo.Load(target.Solo.PathFor("echo:"+number));
        Need(intent.Seed==r.Seed && !target.Solo.Put(intent with {Seed=r.Seed+1}),"no reroll");
        if (stop && n==0) Need(game.Service.TryCommitAtomic(p=>p.echo.Record(r),out _),"original record");
    }
    static FileStream Hold(string path) => new FileStream(path,FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.None);
    static void Single(int n)
    {
        var t=Load(n);
        var g=t.Game;
        using var store=t.Open();
        switch(phase)
        {
            case "init":
                Need(SampleJournal.Open("invalid")==null && t.RecoverSolo()=="empty","off");
                Inspect(n,"new",0); break;
            case "echo-win":
                Echo(n,1,true); Inspect(n,n==0 ? "recorded" : "before-record",0); break;
            case "echo-grant":
                Need(g.EchoPending==(n==0),"cold pending");
                using (Projection.Block(g.Service.StorageDescription)) Need(t.RecoverSolo()=="unconfirmed","profile lock");
                Need(t.RecoverSolo(false)=="granted","stop after profile");
                using (Hold(store.LockPath)) Need(t.RecoverSolo()=="write_failed","sample lock");
                Need(!g.EchoPending && g.P.echo.Wins==1,"grant");
                Inspect(n,"grant-no-share",0); break;
            case "echo-retry":
                Need(!g.EchoPending && t.RecoverSolo()=="ok" && t.RecoverSolo()=="empty","echo retry");
                Inspect(n,"paid-once",1); break;
            case "echo-five":
                for (int i=2; i<=5; i++)
                {
                    Echo(n,i);
                    Need(Load(n).RecoverSolo()=="ok","echo settle");
                    Inspect(n,"paid-"+i,i);
                }
                break;
            case "sides":
                var before=File.ReadAllBytes(store.SavePath);
                Check.ExerciseSides(g);
                Need(t.RecoverSolo()=="empty" && before.SequenceEqual(File.ReadAllBytes(store.SavePath)),"side writes");
                Inspect(n,"side-clears",5); break;
            case "trial":
                var exchange=new StoneExchange(store,true);
                Need(exchange.Confirm(exchange.PreviewSalvage(store.Read().Inventory.Single().InstanceId))=="ok","grind");
                Need(t.EnterTrial(),"trial");
                for(int j=0;j<8000 && g.Running;j++) g.Tick(RaidPilot.Next(g.Trial.Sample,0).Combat);
                Need(t.ConfirmTrial(),"trial ending");
                Inspect(n,"rematch-staged",7,true); break;
            case "resume":
                Need(t.RecoverSolo()=="ok" && t.RecoverSolo()=="empty","rematch delivered");
                Inspect(n,"grind-preserved",8,true); break;
            case "audit":
                Need(t.RecoverSolo()=="empty" && g.P.echo.Wins==5 && g.Ended &&
                    g.P.world.claimedWorldRewards.Count(s=>s.StartsWith("expedition.v1."))==1,"profile");
                Inspect(n,"durable",8,true); break;
            default: throw new ArgumentException(phase);
        }
    }
    static void Main(string[] args)
    {
        if (args.Length!=2 || args[0]!="--synthetic") throw new ArgumentException();
        phase=args[1];
        SampleJournal.CheckRoot(Root(0));
        CultureInfo.CurrentCulture=CultureInfo.InvariantCulture;
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllBytes("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields=true });
        if (phase=="init")
        {
            Init(0); Init(1);
            File.WriteAllText("trace.tsv","phase\tevent\tjob\tshares\tprogress\titems\tsand\treserve\n");
        }
        if (phase.StartsWith("early"))
        {
            foreach(int at in new[]{4,5})
            {
                first=at;
                int n=at-4;
                if (phase=="early-win")
                {
                    Init(n);
                    for (int i=1;i<=at;i++)
                    {
                        Echo(n,i);
                        if (i<at) Need(Load(n).RecoverSolo()=="ok","advance");
                    }
                    Inspect(n,$"seed-{Seed(at)}-pending",at-1);
                }
                else
                {
                    var target=Load(n);
                    using var store=target.Open();
                    Need(store.SetRoom(true)=="ok" && target.RecoverSolo()=="locked" && store.SetRoom(false)=="ok","room");
                    using (Hold(store.LockPath)) Need(target.RecoverSolo()=="write_failed","early lock");
                    Inspect(n,"locked",at-1);
                    Need(target.RecoverSolo()=="ok" && target.RecoverSolo()=="empty","early once");
                    Inspect(n,"early-"+at,at);
                }
            }
        }
        else if (char.IsDigit(phase.Last())) Pair(phase.Last()-'0');
        else { Single(0); Single(1); }
        File.AppendAllText("process.tsv",$"{phase}\t{Environment.ProcessId}\t{checks}\n");
        Console.WriteLine($"{phase}: {checks} checks, seed {Seed()}");
    }
#else
    static void Main()
    {
        if (typeof(Cold).Assembly.GetType("DnfPixel.V20Recover.Recipient")!=null || Directory.Exists("Synthetic"))
            throw new Exception("sample gate");
        Console.WriteLine("OFF: no recipient");
    }
#endif
}

#if DEVELOPMENT_BUILD && V20_RECOVER_SAMPLES
static partial class Check
{
    internal static void ExerciseSides(Campaign g)
    {
        var r=Night(g,!g.Summoner);
        Need(g.Sides.State.MistSail && Mirror(1).Eligible && r.RunId!=null,"side victories");
    }
}
#endif
