// Optional continuation of PolishFlow. Input-adapter controls only, in a disposable QA player.
using System;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        int lookWon = -1;
        int lookLabelFrames;
        // Step back out of the portal before a return visit: remaining inside the ring
        // must not reopen the page, including when a quest has just been turned in.
        void WalkOntoGate(string next)
        {
            if (game.SiteRoutes && game.ActiveSite=="gate")
            {
                Trace($"GATE_OPEN next={next} x={world.Nav.X:F1} y={world.Nav.Y:F1}");
                Go(next); return;
            }
            Require(game.Walking && age<240,"gate did not open "+Snapshot());
            if (world.Nav.X<719) Press(DownArrow,RightArrow);
            else if (world.Nav.X>721) Press(DownArrow,LeftArrow);
            else Press(DownArrow);
        }

        void LookInput()
        {
            Require(!controls.Paused && !game.Defeated && !game.Pending, phase+" blocked");
            switch (phase)
            {
                case "LOOK":
                    Require(game.Walking && atlas==AtlasPage.Closed && game.P.gold==60 &&
                        DigitStyles.Current(game.P)==0 && DigitStyles.Remaining(game.P)==4,"expected first settlement");
                    Go("LOOKSHOP"); Press(B); return;
                case "LOOKSHOP":
                    Require(atlas==AtlasPage.HubShop && !digitPage,"shop missing");
                    if (age<116) return;
                    Go("LOOKMATERIALS"); Press(X); return;
                case "LOOKMATERIALS":
                    Require(shop.Tab==ShopCounter.Shelf.Materials,"materials bound to wrong control");
                    if (age<47) return;
                    Go("LOOKGEAR"); Press(X); return;
                case "LOOKGEAR":
                    Require(shop.Tab==ShopCounter.Shelf.Equipment,"equipment bound to wrong control");
                    if (age<47) return;
                    Go("LOOKSET"); Press(X); return;
                case "LOOKSET":
                    Require(atlas==AtlasPage.HubShop && digitPage && digitChoice==0,"digit tab missing");
                    if (age<119) return;
                    Go("LOOKFREE"); Press(RightArrow); return;
                case "LOOKFREE":
                    Require(digitChoice==1 && DigitStyles.Current(game.P)==0,"preview equipped automatically");
                    if (age<67) return;
                    Go("LOOKLOCKED"); Press(RightArrow); return;
                case "LOOKLOCKED":
                    Require(digitChoice==2 && !DigitStyles.Owns(game.P,digitChoice),"locked preview missing");
                    if (age<76) return;
                    Go("LOOKREVIEW"); Press(C); return;
                case "LOOKREVIEW":
                    Require(digitReview && game.P.gold==60 && DigitStyles.Remaining(game.P)==4,"review charged early");
                    if (age<138) return;
                    Go("LOOKWON"); Press(Z); return;
                case "LOOKWON":
                    Require(!digitReview && digitPage && !digitError && digitChoice>=2 && DigitStyles.Owns(game.P,digitChoice)
                        && game.P.gold==60-DigitStyles.Price && DigitStyles.Current(game.P)==0 && DigitStyles.Remaining(game.P)==3,
                        "package delivery: "+digitNote);
                    Require(!string.IsNullOrEmpty(digitNote) && !digitNote.Contains("Z"),"unexpected key prompt: "+digitNote);
                    if (age<131) return;
                    lookWon=digitChoice;
                    Trace($"LOOK_GAIN id={lookWon} style={DigitStyles.Name(lookWon)} gold={game.P.gold} note={digitNote}");
                    Go("LOOKEQUIP"); Press(Z); return;
                case "LOOKEQUIP":
                    Require(!digitError && DigitStyles.Current(game.P)==lookWon && game.P.gold==60-DigitStyles.Price,
                        "not equipped: "+digitNote);
                    if (age<103) return;
                    CheckSaved();
                    Trace($"LOOK_ACTIVE id={lookWon} style={DigitStyles.Name(lookWon)} note={digitNote}");
                    Go("LOOKSTREET"); Press(Escape); return;
                case "LOOKSTREET":
                    Require(atlas==AtlasPage.Closed && game.Walking && age<160,"not on the street");
                    if (age<40) return;
                    if (world.Nav.Y>717) { Press(UpArrow); return; }
                    Go("RETURN"); return;
                case "RETURN":
                    WalkOntoGate("LOOKTURNIN"); return;
                case "LOOKTURNIN":
                    Require(game.SiteMenu && game.ActiveSite=="gate","gate prompt missing");
                    if (age<85) return;
                    Go("LOOKQUEST"); Press(Z); return;
                case "LOOKQUEST":
                    Require(game.Walking && game.P.level==3 && game.P.claimedRewards.Contains("c1_q01_patrol_report"),"quest not collected");
                    Require(age<165,"could not step off the portal");
                    if (age<42) return;
                    if (world.Nav.Y>717) { Press(UpArrow); return; }
                    Go("REVISIT"); return;
                case "REVISIT":
                    WalkOntoGate("LOOKROOM"); return;
                case "LOOKROOM":
                    Require(game.SiteMenu && game.ActiveSite=="gate" && game.SiteRow(game.SiteIndex).title.Contains("C1-02"),"slope missing");
                    if (age<87) return;
                    Go("LOOKFIGHT"); Press(Z); return;
                case "LOOKFIGHT":
                    Require(game.Battle!=null && game.Battle.EncounterId=="C1-02" && age<800,"unexpected second room");
                    Require(DigitStyles.Current(game.P)==lookWon,"equipped appearance lost");
                    if (age==1) CheckSceneSprites(false);
                    if (game.Cleared)
                    {
                        Require(lookLabelFrames>24 && battleReport.Best>=2,"insufficient visible digits");
                        ++wins;
                        Trace($"LOOK_CLEAR id={lookWon} style={DigitStyles.Name(lookWon)} frames={lookLabelFrames} combo={battleReport.Best}");
                        Go("LOOKRESULT"); return;
                    }
                    if (battleReport.Numbers.Take(battleReport.Count).Any(n=>n.Actor>=0)) ++lookLabelFrames;
                    LookFightInput(); return;
                case "LOOKRESULT":
                    Require(game.Cleared && game.P.level==4 && game.P.gold==120-DigitStyles.Price,"second settlement missing");
                    if (age<166) return;
                    Go("LOOKBACK"); Press(Z); return;
                case "LOOKBACK":
                    Require(game.Walking && !game.InRoom && AtTownStart && DigitStyles.Current(game.P)==lookWon &&
                        game.P.claimedRewards.Contains("c1_c02_clear"),"return not recorded");
                    if (age<83) return;
                    rolling=false; Go("FINISH"); return;
                default: throw new InvalidOperationException(phase);
            }
        }

        // The ranged enemies back away as the hero approaches. Close distance before
        // attacking, then alternate direction through the target with the three passes.
        void LookFightInput()
        {
            var b=game.Battle;
            var e=b.Enemies.Where(f=>f.IsAlive).OrderBy(f=>Math.Abs(b.X-f.X)+2*Math.Abs(b.Y-f.Y)).FirstOrDefault();
            if (e==null) return;
            float dx=e.X-b.X, dy=e.Y-b.Y;
            if (age%45==0) Trace($"slope x={b.X:F0} y={b.Y:F0} hp={b.Hp} target={e.X:F0},{e.Y:F0} left={e.Health:F1} action={b.Action}");
            InputKey face=dx>0 ? RightArrow:LeftArrow;
            if (age==5) { Press(RightArrow,Q); return; }
            if (b.Action==CombatAction.Traverse)
            {
                if (b.Crossing<3 && b.CrossingTick>=20 && age%3==0) Press(face,E);
                return;
            }
            if (Math.Abs(dx)<108 && Math.Abs(dy)<13 && b.CrossingCooldown==0 && b.Mp>=12 && age%3==0)
            { Press(face,E); return; }
            InputKey x=Math.Abs(dx)>32 || dx*b.Facing<0 ? face:None;
            InputKey y=Math.Abs(dy)>4 ? dy>0 ? DownArrow:UpArrow : None;
            InputKey attack=None;
            if (Math.Abs(dx)<49 && Math.Abs(dy)<18 && age%3==0)
                attack=b.CanChase ? A : b.BreakCooldownMs<=0 && age%9==0 ? S : X;
            Press(new[]{x,y,attack}.Where(k=>k!=None).ToArray());
        }
    }
}
