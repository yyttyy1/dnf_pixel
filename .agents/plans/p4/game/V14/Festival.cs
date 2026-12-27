using System;
using System.IO;
using System.Linq;
using DnfPixel.Input;
using DnfPixel.SideAdventures;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        const string Tour = "sail:" + FerryBoard.Lantern;
        void OpenLobbySettings() => throw new NotSupportedException();
        // Exercise selection against two actual rows. The separate P108 replay drives the night combat.
        partial void RegisterMist() => world.Ferries.Register(FerryBoard.Mist, trip => throw new Exception("unexpected night crossing"));

        void HiddenNotice()
        {
            Must(!game.ReadJournal().Tasks.Any(t=>t.Id==Tour) && !game.TrackJournal(Tour),"spoiled commission");
        }
        void ReadNotice()
        {
            var book=game.ReadJournal().Tasks;
            var row=book.Single(t=>t.Id==Tour);
            Must(row.In(JournalGroup.Commission) && !row.Done && row.CanTrack,"missing festival");
            Must(book.Count(t=>t.Id.StartsWith("sail:"))==(sailed?2:1),"discovery leaked other route");
        }
        void SelectLight(bool ordered)
        {
            Must(world.FerryMenu && world.Ferries.Count==2 && world.Ferries[0].Id==FerryBoard.Mist &&
                world.Ferries[1].Id==FerryBoard.Lantern,"two destinations");
            if(ordered) Must(world.FerryRow==1 && world.Quay.FerryGuide && world.QuayLead?.Id==Tour,"lost tracked ferry");
            if(world.FerryRow==0) { Key(InputKey.DownArrow); Key(); }
            Must(world.FerryRow==1,"route choice");
        }
        void DoneNotice()
        {
            var row=game.ReadJournal().Tasks.Single(t=>t.Id==Tour);
            Must(row.In(JournalGroup.Completed) && !row.CanTrack && !game.TrackJournal(Tour) &&
                 game.OptionalLead==null && !game.HasJournalPin,"stale pin");
            Must(!game.Sides.State.MirrorBadge && game.Sides.State.MistSail==sailed,"changed other souvenirs");
        }
        void Layer(TownDecor title,LanternScene scene)
        {
            var route=P.world.landmarkChoice switch { "bridge"=>TownDecor.Bridge, "clock"=>TownDecor.Clock, _=>TownDecor.Standard };
            var d=world.Decorations;
            Must(d.Route==route && world.Visual.BridgeOpen==(route==TownDecor.Bridge) && world.Visual.ClockRinging==(route==TownDecor.Clock),"landmark projection");
            var frames=GUI.draws.Where(t=>t.name=="chapter_decor").Select(t=>(int)(t.uv.x*4+(3-t.uv.y*4)*4)).ToArray();
            var visible=new[]{route,d.Awning,d.Sail,d.Ruler,title,d.Ring}.Where(v=>v!=TownDecor.Hidden).Select(v=>(int)v);
            Must(frames.SequenceEqual(visible),"wrong atlas tile sequence");
            var overlay=GUI.draws.SingleOrDefault(t=>t.name.StartsWith("Festival/"));
            string expected=scene==LanternScene.Off?null:scene==LanternScene.CopperLeaf?"Festival/copper_leaf":"Festival/paper_kite";
            Must(overlay.name==expected,"wrong overlay");
            if(!File.Exists("layers.csv")) File.WriteAllText("layers.csv","class,road,ending,scene,lamp,atlasFrames\n");
            File.AppendAllText("layers.csv",$"{P.classId},{route},{title},{scene},{sailed},{string.Join('|',frames)}\n");
        }
    }
}
