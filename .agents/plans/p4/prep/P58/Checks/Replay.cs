using System;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using System.Threading;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.Expedition.Diagnostics;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;

sealed partial class Replay
{
    static readonly byte[] Data = File.ReadAllBytes("Assets/Data/Campaign.json");
    static readonly CombatConfig Config = JsonSerializer.Deserialize<CombatConfig>(Data,
        new JsonSerializerOptions { IncludeFields = true });
    static readonly string[] Cases = { "old-client", "old-host", "table", "seat", "shared", "late", "owner",
        "before-win", "after-win", "after-save", "reopen", "live" };
    static readonly string[] Jobs = { "swordsman", "summoner" };
    readonly ExpeditionOwner[] owners = { new ExpeditionOwner("player0", new string('1', 32)),
        new ExpeditionOwner("player1", new string('2', 32)) };
    readonly ProgressionService[] profiles = new ProgressionService[2];
    readonly string issue, root;
    readonly int h, g;
    readonly ReplayTrace trace;
    string Journal => Path.Combine(root, "journal");
    string Folder(int seat) => Path.Combine(root, owners[seat].PlayerId);
    string Disk(int seat) => File.ReadAllText(profiles[seat].StorageDescription);
    ProgressionService Reload(int seat) => ExpeditionFixture.Reload(Config, Folder(seat), owners[seat], Jobs[seat]);

    static int Main(string[] args)
    {
        CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
        Console.OutputEncoding = Encoding.UTF8;
        using var output = new StreamWriter("trace.tsv", false, new UTF8Encoding(false));
        output.WriteLine(ReplayTrace.Header);
        int count = 0;
        foreach (var name in Cases)
        foreach (int host in new[] { 0, 1 })
        {
            if (args[0] != "all" && args[0] != name || args[1] != "both" && args[1] != host.ToString()) continue;
            try
            {
                new Replay(name, host, output).Run();
                Console.WriteLine($"PASS {name} host={host}");
                ++count;
            }
            catch (Exception ex)
            {
                Console.WriteLine($"FIRST: {ex}\npython -B -X utf8 .agents/plans/p4/prep/P58/run.py --case {name} --host {host}");
                return 1;
            }
        }
        Console.WriteLine($"P58: {count} cases; available: {string.Join(", ", Cases)}");
        return count == 0 ? 2 : 0;
    }

    Replay(string name, int host, TextWriter writer)
    {
        issue = name;
        root = name + "-" + host;
        h = host;
        g = h ^ 1;
        trace = new ReplayTrace(writer, name, h);
        if (issue == "late") return;
        if (Directory.Exists(root)) throw new IOException("fresh fixture required");
        for (int i = 0; i < 2; ++i)
        {
            var p = RaidProfiles.Create(new ProgressionCatalog(Config), Jobs[i], i == 0 ? "A" : "B");
            p.materials.Add(new MaterialStack { itemId = WorldService.KeyMaterial, quantity = 1 });
            profiles[i] = ExpeditionFixture.Open(Config, Folder(i), owners[i], Jobs[i], p);
        }
    }

    static void Pump(ExpeditionLink host, ExpeditionLink guest, Func<bool> ready, string where)
    {
        for (int n = 0; !ready() && n < 400; ++n)
        {
            guest.Advance(1d / 120);
            host.Advance(1d / 120);
            if ((n & 7) == 0) Thread.Sleep(1);
        }
        if (!ready()) throw new TimeoutException($"{where} host={host.Error} guest={guest.Error}");
    }

    void Run()
    {
        if (issue == "late") { Late(); return; }
        if (issue is "owner" or "before-win" or "after-win" or "after-save" or "reopen") { Awards(); return; }
        var book = new ExpeditionLedger(Journal);
        ExpeditionSeat Create(int i) => new ExpeditionSeat(i == h, i == g && issue == "seat" ? g : h,
            "demo", i == g && issue == "old-client" || i == h && issue == "old-host" ? "0.8" : "0.9",
            i == g && issue == "table" ? Data.Append((byte)32).ToArray() : Data, Config,
            new InputRouter(new InputSettingsStore(Path.Combine(Folder(i), "input.json"))), profiles[i],
            owners[i], owners[i ^ 1], i == h ? book : null, 103);
        using var host = Create(h);
        using var guest = Create(g);
        var H = host.Link; var G = guest.Link;
        string a = Disk(h), b = Disk(g);
        trace.Observe(g, "connect", "tcp", true, host.Listen() && guest.Join("127.0.0.1", H.Port), "J28:ExpeditionSeat.Join");
        if (issue != "shared" && issue != "live")
        {
            Pump(H, G, () => H.Closed && G.Closed, "reject handshake");
            var message = issue switch { "seat" => "房主角色席位不一致。", "table" => "规则表或操作版本不匹配。",
                _ => "远征版本不匹配，请使用同一游戏版本。" };
            trace.Observe(h, "admission", "reason", message, H.Error, "E2:ExpeditionWire.Hello");
            trace.Observe(g, "admission", "reason", message, G.Error, "E2:ExpeditionWire.Receive");
            trace.Observe(h, "admission", "ticks/starts", "0/0", $"{H.Tick}/{host.Authority.Starts}", "P19:ExpeditionSession.Start");
            trace.Observe(h, "admission", "unchanged", true, !H.Joined && !G.Joined && a == Disk(h) && b == Disk(g)
                && !Directory.Exists(Journal) && profiles.All(s => s.ActiveAdventures == 0), "J28:ExpeditionSeat");
            return;
        }
        Pump(H, G, () => H.Joined && G.Joined && !H.WaitingRelease && !G.WaitingRelease, "joined");
        trace.Observe(g, "admission", "roster", true, host.View.Quay.Ticket.Seat == h && guest.View.Quay.Ticket.Seat == g
            && H.PeerId == owners[g].PlayerId && G.PeerId == owners[h].PlayerId, "E2:ExpeditionLink.LocalSeat");
        if (issue == "live") { Live(host, guest, book); return; }
        for (int n = 0; n < 2; ++n)
        {
            trace.Observe(h, "world", "both-submit", true, host.View.RepairBridge(H) && guest.View.RepairBridge(G), "P19:ExpeditionView.RepairBridge");
            Pump(H, G, () => host.Authority.SharedRequests == 2 * (n + 1) && guest.View?.Deliveries == 1, "delivery");
            trace.Observe(h, "world", "charged-once", true, Reload(h).MaterialCount(WorldService.KeyMaterial) == 0 &&
                Reload(h).Profile.world.landmarkChoice == "bridge" && host.View.Deliveries == 1, "P15:ExpeditionDelivery.Submit");
            trace.Observe(g, "world", "guest-unchanged", true, b == Disk(g) && (n == 0 ? a != Disk(h) : a == Disk(h)), "P19:ExpeditionSession.Dispatch");
            a = Disk(h);
        }
    }
}
