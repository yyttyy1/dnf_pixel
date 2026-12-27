using System;
using System.IO;
using System.Collections.Generic;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Expedition;
using DnfPixel.P54;
using DnfPixel.Progression;
using DnfPixel.SideAdventures;
using static DnfPixel.SideAdventures.SideResult;

static class Sides
{
    static void Need(bool ok, string why) { if (!ok) throw new Exception(why); }
    static string Baseline(ProgressionService service)
    {
        var copy = service.Profile.Clone();
        copy.unlockedFeatures.RemoveAll(f=>f.StartsWith(SideStore.Prefix,StringComparison.Ordinal));
        return ProfileCodec.Encode(copy);
    }

    public static void Run()
    {
        var cfg = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields=true });
        var log = new List<string>{"job,source,mode,first,reopen,eligibility,progress,receipts,items"};
        foreach (string job in new[]{"swordsman","summoner"})
        {
            var owner = new ExpeditionOwner("offline", "default");
            var budget = new Budget(owner.PlayerId, owner.CharacterId, job);
            string Check(string id, string source)
            {
                var req = new Request {Player=owner.PlayerId, Character=owner.CharacterId, Id=id, Kind="win", EventId=Budget.Share,
                    Source=source, Manual=true, Confirmed=true, Formal=true, Cleared=true, AfterCutover=true, Seed=123};
                var result = budget.Apply(req,null,_=>throw new Exception("unexpected write"));
                Need(result == (source=="echo" || source=="raid" ? "pool_closed" : "ineligible") &&
                    budget.Progress==0 && budget.Inventory.Length==0 && budget.Receipts==0 && budget.Sand==0, "reward leak "+source);
                return result;
            }
            foreach (SideActivity a in Enum.GetValues(typeof(SideActivity)))
            foreach (bool pair in a==SideActivity.MirrorHall ? new[]{false,true} : new[]{false})
            {
                string root = Path.GetFullPath($"fixture/{job}/{a}-{pair}");
                string id = Guid.NewGuid().ToString("N");
                var svc = ExpeditionFixture.Open(cfg,root,owner,job);
                var store = new SideStore(svc,owner.CharacterId);
                var before = Baseline(svc);
                string key = pair ? "mirror" : a.ToString();
                var receipt = new ExpeditionReceipt(id,owner,Guid.NewGuid(),mirror:true);
                Need(ExpeditionReceipt.Read(receipt.Ticket)==null && ExpeditionReceipt.Read(receipt.Ticket,true)?.RunId==id,
                    "mirror must not read as expedition");
                bool Confirm(string r,string c,string t) => id==r && owner.CharacterId==c && receipt.Ticket==t;
                SideResult Submit() => pair ? store.FinishPair(id,receipt.Ticket,Confirm) : store.FinishSolo(a,id,true,false);
                Need(store.FinishSolo(a,id,false,false)==Rejected && store.FinishSolo(a,id,true,true)==Rejected &&
                    (!pair || store.FinishPair(id,receipt.Ticket,(_,_,_)=>false)==Rejected), "practice/failed/unconfirmed");
                using (new FileStream(svc.StorageDescription+".writer", FileMode.OpenOrCreate, FileAccess.ReadWrite,
                    FileShare.None,1,FileOptions.DeleteOnClose))
                    Need(Submit()==Retry && store.Pending && Baseline(svc)==before, "pending was committed");
                void Reopen()
                {
                    svc = ExpeditionFixture.Reload(cfg,root,owner,job);
                    store = new SideStore(svc,owner.CharacterId);
                    Need(Baseline(svc)==before, "non-cosmetic profile delta");
                }
                Reopen();
                Need(store.Pending && Submit()==Applied && !store.Pending,"pending recovery");
                Reopen();
                Need(Submit()==AlreadyApplied && store.FinishSolo(a,id,true,false)==AlreadyApplied && Baseline(svc)==before,
                    "reopen and replay");
                var state = store.State;
                Need(state.MistSail==(a==SideActivity.MistCrossing) && state.LanternUnlocked==(a==SideActivity.LanternWalk) &&
                    state.MirrorBadge==(a==SideActivity.MirrorHall), "incorrect cosmetic");
                string reason = Check(id,key);
                Need(Check(id,key)==reason, "replayed share");
                log.Add($"{job},{key},{(pair?"pair":"solo")},Applied,AlreadyApplied,{reason},{budget.Progress},{budget.Receipts},{budget.Inventory.Length}");
            }
            foreach(string source in new[]{"echo","raid","mirror.practice","elite","dojo","MistCrossing.practice","LanternWalk.practice"})
                log.Add($"{job},{source},control,,,{Check(source,source)},0,0,0");
        }
        File.WriteAllText("sides.csv",string.Join("\n",log)+"\n");
        Console.WriteLine("P88: eight cosmetic settlements, lock/reload/replay, closed budgets and mirror ticket separation");
    }
}
