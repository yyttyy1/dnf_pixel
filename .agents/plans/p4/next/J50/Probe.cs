using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;
using ProbeUnity;
using ProbeUnity.Rendering;

namespace Probe
{
    sealed class Memory : IProfileStore
    {
        internal GameProfile Data;
        internal bool Reject;
        public ProfileLoad Load() => new ProfileLoad { Profile = Data?.Clone(), Status = ProfileLoadStatus.Current };
        public void Save(GameProfile p)
        {
            if (Reject) throw new IOException("fixture rejects write");
            Data = ProfileCodec.Decode(ProfileCodec.Encode(p),SaveEnvelope.CurrentVersion);
        }
        public void MoveToTrash() => throw new InvalidOperationException();
        public string Description => "J50 synthetic";
    }

    public sealed partial class M4Game
    {
        class Session
        {
            internal ProgressionService Service;
            internal GameProfile P => Service.Profile;
            internal bool InRoom, Pending, Active;
            internal string Message;
            internal Session Trail => this;
            internal int Look;
        }

        static CombatConfig config;
        Memory storage;
        string[] weapons;
        void Setup(string actor)
        {
            storage = new Memory();
            game.Service = new ProgressionService(config,storage,actor);
            var s = game.Service;
            Require(M4.Integration.LegacyBridge.Prepare(s,CampaignTables.Ledger.Take(10).ToArray(),out string error),error);
            var p = s.Profile;
            weapons = s.Catalog.Config.items.Where(i=>i.slot=="weapon").Select(i=>i.id).ToArray();
            Require(weapons.Length == 4,"weapon catalog");
            s.AddExperience(p,80000);
            foreach (string id in weapons)
                if (!p.inventory.Any(i=>i.itemId==id))
                    p.inventory.Add(new ItemInstance { itemId=id, instanceId="i_"+(++p.itemSequence) });
            for (int i=0;i<3;++i) p.presets[i].weapon = Instance(i).instanceId;
            storage.Save(p);
        }

        ItemInstance Instance(int i) => game.P.inventory.First(v=>v.itemId==weapons[i]);

        void Equipment(string actor)
        {
            Setup(actor);
            InitWardrobe();
            var s = game.Service;
            var b = new WornBook();
            var body = new GameObject("hero").AddComponent<SpriteRenderer>();
            body.color = Color.white; body.sortingLayerID = 5; body.sortingOrder = 83;
            int n = GameObject.Created.Count;
            using (var renderer = new LayeredHeroSprites(body.transform,body))
            {
                var group = (SortingGroup)GameObject.Created[n];
                var layers = GameObject.Created.Skip(n+1).Cast<SpriteRenderer>().ToArray();
                bool sword = actor=="swordsman";
                int count=0;
                void Show(string clip, int frame, int face, WornAppearance worn)
                {
                    Require(b.Paint(new Rect(0,0,224,168),worn,clip,frame,face) && b.Status==WornBook.Result.Exact,"GUI "+clip);
                    Require(renderer.Draw(worn,clip,frame,face) && !body.enabled && !body.sprite && group.gameObject.active &&
                        group.sortingLayerID==5 && group.sortingOrder==83,"group");
                    for (int i=0;i<layers.Length;i++)
                    {
                        var part=layers[i];
                        Require(part.enabled==(b.Id[i]>0) && (part.sprite!=null)==part.enabled,"stale sprite "+clip);
                        if (!part.enabled) continue;
                        var c=b.Source.cells[b.Id[i]-1];
                        Require(part.flipX==(sword && face<0) && 32*part.transform.localPosition.x==(part.flipX ? -c.dx : c.dx) &&
                            32*part.transform.localPosition.y==c.dy && part.sprite.x==c.x && part.sprite.y==c.y,"geometry "+clip);
                    }
                    if (clip=="X" && layers[3].enabled)
                    {
                        Require((layers[3].sortingOrder<layers[1].sortingOrder)==(frame<=11),"weapon depth");
                        if(frame==17) Require(layers[0].enabled && layers[6].enabled,"F1 x249");
                    }
                    if (clip!="X") Require(!layers[0].enabled && !layers[6].enabled,"interrupted FX");
                    count++;
                }
                for(int i=0;i<5;i++)
                {
                    var previous=Appearance;
                    if (i<4)
                    {
                        var candidate=Instance(i);
                        string raw=ProfileCodec.Encode(game.P);
                        var preview=appearances.Preview(RosterId,game.P,s.Catalog,WornLook,candidate);
                        Require(preview.Hand.Visual==weapons[i] && previous.Equals(Appearance) && raw==ProfileCodec.Encode(game.P),"trial leak");
                        if(i>0) Require(s.Equip(candidate.instanceId,"weapon").Ok,"equip");
                    }
                    else Require(s.Unequip("weapon").Ok,"unequip");
                    Require(Appearance.Hand.Visual==(i==4 ? "none" : weapons[i]),"publish");
                    for(int j=0;j<(sword ? 2 : 1);j++) for(int tone=0;tone<6;tone++)
                    {
                        var look=new WardrobeLook(j,tone);
                        var worn=appearances.Read(RosterId,s,look,look.SkinId,false);
                        foreach(int face in new[]{1,-1})
                        {
                            for(int k=0;k<(sword ? 6 : 60);k++) Show("idle",k,face,worn);
                            if (sword)
                            {
                                for(int k=0;k<35;k++) Show("X",k,face,worn);
                                Show("X",17,face,worn);
                                var held=layers.Select(x=>x.sprite).ToArray();
                                Show("X",17,face,worn);
                                Require(held.SequenceEqual(layers.Select(x=>x.sprite)),"hit stop");
                                Show("idle",0,face,worn);
                            }
                            else
                            {
                                for(int k=0;k<32;k++) Show("motion",k,face,worn);
                                for(int k=0;k<64;k++) Show("bridge",k,face,worn);
                            }
                        }
                        Require(layers[3].enabled==(i!=4),"stale weapon");
                    }
                }
                Require(b.Prepare(Appearance,"missing",999,1) && b.Status==WornBook.Result.Standing && b.Id[3]==-1,"fallback");
                Require(!renderer.Draw(default,"idle",0,1) && !group.gameObject.active,"invalid seat");
                for(int i=1;i<=2;i++)
                {
                    Require(s.SwitchPreset(game.P.presets[i].id).Ok && Appearance.Hand.Visual==weapons[i],"switch preset");
                }
                var frozen=Appearance;
                storage.Reject=true;
                Require(s.Unequip("weapon").Code==ProgressionCode.SaveFailed && frozen.Equals(Appearance),"write refusal");
                storage.Reject=false;
                s.SetBattleActive(true); game.InRoom=true;
                Require(Appearance.Equals(frozen) && !s.Unequip("weapon").Ok && !s.Equip(Instance(3).instanceId,"weapon").Ok &&
                    !s.SwitchPreset(game.P.presets[0].id).Ok,"room lock");
                var other=new WardrobeLook(1,3);
                Require(appearances.Read(RosterId,s,other,other.SkinId,true).Equals(frozen),"battle changed");
                s.SetBattleActive(false); game.InRoom=false;
                game.Service=new ProgressionService(config,storage,actor);
                Require(Appearance.Equals(frozen),"reload");
                Require(b.Prepare(Appearance,"idle",0,1),"pose");
                var f=b.Source.clips[0].frames[0];
                f.weapon[2]=0;
                Require(b.Prepare(Appearance,"idle",0,1) && b.Status==WornBook.Result.Unarmed && b.Id[3]==-1,"missing weapon");
                f.body[WornLook.Tone]=0;
                Require(!b.Prepare(Appearance,"idle",0,1),"missing body");
                Resources.fail=true;
                Require(!new WornBook().Prepare(Appearance,"idle",0,1),"missing atlas");
                Resources.fail=false;
                Console.WriteLine("PASS "+actor+": "+count+" GUI/sprite replays, equipment, previews, presets, disk rejection, lock, missing art, reload");
            }
            Require(Sprite.alive==0,"sprite leak");
        }

        static void Main()
        {
            config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText("Project/Assets/Data/Campaign.json"),
                new JsonSerializerOptions {IncludeFields=true});
            Require(SummonArt.GroundFrame(156,28,4,true,true)==("motion",28),"left support");
            Require(SummonArt.GroundFrame(116,0,9,false,true)==("motion",16),"right support");
            Resources.local=Resources.legacy=Path.GetFullPath("Project/Assets/Resources");
            Directory.CreateDirectory("synthetic"); Directory.SetCurrentDirectory("synthetic");
            var m=new M4Game(); m.Setup("swordsman"); m.TestSaves(); m.TestRecovery();
            m.RosterId="blade"; m.Equipment("swordsman");
            m.RosterId="staff"; m.Equipment("summoner");
        }
    }
}
