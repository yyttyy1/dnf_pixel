// Loaded only for builds containing the town hub. Observe normal IMGUI draws and save
// the player's own rendered framebuffer, never the desktop or other applications.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        readonly HashSet<string> observed = new HashSet<string>();
        readonly string[] pageOrder = { "Character", "Items", "Trade", "Shop", "Salvage", "Auction", "Mail", "JournalBoard" };
        readonly InputKey[] pageKeys = { P, I, T, B, V, O, L, J };
        readonly string[] styleIds = { "base", "spring", "harbor", "snow", "lantern" };
        int pageProbeIndex, styleIndex, appliedCount;
        bool townPress;
        string oldSave;

        void ObservePage(string name)
        {
            if (Application.isBatchMode || task!="fresh" || Event.current.type!=EventType.Repaint || RosterName!=testName) return;
            if (name=="TownStyle") name+=canvas.PreviewStyle;
            if (!observed.Add(name)) return;
            Trace("page repaint="+name+" atlas="+atlas+" tab="+tab+" passes="+passes);
            StartCoroutine(SaveFrame(name));
        }
        IEnumerator SaveFrame(string name)
        {
            yield return new WaitForEndOfFrame();
            var shot = new Texture2D(Screen.width, Screen.height, TextureFormat.RGB24, false);
            try
            {
                shot.ReadPixels(new Rect(0,0,shot.width,shot.height),0,0,false);
                shot.Apply(false,false);
                File.WriteAllBytes(Path.Combine(TestUserRoot(),"../"+name+".png"),shot.EncodeToPNG());
            }
            finally { Destroy(shot); }
        }
        bool ChooseTownButton(string text)
        {
            if (!townPress || text!="城镇风格" || Event.current.type!=EventType.Repaint) return false;
            Trace("IMGUI town entry button result injected"); townPress=false;
            return true;
        }
        void StartPages()
        {
            Require(canvas.CurrentStyle==0 && observed.Contains("RouteStreet") && routeLastSite=="gate", "missing street route");
            Go("PAGE_OPEN"); Press(pageKeys[0]);
        }
        void VerifyStyle(int index)
        {
            string path=Path.Combine(DataFolder,"town-style-v1.txt");
            Require(canvas.CurrentStyle==index && canvas.StyleReady && File.ReadAllText(path)==styleIds[index],"style mismatch: "+index);
            Trace("style disk="+styleIds[index]+" scene="+canvas.CurrentStyle+" name="+TownStyle.Names[index]);
        }
        bool RunPages()
        {
            switch (phase)
            {
                case "PAGE_OPEN":
                    string expected=pageOrder[pageProbeIndex];
                    Require(observed.Contains(expected),"no repaint "+expected+" atlas="+atlas+" tab="+tab);
                    Go("PAGE_BACK"); Press(Escape); return true;
                case "PAGE_BACK":
                    Require(atlas==AtlasPage.Closed && tab==0 && !controls.Paused,"back "+atlas+" tab="+tab);
                    if (++pageProbeIndex<pageKeys.Length) { Go("PAGE_OPEN"); Press(pageKeys[pageProbeIndex]); return true; }
                    oldSave=File.ReadAllText(game.Service.StorageDescription);
                    Go("STYLE_OPEN"); townPress=true; return true;
                case "STYLE_OPEN":
                    Require(atlas==TownStylePage && canvas.PreviewStyle==styleIndex && observed.Contains("TownStyle"+styleIndex),"open style "+styleIndex);
                    Go("STYLE_PREVIEW"); Press(appliedCount==5 ? LeftArrow : RightArrow); return true;
                case "STYLE_PREVIEW":
                    int next=appliedCount==5 ? 4 : (styleIndex+1)%5;
                    Require(atlas==TownStylePage && canvas.StyleReady && canvas.CurrentStyle==styleIndex && canvas.PreviewStyle==next &&
                        observed.Contains("TownStyle"+next),"preview "+next+" "+styleNotice);
                    if (appliedCount==6) { Go("STYLE_CANCEL"); Press(Escape); return true; }
                    styleIndex=next;
                    Go("STYLE_APPLY"); Press(Z); return true;
                case "STYLE_APPLY":
                    Require(atlas==AtlasPage.Closed && !controls.Paused,"style apply "+styleNotice);
                    VerifyStyle(styleIndex); ++appliedCount;
                    Go("STYLE_OPEN"); townPress=true; return true;
                case "STYLE_CANCEL":
                    Require(atlas==AtlasPage.Closed && !controls.Paused && canvas.PreviewStyle==4,"preview cancel");
                    VerifyStyle(4);
                    Require(oldSave==File.ReadAllText(game.Service.StorageDescription),"style changed campaign");
                    Trace("canceled preview; campaign unchanged"); Go("GATE"); return true;
                default: return false;
            }
        }
    }
}
