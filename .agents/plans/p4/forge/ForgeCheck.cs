using System;
using System.IO;
using System.Linq;
using System.Web.Script.Serialization;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Adventure
{
    class ForgeCheck : IProfileStore
    {
        public string Description => "private";
        public ProfileLoad Load() => new ProfileLoad();
        public void MoveToTrash() => throw new NotSupportedException();
        public bool Fail;
        public void Save(GameProfile profile) { if (Fail) throw new IOException("locked"); }
        static void Require(bool ok, string label) { if (!ok) throw new Exception(label); }
        static void Main(string[] args)
        {
            var serializer = new JavaScriptSerializer();
            var c = serializer.Deserialize<CombatConfig>(File.ReadAllText(args[0]));
            var store = new ForgeCheck();
            var s = new ProgressionService(c,store);
            var book = new ForgeBook(s);
            Require(book.Rows.Length == 20 && book.Rows.Count(x=> x.Blocked=="")<20,"level gate");
            Require(book.Sources("watchman_blade").Any(x=> x.Contains("60%")),"C1 random");
            Require(book.Sources("watchman_blade").Any(x=> x.Contains("保底")),"C1 guarantee");
            s.Profile.claimedRewards.Add("c1_c02_clear");
            Require(book.Sources("scout_jacket").Single().Contains("补打可抽"),"detour");
            s.Profile.world.worldFlags.Add("clear:C1-02");
            Require(book.Sources("scout_jacket").Single().Contains("已抽取"),"spent");
            s.Profile.claimedRewards.Clear(); s.Profile.world.worldFlags.Clear();
            s.AddExperience(s.Profile,1000000);
            foreach(var clear in c.firstClears)
            {
                s.Profile.world.worldFlags.Add("clear:"+clear.nodeId);
                foreach(var cost in clear.grants)
                {
                    if (s.Catalog.Item(cost.itemId).kind=="equipment") continue;
                    var old = s.Profile.materials.Find(q=>q.itemId==cost.itemId);
                    if(old==null) s.Profile.materials.Add(new MaterialStack {itemId=cost.itemId,quantity=cost.quantity});
                    else old.quantity += cost.quantity;
                }
            }
            book = new ForgeBook(s);
            string before = serializer.Serialize(s.Profile);
            foreach (var row in book.Rows)
            {
                Require(row.Blocked=="",row.Def.id+" locked");
                var changes=book.Compare(row,null);
                if (row.Def.id=="reckless_boots") Require(changes.Any(q=>q.good)&&changes.Any(q=>!q.good),"tradeoff");
                Require(row.Recipe!=null || book.Sources(row.Def.id).Length>0,"missing source");
            }
            Require(before==serializer.Serialize(s.Profile),"preview touched profile");
            store.Fail = true;
            Require(s.Craft("tempered_blade","make_1").Code==ProgressionCode.SaveFailed,"locked save");
            Require(before==serializer.Serialize(s.Profile),"charged on failure");
            store.Fail = false;
            int made=0;
            foreach(var recipe in c.recipes)
            {
                book=new ForgeBook(s);
                var row = book.Rows.Single(x=>x.Def.id==recipe.outputItem);
                string gate=book.Gate(row,null,null);
                Require(gate==null,recipe.id+" "+gate);
                var r=s.Craft(recipe.id,"make_"+(++made));
                Require(r.Ok,r.Message);
                Require(s.Equip(r.Item.instanceId,row.Slot.slot).Ok,"equip");
                Require(s.Craft(recipe.id,"other").Code==ProgressionCode.AlreadyCrafted,"repeat");
            }
            foreach(var step in c.ascensions)
            {
                book=new ForgeBook(s);
                var row=book.Rows.Single(x=>x.Def.id==step.item);
                Require(book.Gate(row,row.Worn,step)==null,"ascend gate");
                Require(s.Ascend(row.Worn.instanceId,step.id,"ascend_"+step.id).Ok,"ascend");
            }
            Require(s.SwitchPreset("build_b").Ok,"swap");
            book=new ForgeBook(s);
            var shoulder = book.Rows.Single(x=>x.Def.id=="rail_shoulders");
            Require(book.Compare(shoulder,shoulder.Bag[0]).Any(q=>q.caption=="攻击+62"),"rank delta");
            Require(shoulder.Priority==5,"empty slot");
            Console.WriteLine("OK: 20 items, 14 crafts/equips, 2 ascensions, rollback, preview, backfill, random drops, presets.");
        }
    }
}
