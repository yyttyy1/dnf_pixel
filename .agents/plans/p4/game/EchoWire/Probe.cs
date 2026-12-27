using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Security.Cryptography;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Progression;

// Standalone managed harness, compiled twice against the original and repaired readers.
static class Probe
{
    const string Version = "1.3-party-1";
    static readonly ProgressionCatalog Catalog = new ProgressionCatalog(JsonSerializer.Deserialize<CombatConfig>(
        File.ReadAllText("Assets/Data/Campaign.json"), new JsonSerializerOptions { IncludeFields=true }));
    static readonly string[] Jobs = { "swordsman", "summoner" };
    static void Check(bool ok, string why) { if (!ok) throw new Exception(why); }
    static string Hash(string s) => Convert.ToHexString(SHA256.HashData(Encoding.ASCII.GetBytes(s))).ToLowerInvariant();

    static GameProfile Make(string job, long wins)
    {
        var p = RaidProfiles.Create(Catalog,job,"A");
        p.echo.Wins = p.echo.Rewarded = wins;
        p.encounterCounter = wins==long.MaxValue ? 0 : 7;
        p.market = MarketBook.Start(p);
        p.market.Stock.Add("shop:private",2);
        p.market.Revision = 17;
        p.gold = 514;
        if (wins==4)
            foreach (var id in new[]{"dial_compass","pulley_bracelet"})
                Check(p.echo.Buy(id)==null && p.echo.Turn(p,p.activePresetId,id,true)==null,"turn");
        if (wins==9)
        {
            p.echo.Found.AddRange(EchoPattern.All.Select(x=>x.Item));
            p.echo.Rewarded = p.echo.Found.Count;
        }
        return p;
    }

    static void Round(bool original, string job, long wins)
    {
        var p = Make(job,wins);
        string before = ProfileCodec.Encode(p);
        string wire = RaidBuildLock.Pack(p);
        var clean = p.Clone();
        clean.encounterCounter = 0;
        clean.market = MarketBook.Start(clean);
        clean.gold = 0;
        Check(RaidBuildLock.Pack(clean)==wire && Convert.FromBase64String(wire)[0]==1,"market leaked or format changed");
        using var gate = new RaidBuildLock(Catalog,Version,"round");
        bool ok = gate.TryEnterWire(0,job,Version,wire,out var seat,out var reason);
        Check(ok==(!original || wins<3),job+"/"+wins+"/"+reason);
        string result = "accepted", round="-";
        if (!ok)
        {
            Check(seat==null && reason=="市场轮次、货架或订单数量异常", reason);
            result="market-rejected";
        }
        else
        {
            var q = RaidBuildWire.Read(wire);
            Check(q.market.Round==wins/3 && q.echo.Wins==wins && q.echo.Rewarded==p.echo.Rewarded &&
                q.market.Revision==0 && q.market.Stock.Count==0 && q.market.Orders.Count==0 && q.market.Mails.Count==0 &&
                q.market.Exchange=="" && q.gold==0 && q.encounterCounter==0,"projected state");
            Check(q.classId==job && RaidBuildLock.Pack(q)==wire && seat.Fingerprint==Hash(wire) &&
                seat.ClassId==job && seat.PresetId==p.activePresetId &&
                gate.TryEnter(0,job,Version,p,out var again,out _) && ReferenceEquals(seat,again),"wire round trip");
            Check(q.echo.Used(q.activePresetId)==(wins==4?2:0) && p.echo.Bought.All(seat.Reversed),"reverse faces");
            round = q.market.Round.ToString();
        }
        Check(ProfileCodec.Encode(p)==before,"source mutated");
        Console.WriteLine($"{job},{wins},{p.echo.Rewarded},{p.market.Round},{p.echo.Bought.Count},{Hash(wire)},{result},{round}");
    }

    static int EchoStart(byte[] payload)
    {
        using var r = new BinaryReader(new MemoryStream(payload));
        void List() { int count=r.ReadByte(); while (count-->0) r.ReadString(); }
        r.ReadByte(); r.ReadString(); r.ReadInt32(); r.ReadString(); r.ReadInt32(); r.ReadInt32();
        List(); r.ReadString(); List(); List(); List();
        return (int)r.BaseStream.Position;
    }

    static void Reject()
    {
        using var gate = new RaidBuildLock(Catalog,Version,"room");
        using var log = new StreamWriter("denied.csv");
        log.WriteLine("case,reason");
        var p = Make(Jobs[0],4);
        string valid = RaidBuildLock.Pack(p);
        byte[] bytes = Convert.FromBase64String(valid);
        int start = EchoStart(bytes);
        Check(BitConverter.ToInt64(bytes,start)==4 && BitConverter.ToInt64(bytes,start+8)==4,"echo offsets");
        string Change(int offset, byte[] chunk)
        {
            var copy = (byte[])bytes.Clone();
            chunk.CopyTo(copy,offset);
            return Convert.ToBase64String(copy);
        }
        void Deny(string name, string bad, string version=Version)
        {
            Check(!gate.TryEnterWire(0,"first",version,bad,out var seat,out var why) && seat==null && why!="" &&
                !why.Contains("已锁定"),name+": "+why);
            log.WriteLine(name+","+why);
        }
        Deny("rules",valid,"other");
        Deny("empty","");
        Deny("over-limit",new string('A',RaidBuildWire.Limit+1));
        Deny("not-ascii",valid+"例");
        Deny("not-base64","*");
        Deny("unknown-format",Change(0,new byte[]{2}));
        Deny("short",Convert.ToBase64String(bytes[..^1]));
        Deny("trailing",Convert.ToBase64String(bytes.Append((byte)1).ToArray()));
        Deny("noncanonical",valid+" ");
        Deny("wins-negative",Change(start,BitConverter.GetBytes(-1L)));
        Deny("over-rewarded",Change(start+8,BitConverter.GetBytes(5L)));
        Deny("under-rewarded",Change(start+8,BitConverter.GetBytes(3L)));
        Deny("not-full",Change(start,BitConverter.GetBytes(5L)));
        Deny("unknown-pattern",Change(start+19,new byte[]{(byte)'?'}));
        void RejectSource(string name, GameProfile bad)
        {
            Check(!gate.TryEnter(0,"first",Version,bad,out var seat,out var why) && seat==null && why!="" &&
                !why.Contains("已锁定"),name);
            log.WriteLine(name+","+why);
        }
        var q = p.Clone(); q.market.Round++;
        RejectSource("bad-source-market",q);
        q = Make(Jobs[0],long.MaxValue); q.encounterCounter=1;
        RejectSource("market-overflow",q);
        q = p.Clone(); q.echo.Found.Add(q.echo.Bought[0]);
        RejectSource("duplicate-pattern",q);
        q = p.Clone(); q.claimedRewards.Remove("c4_q05_close");
        RejectSource("missing-close",q);
        q = p.Clone(); q.echo.Pending = new EchoReceipt(5,EchoReceipt.SeedFor(q,5),"C1-04","",false);
        RejectSource("pending",q);
        Check(gate.TryEnterWire(0,"first",Version,valid,out var first,out _),"refusal consumed seat");
        Check(!gate.TryEnter(1,"first",Version,Make(Jobs[1],6),out _,out _) &&
            gate.TryEnter(1,"second",Version,Make(Jobs[1],6),out _,out _) && gate.Seal(2),"dual lock");
        Check(!gate.TryEnter(0,"first",Version,Make(Jobs[0],6),out _,out _) &&
            !gate.TryResume(1,"second","room",first.Fingerprint,out _) &&
            gate.TryResume(0,"first","room",first.Fingerprint,out var recovered) && ReferenceEquals(recovered,first),"resume");
    }

    static void Main(string[] args)
    {
        bool original = args[0]=="original";
        Check(ExpeditionHall.Version==Version && RaidBuildWire.Limit==10000,"protocol drift");
        Console.WriteLine("class,wins,rewarded,sourceRound,reversed,wireSha256,admission,decodedRound");
        foreach (string job in Jobs)
            foreach (long wins in new long[]{0,1,2,3,4,5,6,7,9,long.MaxValue}) Round(original,job,wins);
        if (!original) Reject();
    }
}
