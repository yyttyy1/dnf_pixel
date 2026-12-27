using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;
using M4.SoloTrial;
using static System.IO.Path;

// Offline fixture. The only inputs are siblings built by the same run.py invocation.
static partial class Audit
{
    static CombatConfig config;
    static string Hash(string f) => Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(f)));
    static string Disk(string f) => Hash(f)+":"+(File.Exists(f+".bak")?Hash(f+".bak"):"-");
    static string State(Campaign g) => ProfileCodec.Encode(g.P);
    static void Need(bool ok,string reason) { if(!ok) throw new InvalidDataException(reason); }
    static FileStream Block(string file) => new FileStream(file+".writer", FileMode.OpenOrCreate,
        FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose);
    static string Fresh(string name)
    {
        Need(!Directory.Exists(name), "fresh directory required: "+name);
        return Directory.CreateDirectory(name).FullName;
    }
    static string Tree(string dir) => string.Join("\n",Directory.GetFiles(dir,"*",SearchOption.AllDirectories)
        .OrderBy(x=>x,StringComparer.Ordinal).Select(p=>GetRelativePath(dir,p)+":"+Hash(p)));
    static void Clone(string src,string dst)
    {
        Fresh(dst);
        foreach(string name in Directory.GetFiles(src,"*",SearchOption.AllDirectories))
        {
            string path=Combine(dst,GetRelativePath(src,name));
            Directory.CreateDirectory(GetDirectoryName(path));
            File.Copy(name,path);
        }
        Need(Tree(src)==Tree(dst),"tree copy differs");
    }
    static void Main(string[] args)
    {
        var dir=new DirectoryInfo(Environment.CurrentDirectory);
        Need(args.Single()=="p75" && dir.Name=="p75" && dir.Parent.Name.StartsWith("audit-") &&
            dir.Parent.Parent.Name=="p4-prep-p75" && !Directory.Exists("work"),"fresh P75 scratch required");
        config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions{IncludeFields=true});
        using(var csv=new StreamWriter("endings.csv"){AutoFlush=true})
        {
            csv.WriteLine("input,lane,preset,class,level,claims,echoWins,direct,patterns,firstTicks,replayTicks,flags,writeLock,rematch");
            foreach(var lane in new[]{"standard","bridge","clock"})
            {
                foreach(var preset in new[]{"build_a","build_b","build_c"})
                {
                    string source=GetFullPath(Combine("..","g09",lane+"-"+preset));
                    var roster=new CharacterRoster(source);
                    Need(!roster.Locked && roster.Count==2,"G09 pair");
                    foreach(var slot in roster.Slots)
                        Ending(csv,"G09",lane,preset,slot.ClassId,roster.SavePath(slot.Id));
                }
                foreach(string job in new[]{"swordsman","summoner"})
                    Ending(csv,"P37",lane,"build_a",job,Story(job,lane,"delivery","after"));
            }
        }
        using(var csv=new StreamWriter("migration.csv"){AutoFlush=true})
        {
            csv.WriteLine("case,tier,patterns,stock,preAck,pendingEcho,oldXP,newLevel,claims,ack,settings,remap,rollback");
            for(int tier=0;tier<=3;tier++)
            foreach(int patterns in new[]{0,7})
            foreach(int stock in new[]{0,1}) Migrate(csv,tier,patterns,stock);
        }
    }

    static string Story(string job,string lane,string eventName,string side) =>
        GetFullPath(Combine("..","p37","cases",job+"-"+lane,"C4-"+eventName,side,"save.json"));

    static void Ending(StreamWriter csv,string input,string lane,string preset,string job,string source)
    {
        string id=string.Join("-",input,lane,preset,job);
        string path=Combine(Fresh(Combine("work","solo",id)),"save.json");
        File.Copy(source,path);
        var g=new Campaign(config,path,job);
        var e=g.P.echo;
        bool full=input=="G09";
        Need(!g.Ended && g.P.classId==job && g.P.activePresetId==preset && g.P.level==50 &&
            g.P.claimedRewards.Distinct().Count()==36 && e.Found.Count==0 && e.Pending==null &&
            e.Wins==(full?15:0) && e.Rewarded==(full?14:0) && e.Bought.Count==(full?7:0) && e.Pieces==0,
            id+" unexpected preconditions");
        string before=State(g), pair=Disk(path);
        int Fight(bool initial)
        {
            Need(g.ReadSummit().Ready && g.StartSoloTrial(),id+" admission");
            int stages=0;
            while(g.Running && g.Trial.Elapsed<8000)
            {
                var frame=g.Trial.Sample;
                Need(frame.Seats.Length==1 && frame.Seats[0].Job==job,"wrong solo seat");
                stages|=1<<frame.Step;
                g.Tick(RaidPilot.Next(frame,0).Combat);
            }
            Need(stages==63 && g.Cleared && g.Trial.BossHp==0 && initial==(g.Trial.PendingEndingId!=null),
                id+" trial "+g.Trial.Failure);
            return g.Trial.Elapsed;
        }
        int first=Fight(true);
        string ticket=g.Trial.PendingEndingId;
        using(Block(path)) { g.Confirm(); g.Confirm(); }
        Need(g.Pending && g.Trial.PendingEndingId==ticket && !g.Ended && pair==Disk(path) && before==State(g),"locked ending");
        g.Confirm();
        var compare=g.P.Clone();
        Need(g.Ended && g.Walking && !g.Pending && !g.Trial.TryRecordEnding(ticket,out _) &&
            compare.world.worldFlags.Remove(TrialGate.CompletionFlag) && ProfileCodec.Encode(compare)==before &&
            Hash(path+".bak")==Hash(source),"unexpected solo reward");
        string saved=State(g), disk=Disk(path);
        g=new Campaign(config,path,job);
        Need(g.Ended && State(g)==saved,"lost ending");
        int replay=Fight(false);
        using(Block(path)) g.Confirm();
        Need(!g.Pending && g.Walking && g.Ended && Disk(path)==disk && State(g)==saved &&
            State(new Campaign(config,path,job))==saved,"rematch paid");
        csv.WriteLine($"{input},{lane},{preset},{job},50,36,{e.Wins},{e.Found.Count},{e.Bought.Count},{first},{replay},1,recovered,unchanged");
    }
}
