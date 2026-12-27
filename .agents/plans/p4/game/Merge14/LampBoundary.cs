// The festival fixture drives the real board, controls, map and overlay draws. The
// adventure book and network are run separately by the full-assembly probes.
using System;
using System.IO;
using System.Linq;
using DnfPixel.SideAdventures;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        sealed class TabBoundary
        {
            internal Action Open, Close;
            internal Action<Rect> Draw;
            internal Func<bool> Back;
        }
        TabBoundary HubFind(AtlasPage _) => null;
        bool HubShortcut() => false;
        bool HubAllowed(AtlasPage _) => true;
        bool HubMenu() => throw new Exception("Unexpected adventure book");
        void HubKeys() => throw new Exception("Unexpected adventure keys");
        string RouteKey => Key(DnfPixel.Input.InputActionId.Interact);
        string JournalInteract => RouteKey;
        void TrialLine(int x,int y,int w,int h,Color c) {}
        const AtlasPage ExchangePage = (AtlasPage)187;
        void CloseExchange() => throw new Exception("Unexpected market");
        void ExchangeTick(bool _) => throw new Exception("Unexpected market");

        void CheckStyles(TownDecor ending,LanternScene scene)
        {
            var unstyled=GUI.draws.ToArray();
            var original=File.ReadAllBytes(path);
            canvas.LoadStyle(Environment.CurrentDirectory);
            if(!File.Exists("styles.csv")) File.WriteAllText("styles.csv","job,route,title,scene,style\n");
            for(int i=0;i<5;++i)
            {
                var name=TownStyle.Resource(i);
                canvas.LoadStylePreview(i);
                GUI.draws.Clear(); canvas.Overview(world,true);
                var preview=GUI.draws.First();
                Must(preview.name==name && preview.rect.x==160 && preview.rect.y==90 && preview.rect.width==960 && preview.rect.height==540,"style preview extent");
                Must(GUI.draws.Skip(1).SequenceEqual(unstyled.Skip(1)),"style changed a story or lamp layer");
                var draft=scene==LanternScene.PaperKite ? LanternScene.CopperLeaf : LanternScene.PaperKite;
                GUI.draws.Clear(); canvas.Overview(world,draft,true);
                var inset=GUI.draws.First();
                Must(inset.name==TownStyle.Resource(canvas.CurrentStyle) && inset.rect.x==626 && inset.rect.y==128 && inset.rect.width==576 && inset.rect.height==324,"notice base / extent");
                Must(GUI.draws.Last().name==(draft==LanternScene.PaperKite ? "Festival/paper_kite":"Festival/copper_leaf"),"draft lamp");
                Must(canvas.ApplyStyle(),"apply style");
                GUI.draws.Clear(); canvas.Overview(world);
                Must(GUI.draws.First().name==name && GUI.draws.Skip(1).SequenceEqual(unstyled.Skip(1)),"saved overview");
                GUI.draws.Clear(); canvas.Draw(world);
                Must(GUI.draws.First().name==name && world.StreetLamps==scene,"saved street");
                File.AppendAllText("styles.csv",$"{P.classId},{world.Decorations.Route},{ending},{scene},{name}\n");
            }
            canvas.LoadStylePreview(0); Must(canvas.ApplyStyle(),"reset style"); canvas.ReleasePreviews();
            Must(original.SequenceEqual(File.ReadAllBytes(path)),"style rewrote character");
            GUI.draws.Clear(); GUI.draws.AddRange(unstyled);
        }
    }
}
