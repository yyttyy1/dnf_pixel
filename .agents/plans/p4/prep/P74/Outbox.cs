// Plugs into P30/Probe on a new, synthetic installation only.
static partial class Probe
{
    static void Outbox()
    {
        var s = new Example("远征双席与未决战果");
        var sword = s.Create(s.legacy);
        Check(sword.Service.SaveNow(out _), "sword save");
        var a = ExpeditionIdentity.Selected(s.legacy, sword.Service);
        var roster = new CharacterRoster(s.legacy);
        roster.CreateCampaign("潮音", CharacterClassCatalog.Summoner, config);
        var path = roster.SavePath(roster.Selected);
        var mage = new Campaign(config, path, CharacterClassCatalog.Summoner);
        var b = ExpeditionIdentity.Selected(s.legacy, mage.Service);
        var remote = new ExpeditionOwner(Guid.NewGuid().ToString("N"), "default");
        string folder = Combine(s.legacy, "Expedition");
        var ledger = new ExpeditionLedger(folder);
        Check(ledger.RecordVictory("outbox-A",false,true,a,remote) &&
              ledger.RecordVictory("outbox-B",false,true,b,remote), "host commits");
        string pending = ledger.Pending("outbox-B",b), delivered = ledger.Pending("outbox-A",a);
        Check(pending != null && delivered != null && ledger.Acknowledge(a,delivered), "initial ack");
        string id = Combine(GetDirectoryName(path),"expedition.id");
        string win = Directory.GetFiles(folder,"*.win").First(), ack = Directory.GetFiles(folder,"*.ack").Single();
        void Reject(string file, string value, string hint)
        {
            byte[] before = File.ReadAllBytes(file);
            File.WriteAllText(file,value);
            string snapshot = Tree(s.legacy);
            Blocked(() => s.Open(), hint);
            Check(Tree(s.legacy) == snapshot && !Directory.Exists(s.live) && !s.Backups.Any(), "partial roster");
            File.WriteAllBytes(file,before);
        }
        Reject(id,a.PlayerId,"远征编号");
        Reject(id,"broken","远征编号");
        Reject(ack,"damaged","远征凭据");
        Reject(win,"damaged","远征凭据");
        File.Move(ack,ack+".hold");
        string orphan = Combine(folder,"orphan.ack");
        File.Copy(ack+".hold",orphan);
        Blocked(() => s.Open(), "远征凭据");
        File.Delete(orphan);
        File.Move(ack+".hold",ack);
        using (File.Open(win,FileMode.Open,FileAccess.Read,FileShare.None)) Blocked(() => s.Open(),"迁入未完成");
        Check(!Directory.Exists(s.live) && !s.Backups.Any(), "lock published");
        File.WriteAllText(win+".tmp","unpublished");
        string initial = Tree(s.legacy);
        Deny(s.install,FileSystemRights.Write,() => {
            string live = s.Open();
            Check(Tree(live)==initial && Tree(s.Backups.Single())==initial,"lossy import");
            var imported = new CharacterRoster(live);
            var active = new Campaign(config, imported.SavePath(imported.Selected), CharacterClassCatalog.Summoner);
            var selected = ExpeditionIdentity.Selected(live,active.Service);
            var next = new ExpeditionLedger(Combine(live,"Expedition"));
            Check(selected.Key == b.Key && next.Undelivered(selected).Single() == pending &&
                  !next.Undelivered(a).Any() && next.Confirms(a,delivered), "receipt drift");
            Check(!next.Acknowledge(a,pending) && next.Acknowledge(selected,pending), "owner mismatch");
            string changed = Tree(live);
            Check(changed != initial && s.Open() == live && Tree(live)==changed && !next.Undelivered(selected).Any(), "ack lost");
            Check(Tree(s.legacy)==initial && Tree(s.Backups.Single())==initial, "import mutated old trees");
        });
        Console.WriteLine("PASS P74 two seats: duplicate ID, corrupt win/ack, orphan, write lock, ACL retry, owner and acknowledgement");
    }
}
