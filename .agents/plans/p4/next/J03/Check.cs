using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Web.Script.Serialization;
using DnfPixel.Combat;
using DnfPixel.Progression;
using DnfPixel.World;
using M4.ClaimPrototype;
using M4.Integration;
using static DnfPixel.Adventure.CampaignTables;

namespace DnfPixel.Adventure
{
    internal sealed class Check : IProfileStore
    {
        public string Description => "synthetic";
        public ProfileLoad Load() => new ProfileLoad();
        public void MoveToTrash() => throw new NotSupportedException();
        public bool Locked;
        public int Writes;
        public void Save(GameProfile p)
        {
            if (Locked) throw new IOException("locked");
            Writes++;
        }
        static void Expect(bool ok, string name)
        {
            if (!ok) throw new Exception(name);
        }
        static void Main(string[] args)
        {
            var json = new JavaScriptSerializer();
            var c = json.Deserialize<CombatConfig>(File.ReadAllText(args[0]));
            foreach (string route in new[] { "standard", "bridge", "clock" }) Route(c,route);
            Stress(c);
        }
        static void Route(CombatConfig c, string route)
        {
            var store = new Check();
            var s = new ProgressionService(c, store);
            Expect(LegacyBridge.Prepare(s,Ledger,out string reason),reason);
            var ch = new ChapterClaims(s,Ledger.Take(10).ToArray(),Routes,null);
            ProgressionResult Win(string id) => ch.OnCombat("standard",id,new CombatEvent(CombatEventType.RoomCleared,detail:id),"room:"+id);
            ForgeTrail View() => new ForgeTrail(s,new ForgeBook(s));
            var first = Win("C1-01");
            Expect(first.Ok && s.Profile.level == 2, "first");
            var receipt = ForgeTrail.FirstReceipt(s,first.Reward);
            Expect(receipt.fixedText == "暮铁矿石 ×6   灰纹木料 ×5   暮铃铜丝绳 ×1" &&
                receipt.drawnText == first.Reward.items.Single(),"one real draw");
            var v = View();
            Expect(v.Goals.Length == 16 && v.Goals[0].Blocked != null,"level 2 sword locked");
            Expect(v.Sources("iron_ore").Single(r=>r.Node=="C1-01").Fixed == 6,"M2 not double counted");
            Expect(v.Sources("gate_shard").Any(r=>r.Fixed==1 && r.Random.Contains("15%")),"same material both columns");
            Expect(v.Sources("watchman_blade").Any(r=>r.Random.Contains("60%") && r.Spent),"used draw");
            Expect(ch.Claim("standard","claim:patrol_report","report").Ok && s.Profile.level==3,"report");
            string before = ProfileCodec.Encode(s.Profile);
            int writes = store.Writes;
            v = View();
            var sword = v.Goals.Single(g=>g.Key=="make:tempered_blade");
            var mail = v.Goals.Single(g=>g.Key=="make:ashguard_mail");
            Expect(sword.Blocked == null && mail.Blocked=="图纸未解锁" && mail.Row.Blocked=="","wear 3 / blueprint 5");
            var pins = new HashSet<string> { sword.Key,mail.Key,"make:reckless_boots" };
            var plan = v.Plan(sword,pins);
            var ore = plan.Single(l=>l.Id=="iron_ore");
            var wood = plan.Single(l=>l.Id=="ash_wood");
            Expect(ore.Stock==6 && ore.Total==6 && ore.Pay==2 && ore.Others==4 && ore.Remaining==4 && ore.Missing==0,"ore");
            Expect(wood.Stock==5 && wood.Total==5 && wood.Pay==1 && wood.Others==4 && wood.Remaining==4 && wood.Missing==0,"wood");
            Expect(plan.Length==2 && s.MaterialCount(ForgeTrail.Cord)==1 && v.CordNote().Contains("二选一"),"cord isolated");
            foreach (var item in c.items) Expect(v.Sources(item.id).Length <= 4,"source panel bounds");
            Expect(ProfileCodec.Encode(s.Profile)==before && store.Writes==writes,"read-only");
            store.Locked = true;
            Expect(s.Craft("tempered_blade","blade").Code==ProgressionCode.SaveFailed && ProfileCodec.Encode(s.Profile)==before,"write lock");
            store.Locked = false;
            Expect(s.Craft("tempered_blade","blade").Ok && s.MaterialCount(ForgeTrail.Cord)==1,"retry");
            v=View();
            Expect(!v.Goals[0].PinAllowed && v.Plan(v.Goals[1],pins).Single(l=>l.Id=="iron_ore").Total==4,"remove completed");
            if (route != "standard")
            {
                Expect(new WorldService(s).Repair(route,"repair").Ok && s.MaterialCount(ForgeTrail.Cord)==0,"repair");
                Expect(ch.Claim(route,"claim:route_survey","survey").Ok,"survey");
                v = View();
                Expect(v.Sources("ash_wood").Any(r=>r.Node=="C1-02" && r.Backfill && r.Gate=="南门可出发"),"first backfill");
                Expect(v.Sources("iron_ore").Any(r=>r.Node=="C1-03" && r.Backfill && r.Gate!="南门可出发"),"second waits");
            }
            var slope = Win("C1-02");
            Expect(slope.Ok && slope.Reward.experience==(route=="standard"?120:0),"slope XP");
            Expect(View().Sources("scout_jacket").Single().Spent,"draw not repeatable");
            Console.WriteLine($"PASS {route}: fixed 6/5/1 + one draw; Lv2->3; held 6/5, paid 2/1, left 4/4; C1-02 XP={slope.Reward.experience}, cord={s.MaterialCount(ForgeTrail.Cord)}");
        }
        static void Stress(CombatConfig c)
        {
            var s = new ProgressionService(c,new Check());
            Expect(LegacyBridge.Prepare(s,Ledger,out string reason),reason);
            ForgeTrail View() => new ForgeTrail(s,new ForgeBook(s));
            s.AddExperience(s.Profile,100000);
            var v = View();
            var pins = new HashSet<string>(v.Goals.Select(g => g.Key));
            var all = v.Plan(v.Goals.Single(g=>g.Key=="make:tide_ring"),pins);
            Expect(all.Length == 10 && !all.Any(l=>l.Id==ForgeTrail.Cord),"16 targets, 10 types");
            Expect(all.Single(l=>l.Id=="rail_copper").Missing==9 && all.Single(l=>l.Id=="moon_quartz").Missing==9,"cross region");
            var salt = all.Single(l=>l.Id=="rift_salt");
            Expect(salt.ThisCost==2 && salt.Others==4 && salt.Total==6 && salt.Missing==6,"ascension overlap");
            Expect(v.Sources("rift_salt").All(r=>r.Region=="逆潮裂谷" && r.Gate.Contains("交付首章")),"no quick entry");
            Expect(v.Sources("rift_salt").Sum(r=>r.Fixed)==6,"fixed salt");
            foreach (var room in c.firstClears.Where(w=>w.grants.Any(g=>g.itemId=="rift_salt")))
            {
                s.Profile.world.worldFlags.Add("clear:"+room.nodeId);
                s.Profile.claimedRewards.Add(room.rewardId);
            }
            Expect(!View().Sources("rift_salt").Any(x=>x.CanStillEarn),"no refarming");
            Console.WriteLine("PASS 14 recipes + 2 ascensions: 10 materials, copper 9 / salt 2+4 / quartz 9; no refarming");
#if J03_GROWTH
            s.Profile.world.worldFlags.Add("clear:C2-04");
            s.Profile.claimedRewards.AddRange(new[]{"c2_c04_boss","c2_q05_close"});
            s.Profile.weaponForge.origin = ForgeOrigin.Waiting;
            LegacyForge.Reconcile(s.Profile,s.Catalog);
            v=View();
            var blade = v.Goals.Single(g=>g.Key=="make:tempered_blade");
            var before = ProfileCodec.Encode(s.Profile);
            var adjusted = v.Plan(blade,new HashSet<string>());
            Expect(blade.Blocked==null && adjusted.All(l=>l.Pay==0 && l.Missing==0 && l.Credit==l.ThisCost),"voucher");
            Expect(ProfileCodec.Encode(s.Profile)==before && s.Craft("tempered_blade","voucher").Ok,"quote vs settlement");
            Console.WriteLine("PASS synthetic legacy state: credit 2+1, paid 0+0, real craft succeeded");
#endif
            // Bad data must fail closed even if the player still has the quest rope.
            s.Profile.materials.Add(new MaterialStack {itemId=ForgeTrail.Cord,quantity=1});
            var recipe = c.recipes.Single(r=>r.id=="ashguard_mail");
            recipe.materialCosts = new[]{new MaterialCostData {itemId=ForgeTrail.Cord,quantity=1}};
            v = View();
            var bad = v.Goals.Single(g=>g.Key=="make:ashguard_mail");
            Expect(!bad.PinAllowed && bad.Blocked=="桥钟专用材料" && !v.Plan(bad,pins).Any(l=>l.Id==ForgeTrail.Cord),"bad data");
            Expect(!s.Craft(recipe.id,"bad").Ok && s.MaterialCount(ForgeTrail.Cord)==1,"reject cord");
            Console.WriteLine("PASS malformed quest rope recipe: no pin, no charge");
        }
    }
}
