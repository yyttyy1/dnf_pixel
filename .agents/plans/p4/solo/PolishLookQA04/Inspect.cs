// Real shop navigation, using only the disposable player's input adapter.
using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        string priorMenu;
        bool rolling;
        readonly HashSet<int> bought = new HashSet<int>();
        readonly HashSet<string> pictures = new HashSet<string>();
        int styleToSave;
        void MenuReport()
        {
            var text=$"{atlas} page={digitPage} choice={digitChoice} review={digitReview} current={DigitStyles.Current(game.P)} remaining={DigitStyles.Remaining(game.P)} gold={game.P.gold} error={digitError}";
            if (priorMenu!=text) { priorMenu=text; Trace("QA_MENU "+text); }
        }

        void ScreenGrab(string title)
        {
            if (!pictures.Add(title)) return;
            Trace($"LOOK_FRAME {task}-{title} age={age} ms={game.Battle?.ElapsedMs:R} style={DigitStyles.Current(game.P)}");
            StartCoroutine(WriteFrame(task+"-"+title));
        }

        IEnumerator WriteFrame(string title)
        {
            yield return new WaitForEndOfFrame();
            var t=new Texture2D(Screen.width,Screen.height,TextureFormat.RGB24,false);
            try
            {
                t.ReadPixels(new Rect(0,0,t.width,t.height),0,0,false);
                t.Apply(false,false);
                File.WriteAllBytes(Path.Combine(TestUserRoot(),"..",title+".png"),t.EncodeToPNG());
            }
            finally { Destroy(t); }
        }

        // Called from the existing damage renderer after layout, before the same frame's readback.
        void RecordDigits(int style)
        {
            if (phase!="LOOKFIGHT" || Event.current.type!=EventType.Repaint) return;
            for (int i=0; i<battleReport.Count; ++i)
            {
                var p=battleReport.Numbers[i];
                if (p.Actor<0 || p.Age<.14f || p.Age>.17f) continue;
                string label=age.ToString()+"-"+p.Actor;
                if (pictures.Contains(label)) continue;
                Require(style==lookWon,"wrong style in battle");
                Trace($"LOOK_LABEL {label} style={style} x={p.LabelX} y={p.LabelY} label={p.Label} heavy={p.Heavy} time={p.Age:R}");
                ScreenGrab(label);
            }
        }

        void InspectInput()
        {
            MenuReport();
            int current=DigitStyles.Current(game.P), left=DigitStyles.Remaining(game.P);
            if (phase.StartsWith("LOOK"))
            {
                if (phase!="LOOKFIGHT" && age>=4) ScreenGrab(phase);
                LookInput(); return;
            }
            switch (phase)
            {
                case "BOOT":
                    Require(game.Walking && !controls.Paused && world.Near=="gate" && atlas==AtlasPage.Closed,"spawn "+Snapshot());
                    Trace($"gui={passes} "+Snapshot());
                    CheckSaved();
                    if (task=="shopmovie") { wins=1; rolling=true; Go("LOOK"); return; }
                    if (task=="default") { wins=1; rolling=true; lookWon=0; Go("LOOKSTREET"); return; }
                    if (task=="persist")
                    {
                        Require(game.P.gold==40 && left==0 && current==5 && Enumerable.Range(0,6).All(i=>DigitStyles.Owns(game.P,i)),"reopen changed progress");
                        Go("REOPEN"); Press(P); return;
                    }
                    Require(game.P.gold==120 && game.P.encounterCounter==4 && current==0 && left==4,"expected first chapter checkpoint");
                    Go("CHARACTER"); Press(P); return;
                case "REOPEN":
                case "CHARACTER":
                    Require(atlas==AtlasPage.HubCharacter,"P missing");
                    ScreenGrab("character"); Go("CHOICE"); Press(X); return;
                case "CHOICE":
                    Require(atlas==AtlasPage.HubShop && digitPage && digitFromCharacter && !digitReview && digitChoice==current,"P/X did not open digits");
                    ScreenGrab("digits");
                    if (task=="persist") { Go("RESTARTED"); return; }
                    Go("FREE"); Press(RightArrow); return;
                case "FREE":
                    Require(current==0 && digitChoice==1 && game.P.gold==120,"free preview took effect");
                    ScreenGrab("free"); Go("EQUIPPED"); Press(Z); return;
                case "EQUIPPED":
                    Require(current==1 && game.P.gold==120 && !digitError,"free equip");
                    CheckSaved(); ScreenGrab("equipped"); Go("NOT_OWNED"); Press(RightArrow); return;
                case "NOT_OWNED":
                    Require(digitChoice==2 && current==1,"locked preview");
                    ScreenGrab("locked"); Go("REJECTED"); Press(Z); return;
                case "REJECTED":
                    Require(current==1 && !digitReview && digitError && game.P.gold==120 && left==4,"equipped locked style");
                    ScreenGrab("denied"); Go("REVIEW_CANCEL"); Press(C); return;
                case "REVIEW_CANCEL":
                    Require(digitReview && game.P.gold==120 && left==4,"review charged");
                    ScreenGrab("cancel-review"); Go("CANCELLED"); Press(Escape); return;
                case "CANCELLED":
                    Require(!digitReview && digitPage && current==1 && game.P.gold==120 && left==4,"cancel changed account");
                    CheckSaved(); ScreenGrab("cancelled"); Go("CHECKOUT"); Press(C); return;
                case "CHECKOUT":
                    Require(digitReview && game.P.gold==120-bought.Count*20 && left==4-bought.Count,"quote stale");
                    ScreenGrab("quote-"+left); Go("DRAWN"); Press(Z); return;
                case "DRAWN":
                    Require(!digitReview && !digitError && digitChoice>=2 && digitChoice<6 && bought.Add(digitChoice) &&
                        DigitStyles.Owns(game.P,digitChoice) && current==1 && left==4-bought.Count && game.P.gold==120-bought.Count*20,
                        "bad receipt "+digitNote);
                    CheckSaved();
                    Trace($"LOOK_DRAW id={digitChoice} left={left} balance={game.P.gold} style={DigitStyles.Name(digitChoice)}");
                    ScreenGrab("won-"+digitChoice); Go(left>0 ? "CHECKOUT" : "FULL"); Press(C); return;
                case "FULL":
                    Require(!digitReview && digitPage && digitError && game.P.gold==40 && left==0 && current==1 && bought.Count==4,"overcharged at full");
                    ScreenGrab("full"); styleToSave=0; Go("SELECT"); return;
                case "SELECT":
                    if (digitChoice!=styleToSave) { Go("SELECT"); Press(RightArrow); return; }
                    Go("ACTIVE"); Press(Z); return;
                case "ACTIVE":
                    Require(current==styleToSave && !digitError && game.P.gold==40 && left==0,"switch failed");
                    CheckSaved(); ScreenGrab("style-"+current);
                    if (++styleToSave<6) { Go("SELECT"); Press(RightArrow); return; }
                    Go("BACK"); Press(Escape); return;
                case "BACK":
                    Require(!digitPage && atlas==AtlasPage.HubCharacter,"did not return to character");
                    Go("STREET"); Press(Escape); return;
                case "STREET":
                    Require(atlas==AtlasPage.Closed && game.Walking,"did not return to town");
                    CheckSaved(); Go("OTHER_ROSTER"); Press(F2); return;
                case "OTHER_ROSTER":
                    Require(atlas==AtlasPage.Roster && roster.Count==2 && RosterId!=CharacterRoster.Original,"missing second character");
                    Go("OTHER_PICK"); choice=roster.Get(CharacterRoster.Original).Name; return;
                case "OTHER_PICK":
                    Require(rosterTarget==CharacterRoster.Original && rosterPreview!=null && choice==null,"original slot missing");
                    ScreenGrab("original-preview"); Go("OTHER_LOAD"); choice="切换出战"; return;
                case "OTHER_LOAD":
                    if (age<8) return;
                    Require(RosterId==CharacterRoster.Original && game.Walking && game.P.gold==0 && left==4 && current==0,"cross-character grant");
                    CheckSaved(); Go("OTHER_OPEN"); Press(P); return;
                case "OTHER_OPEN":
                    Require(atlas==AtlasPage.HubCharacter,"other character menu missing");
                    Go("OTHER_DIGITS"); Press(X); return;
                case "OTHER_DIGITS":
                    Require(digitPage && digitFromCharacter && digitChoice==0 && current==0 && left==4,"other collection changed");
                    ScreenGrab("original-digits"); Go("OTHER_POOR"); Press(C); return;
                case "OTHER_POOR":
                    Require(!digitReview && digitError && digitNote.Contains("金币不足") && game.P.gold==0 && left==4,"insufficient funds not blocked");
                    ScreenGrab("original-poor"); Go("OTHER_CHOOSE"); Press(RightArrow); return;
                case "OTHER_CHOOSE":
                    Require(digitChoice==1 && current==0,"other free preview");
                    Go("OTHER_EQUIP"); Press(Z); return;
                case "OTHER_EQUIP":
                    Require(!digitError && current==1 && game.P.gold==0 && left==4,"other free equip");
                    CheckSaved(); ScreenGrab("original-free"); Go("OTHER_BACK"); Press(Escape); return;
                case "OTHER_BACK":
                    Require(atlas==AtlasPage.HubCharacter,"missing original return"); Go("OTHER_STREET"); Press(Escape); return;
                case "OTHER_STREET":
                    Require(atlas==AtlasPage.Closed && game.Walking,"return to street"); Go("RESTORE_ROSTER"); Press(F2); return;
                case "RESTORE_ROSTER":
                    Require(atlas==AtlasPage.Roster && RosterId==CharacterRoster.Original,"other roster");
                    Go("RESTORE_PICK"); choice=testName; return;
                case "RESTORE_PICK":
                    Require(rosterTarget!=CharacterRoster.Original && rosterPreview!=null && choice==null,"purchaser slot missing");
                    ScreenGrab("buyer-preview"); Go("RESTORE_LOAD"); choice="切换出战"; return;
                case "RESTORE_LOAD":
                    if (age<8) return;
                    Require(RosterName==testName && game.Walking && game.P.gold==40 && left==0 && current==5,"purchaser lost rights");
                    Trace("LOOK_SEPARATE buyer=5:40:0 other=1:0:4");
                    CheckSaved(); Go("SAVE"); return;
                case "RESTARTED": CheckSaved(); Finish("reopened"); return;
                case "FINISH":
                    Require(!rolling && wins==2,"film state"); CheckSaved(); Go("SAVE"); return;
                default: StepTest(); return;
            }
        }
    }
}
