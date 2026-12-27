using System.Globalization;
using DnfPixel.Adventure;
using DnfPixel.Expedition;
using DnfPixel.P101;
using DnfPixel.Progression;

// Bound to an observed, post-cutover terminal fight. Loading a historical pending
// receipt by itself cannot create this object. The test discards Campaign between
// Record and Grant; a real durable cutover marker still requires the release gate.
internal sealed class EchoRecovery
{
    readonly EchoReceipt observed;
    readonly ExpeditionOwner owner;
    readonly string path;

    EchoRecovery(Campaign game, ExpeditionOwner owner)
    {
        observed=game.Echo.Victory;
        this.owner=owner;
        path=game.Service.StorageDescription;
    }

    internal static EchoRecovery Capture(Campaign game, ExpeditionOwner owner, bool synthetic=false)
    {
        if (!synthetic || owner==null || game?.Echo?.Victory==null || !game.EchoPending ||
            game.Service.ActiveAdventures!=1 || !WinStamp.Current(game.Service,owner)) return null;
        var r=game.Echo.Victory;
        return r.Number==game.P.echo.Wins+1 && r.Node==EchoLedger.Rooms[game.Echo.Index] &&
            r.Seed==EchoReceipt.SeedFor(game.P,r.Number) ? new EchoRecovery(game,owner) : null;
    }

    internal WinStamp? Grant(Campaign reloaded)
    {
        var r=reloaded?.P.echo.Pending;
        if (r==null || reloaded.InRoom || reloaded.Service.ActiveAdventures!=0 ||
            reloaded.Service.StorageDescription!=path || !WinStamp.Current(reloaded.Service,owner) ||
            r.Number!=observed.Number || r.Seed!=observed.Seed || r.Node!=observed.Node ||
            r.Counter!=observed.Counter || r.Target!=observed.Target) return null;
        reloaded.Confirm();
        if (reloaded.EchoPending || reloaded.P.echo.Wins!=r.Number || !WinStamp.Current(reloaded.Service,owner)) return null;
        return new WinStamp(owner,"echo:"+r.Number.ToString(CultureInfo.InvariantCulture),r.Seed);
    }
}
