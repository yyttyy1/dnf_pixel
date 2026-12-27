using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Expedition;
using DnfPixel.P101;
using DnfPixel.P54;
using DnfPixel.Progression;

// Synthetic disk only. A retained authority stamp and the local, append-only list of
// applied requests model the two different writes. No application stores mock items.
sealed class Projection
{
    static readonly JsonSerializerOptions Json = new JsonSerializerOptions { IncludeFields = true };
    readonly string dir, file, job;
    readonly bool early;
    readonly ExpeditionOwner owner;
    readonly List<Request> rows;
    internal readonly Budget Budget;

    internal Projection(string dir, ExpeditionOwner owner, string job, bool early)
    {
        this.dir = dir;
        this.owner = owner;
        this.job = job;
        this.early = early;
        Directory.CreateDirectory(dir);
        file = Path.Combine(dir, "applied.json");
        Budget = new Budget(owner.PlayerId, owner.CharacterId, job, early, mockPool:true);
        rows = Read();
        foreach (var r in rows)
            if (!Restore(r.Id).Share.Equals(r) || Budget.Apply(r, null, _ => true) != "ok")
                throw new InvalidDataException("replay differs from outbox");
    }

    internal Projection Restart() => new Projection(dir, owner, job, early);
    internal string State => $"{Budget.Receipts}/{Budget.Progress}/" +
        string.Join(";", Budget.Inventory.Select(x => x.InstanceId + "=" + x.StoneId));
    internal static FileStream Block(string path) => new FileStream(path + ".writer", FileMode.OpenOrCreate,
        FileAccess.ReadWrite, FileShare.None, 1, FileOptions.DeleteOnClose);
    internal FileStream Hold() => Block(file);
    List<Request> Read() => File.Exists(file) ? JsonSerializer.Deserialize<List<Request>>(File.ReadAllBytes(file), Json)
        : new List<Request>();

    // The private folder is assigned from the synthetic roster. Neither user id nor
    // ticket is a path component. Compare existing bytes before any re-delivery.
    string Outbox(string id) => Path.Combine(dir, Convert.ToHexString(System.Text.Encoding.UTF8.GetBytes(id)) + ".win");
    internal bool Retain(WinStamp stamp)
    {
        if (stamp.Share.Player != owner.PlayerId || stamp.Share.Character != owner.CharacterId) return false;
        string path = Outbox(stamp.Share.Id);
        var data = JsonSerializer.SerializeToUtf8Bytes(new { stamp.Share, stamp.BattleSeed, stamp.Ticket }, Json);
        using var gate = Block(path);
        if (!File.Exists(path))
        {
            ProfileStorage.WriteComplete(path + ".tmp", data);
            File.Move(path + ".tmp", path);
        }
        return File.ReadAllBytes(path).SequenceEqual(data);
    }

    internal WinStamp Restore(string id)
    {
        using var record = JsonDocument.Parse(File.ReadAllBytes(Outbox(id)));
        var root = record.RootElement;
        var stored = root.GetProperty("Share").Deserialize<Request>(Json);
        var stamp = new WinStamp(owner, id, root.GetProperty("BattleSeed").GetInt64(), root.GetProperty("Ticket").GetString());
        if (!stamp.Share.Equals(stored)) throw new InvalidDataException("wrong player, run, or seed");
        return stamp;
    }

    internal string Apply(WinStamp stamp, ExpeditionLedger authority = null, ProgressionService local = null)
    {
        if (!Restore(stamp.Share.Id).Equals(stamp)) return "mismatch";
        // The pair outbox exists before FirstWin/AlreadyCompleted. For a new entry
        // independently recheck both durable stores before the projection may move.
        if (stamp.Ticket != null && !rows.Contains(stamp.Share) && (authority == null ||
            local == null || local.ActiveAdventures != 0 || local.Profile.echo.Pending != null ||
            !authority.Confirms(owner, stamp.Ticket) || !ExpeditionSettlement.TryConfirm(local, owner.PlayerId,
                stamp.Share.Id, stamp.Ticket, ExpeditionClaim.AlreadyCompleted, out _))) return "unconfirmed";
        return Budget.Apply(stamp.Share, null, request => {
            try
            {
                using var gate = Hold();
                if (!Read().SequenceEqual(rows)) return false;
                var data = JsonSerializer.SerializeToUtf8Bytes(rows.Append(request), Json);
                ProfileStorage.WriteComplete(file + ".tmp", data);
                if (!File.ReadAllBytes(file + ".tmp").SequenceEqual(data)) throw new IOException("incomplete");
                if (File.Exists(file)) File.Replace(file + ".tmp", file, file + ".bak");
                else File.Move(file + ".tmp", file);
                rows.Add(request);
                return true;
            }
            catch (IOException) { return false; }
        });
    }
}
