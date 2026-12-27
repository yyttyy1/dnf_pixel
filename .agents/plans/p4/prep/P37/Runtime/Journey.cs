using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static System.IO.Path;

// Offline fixture only. Use the same key edges, campaign and room receipts as the J26 replay.
namespace P37
{
    internal sealed partial class Journey
    {
        static CombatConfig config;
        static StreamWriter log;
        static ILookup<string,string[]> tape;
        readonly string route, job, lane, forks;
        string Folder => Combine("cases",route);
        string FileAt(string name, string side) => Combine(Folder,name,side,"save.json");
        static string State(Campaign g) => ProfileCodec.Encode(g.P);
        static string Bytes(string file) => File.Exists(file) ? Convert.ToBase64String(File.ReadAllBytes(file)) : "-";
        static string Disk(string file) => Bytes(file)+"|"+Bytes(file+".bak");
        static string[] Lines(string csv) => File.ReadAllLines(csv+".csv").Skip(1).ToArray();
        static int XP(GameProfile p) => config.progression.Where(r=>r.level<p.level).Sum(r=>r.expToNext)+p.experience;
        static void Need(bool yes,string why) { if(!yes) throw new InvalidDataException(why); }
        static string Write(string file,string text)
        {
            Directory.CreateDirectory(GetDirectoryName(file));
            Need(!File.Exists(file),"fixture reused: "+file);
            File.WriteAllText(file,text);
            return file;
        }
        static FileStream Block(string file) => new FileStream(file+".writer",FileMode.OpenOrCreate,
            FileAccess.ReadWrite,FileShare.None,1,FileOptions.DeleteOnClose);

        // The only randomized fields left after seeding are chapter request IDs. Assert their
        // uniqueness before replacing just the GUID suffix in exported synthetic copies.
        static string Export(GameProfile live)
        {
            var p=live.Clone();
            var requests=p.processedRequestIds;
            Need(requests.Distinct().Count()==requests.Count,"duplicate request");
            for(int n=0;n<requests.Count;n++)
            {
                string s=requests[n];
                if(!s.StartsWith("chapter:",StringComparison.Ordinal)) continue;
                int at=s.LastIndexOf(':')+1;
                Need(Guid.TryParseExact(s.Substring(at),"N",out _),"request format");
                requests[n]=s.Substring(0,at)+(n+1).ToString("x32");
            }
            return SaveEnvelope.Create(ProfileCodec.Encode(p),6);
        }

        static Campaign Read(string file)
        {
            string pair=Disk(file);
            var g=new Campaign(config,file);
            Need(new ProfileStorage(file).Load().Status==ProfileLoadStatus.Current && pair==Disk(file) &&
                ProfileCodec.Encode(SaveEnvelope.Decode(File.ReadAllText(file),out int v,out _))==State(g) && v==6,
                "unstable reload: "+file);
            return g;
        }

        Journey(string job,string lane)
        {
            this.job=job; this.lane=lane; route=job+"-"+lane;
            forks=lane=="standard" ? "AAA" : lane=="bridge" ? "BBB" : "ABA";
        }

        static void Main(string[] args)
        {
            var dir=new DirectoryInfo(Environment.CurrentDirectory);
            Need(args.Single()=="p37" && dir.Parent.Name=="p4-prep-p37" && dir.Name.StartsWith("j26-") &&
                !Directory.Exists("cases") && !Directory.Exists("work"),"fresh P37 directory required");
            config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
                new JsonSerializerOptions{IncludeFields=true});
            tape=Lines("frames.rle").Select(line=>line.Split(',')).Where(r=>r[2]=="main" || r[2]=="retry")
                .ToLookup(r=>r[0]+"/"+r[1]);
            using(log=new StreamWriter("actual.jsonl"){AutoFlush=true})
            foreach(string lane in new[]{"standard","bridge","clock"})
            {
                var sword=new Journey("swordsman",lane);
                var staff=new Journey("summoner",lane);
                sword.Run(); staff.Run();
                sword.SwitchSeats(staff);
            }
        }

        void Run()
        {
            Console.WriteLine("REPLAY "+route);
            string file=GetFullPath(Combine("work",route,"story","save.json"));
            var g=new Campaign(config,file,job);
            Need(g.Service.TryCommitAtomic(p=>{p.weaponForge.salt=job=="swordsman"?19:23; return null;},out var why),why);
            Need(g.P.seed==20261224 && g.P.level==1 && g.P.claimedRewards.Count==0,"new seat");
            int slot=0;
            foreach(var row in Lines("journey").Select(l=>l.Split(',')).Where(r=>r[0]==route))
            {
                int count=g.P.claimedRewards.Count, chapter=count/9+1;
                bool survey=count==2 && lane!="standard";
                if(survey)
                {
                    Need(g.OpenSite(lane) && g.SiteRoutes,"repair offer");
                    g.PickSiteRow(1);
                    g=Read(file);
                    Need(g.P.world.landmarkChoice==lane && XP(g.P)==150,"repair");
                }
                if(route=="summoner-clock" && slot<4 && g.P.level>=new[]{14,22,32,44}[slot])
                {
                    string skill="summoner_"+new[]{"drive","recall","feather","shelter"}[slot];
                    Need(g.SetSkill(Campaign.Slots[slot%3],slot==3?"summoner_drive":null,skill),g.Message);
                    slot++;
                }
                string kind=survey ? "survey" : count%9==7 ? "victory" : count%9==8 ? "delivery" : null;
                string id=$"C{chapter}-{kind}";
                if(kind!=null) Write(FileAt(id,"before"),Export(g.P));
                int frames=Step(g,false);
                g=Read(file);
                Need(g.Walking && !g.Pending && g.P.level==int.Parse(row[2]) && XP(g.P)==int.Parse(row[3]) &&
                    g.P.encounterCounter==int.Parse(row[4]) && g.P.claimedRewards.Count==int.Parse(row[5]) &&
                    string.Join("|",g.P.claimedRewards.Skip(count))==row[6] && g.ReadSummit().Ready==bool.Parse(row[8]),
                    route+" differs from J26: "+string.Join(",",row));
                if(kind==null) continue;
                Write(FileAt(id,"after"),Export(g.P));
                Recover(id,chapter,kind,frames);
                if(kind=="delivery")
                {
                    Need(g.P.level==new[]{10,20,35,50}[chapter-1] && g.P.claimedRewards.Count==9*chapter,"chapter close");
                    Damage(id,chapter);
                    if(job=="swordsman") Upgrade(id,chapter);
                }
            }
            Need(g.P.claimedRewards.Count==36 && g.P.level==50 && XP(g.P)==76433 && g.CanEcho &&
                g.P.encounterCounter==(lane=="standard"?16:14),"50/36");
            if(lane!="standard") Backfill(g);
            Echo(file);
            Console.WriteLine("PASS "+route);
        }

        int Step(Campaign g,bool backfill)
        {
            Need(g.Walking && g.OpenSite("gate") && g.SiteRoutes,"gate");
            int index=backfill ? g.PatrolOffer : 0;
            string title=g.Options[index].name, node=title.Split(' ')[0];
            if(title.Contains("选路"))
            {
                node=node.Substring(0,3)+forks[node[1]-'2'];
                index=g.Options.FindIndex(o=>o.name.StartsWith(node+" "));
                Need(index>=0,"fork");
            }
            g.PickSiteRow(index);
            if(!title.Contains("出发") && !backfill) return 0;
            if(node=="C1-01")
            {
                for(int t=0;t<500 && g.Trail.Near!=TrailStop.Stone;t++) g.Trail.Move(1,0);
                Need(g.Trail.Near==TrailStop.Stone,"approach");
                g.UseTrailStop();
            }
            var controls=new CampaignControls(g,new InputRouter(new InputSettingsStore(GetFullPath("work/keys.json"))));
            UnityKeyboardAdapter.Set(0,0,InputKey.None);
            int tick=0;
            foreach(var r in tape[(backfill?job+"-standard":route)+"/"+node])
            {
                Need(tick+1==int.Parse(r[3]),"discontinuous tape");
                int end=int.Parse(r[4]), x=int.Parse(r[5]), y=int.Parse(r[6]);
                var key=Enum.Parse<InputKey>(r[7]);
                while(tick<end && g.Running)
                {
                    UnityKeyboardAdapter.Set(x,y,key);
                    controls.Frame(CombatFrameClock.TickMs);
                    tick++;
                }
                if(backfill && !g.Running) break;
                Need(tick==end,"unexpected end: "+route+"/"+node+" "+tick+"/"+end);
            }
            Need(tick>0 && (g.Pending || g.Cleared),$"{route}/{node} stalled at {tick}: {g.Message}");
            if(g.Cleared) g.Confirm();
            return tick;
        }
    }
}
