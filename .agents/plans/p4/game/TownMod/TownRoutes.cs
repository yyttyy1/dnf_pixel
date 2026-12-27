// Extra assertions in V14's managed journey recorder. Its separate walking marker
// is replaced by the actual hero in the wardrobe probe, which checks ModLocked too.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using DnfPixel.SideAdventures;
using UnityEngine;

namespace DnfPixel.Adventure
{
    internal static partial class ResidentStreet
    {
        internal static void ResetDress() { triedDress=false; dress=null; }
    }

    public sealed partial class M4Game
    {
        bool ModLocked => game.InRoom || game.Pending || game.Trail.Active || world.FerryMenu || world.FerryAway || world.Departing || world.Party!=null;

        void EnableTown()
        {
            var s=canvas.Scenery;
            Must(s.Select(s.Packs.Single(),out _),"select jade-koi");
        }

        void CheckLead()
        {
            var s=canvas.Scenery;
            int[] PathToRing()
            {
                Must(game.JournalLead?.Id==Tour && game.OptionalLead?.Site=="south_ring","lost south ring");
                var path=new GuidePath();
                Must(path.Find(TownCanvas.Bytes(world.Visual.BridgeOpen?"repaired":"broken"),world.Nav.X,world.Nav.Y,846,602),"guide");
                return path.Points.ToArray();
            }
            var on=PathToRing();
            Must(on.Length>0 && s.Select(null,out _),"toggle off");
            Calls(()=>canvas.Draw(world));
            Must(on.SequenceEqual(PathToRing()),"different route after reset");
            EnableTown(); Calls(()=>canvas.Draw(world));
            Must(on.SequenceEqual(PathToRing()),"different route after re-enable");
            Console.WriteLine($"PASS {P.classId}/{P.world.landmarkChoice} south ring lead, identical path {on.Length}");
        }

        void Guards()
        {
            var local=Path.GetFullPath("synthetic");
            var store=canvas.Scenery;
            ResidentModView.Bind(local);
            var street=ResidentModView.Store;
            void Choose(bool festive,bool on)
            {
                Must(game.Sides.Choose(LanternScene.CopperLeaf,festive)!=SideResult.Rejected && world.GuardInFestivalDress==festive,"dress");
                var slot=ResidentModSlot.Find("guard",festive?"06A":"06B");
                var pack=street.Packs.Single(p=>p.Slot==slot);
                var saved=File.ReadAllBytes(path);
                SetAtlas(AtlasPage.Residents); VisitResident(5);
                click="居民外观"; DrawAtlas(); click=null; DrawAtlas();
                Must(residentSlot==slot && residentLooks.Single()==pack,"panel bound to wrong guard");
                click=on?"启用":"恢复原版"; DrawAtlas(); click=null;
                SetAtlas(AtlasPage.Closed);
                Must((street.Selected(slot)!=null)==on && File.ReadAllBytes(path).SequenceEqual(saved),"resident changed story");
                CheckGuard(festive,on);
            }
            void CheckGuard(bool festive,bool on)
            {
                string id=festive?"06A":"06B";
                var pack=ResidentModView.Store.Packs.Single(p=>p.Slot==ResidentModSlot.Find("guard",id));
                var art=on?"townMod:"+Convert.ToHexString(SHA256.HashData(pack.Pixels)):"P4/idle/"+id;
                GUI.draws.Clear();
                Must(ResidentStreet.ShowGuard(festive,default) && GUI.draws.Single().name==art,"guard preview");
                Walk(756,676);
                for(int frame=0;frame<24;frame++)
                {
                    Time.unscaledTimeAsDouble=frame*.120+.001; GUI.draws.Clear(); canvas.Draw(world);
                    var call=GUI.draws.Single(d=>d.name==art);
                    Must(call.rect.Equals(ResidentStreet.Footprint(world.Nav.Lens,5)) && Math.Round(call.uv.x*24)==(frame+15)%24,"guard draw");
                }
            }
            Choose(false,true); Choose(true,true);
            ResidentModView.Bind(local); street=ResidentModView.Store;
            CheckGuard(true,true);
            ResidentStreet.ResetDress(); Resources.Missing="P4/idle/06A";
            GUI.draws.Clear();
            Must(!ResidentStreet.ShowGuard(true,default) && GUI.draws.Single().name=="P4/idle/06B","missing dress inherited custom 06B");
            ResidentStreet.ResetDress(); Resources.Missing=null;
            Choose(true,false);
            game.Sides.Choose(LanternScene.CopperLeaf,false); CheckGuard(false,true); Choose(false,false);
            ResidentModView.Release();
            Must(game.Sides.Choose(LanternScene.CopperLeaf,true)!=SideResult.Rejected && store.Active?.Id=="jade-koi","town lost");
            Console.WriteLine("PASS 06A/06B: live V14 choices, independent slots, resident panel and street, reload, absent 06A -> native 06B");
        }
    }
}
