using System;
using System.IO;
using System.Reflection;
using System.Text.Json;
using System.Threading;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Input;
using DnfPixel.Progression;

// The host and guest below run different compiled copies in one test process.
// Only BCL delegates and the port cross the assembly boundary. Link traffic is TCP.
public static class Peer
{
    public static (int, Func<string>, Action) Open(string root, int port, bool sameLabel)
    {
        bool host = port == 0;
        string me = host ? "first" : "second", job = host ? "swordsman" : "summoner";
        byte[] bytes = File.ReadAllBytes("Project/Assets/Data/Campaign.json");
        var config = JsonSerializer.Deserialize<CombatConfig>(bytes, new JsonSerializerOptions { IncludeFields = true });
        root = Path.GetFullPath(Path.Combine(root,me));
        Directory.CreateDirectory(root);
        var store = new ProfileStorage(Path.Combine(root,"save.json"));
        store.Save(RaidProfiles.Create(new ProgressionCatalog(config),job,"A"));
        var profile = new ProgressionService(config,store,job);
        var keys = new InputRouter(new InputSettingsStore(Path.Combine(root,"input.json")));
        var seat = new ExpeditionSeat(host, 0, "mixed", sameLabel ? "shared" : ExpeditionForms.Version,
            bytes,config,keys,profile,new ExpeditionOwner(me,"default"),new ExpeditionOwner(host ? "second" : "first","default"),
            host ? new ExpeditionLedger(Path.Combine(root,"journal")) : null,103);
        if (!(host ? seat.Listen() : seat.Join("127.0.0.1",port))) throw new Exception("loopback");
        string Poll()
        {
            // Feed an idle network frame; the unmodified peer has a real keyboard adapter.
            seat.Link.Advance(1d/120,0);
            if (profile.ActiveAdventures != 0 || seat.Authority?.Starts > 0) throw new Exception("unrequested start");
            return seat.Link.Closed ? seat.Link.Error : seat.Link.Joined ? "joined" : null;
        }
        return (seat.Link.Port,Poll,seat.Dispose);
    }

    public static void Compare(string folder, string peer, bool host, bool sameLabel, string outcome)
    {
        var other = Assembly.LoadFile(Path.GetFullPath(peer)).GetType("Peer").GetMethod("Open");
        (int, Func<string>, Action) Connect(int port) => (port == 0) == host ? Open(folder,port,sameLabel) :
            ((int, Func<string>, Action))other.Invoke(null,new object[] {folder,port,sameLabel});
        var h = Connect(0);
        try
        {
            var g = Connect(h.Item1);
            try
            {
                string a=null,b=null;
                for (int i=0;i<600;i++)
                {
                    a=h.Item2(); b=g.Item2();
                    if (a!=null && b!=null) break;
                    if ((i&3)==0) Thread.Sleep(1);
                }
                if (a==null || a!=b || !a.Contains(outcome)) throw new Exception(folder+" mismatch "+a+" / "+b);
                Console.WriteLine("PASS TCP "+folder+" both="+a);
            }
            finally { g.Item3(); }
        }
        finally { h.Item3(); }
    }
}
