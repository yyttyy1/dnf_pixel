// Compiled in the disposable Windows Player only. Drives the existing Update loop via the key adapter.
using System;
using System.IO;
using System.Linq;
using DnfPixel.Input;
using DnfPixel.Combat;
using DnfPixel.Progression;
using UnityEngine;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static InputKey[] sim = Array.Empty<InputKey>(), prev = Array.Empty<InputKey>();
        internal static bool TestHeld(InputKey key) => key != None && sim.Contains(key);
        internal static bool TestDown(InputKey key) => TestHeld(key) && !prev.Contains(key);
        static string phase = "BOOT", choice;
        static int age, actions, ageTotal, wins, retries;
        static bool stopped;
        static string task => Environment.GetEnvironmentVariable("P4_SOLO_TEST");
        static string testName => Environment.GetEnvironmentVariable("P4_SOLO_NAME");
        int passes;

        void Trace(string value) => Debug.Log("SOLO " + Time.frameCount + " " + phase + " " + value);
        string Snapshot() => $"id={RosterId} name={RosterName} class={game.P.classId} lv={game.P.level} exp={game.P.experience} gold={game.P.gold} rooms={game.P.encounterCounter} rewards={string.Join(",",game.P.claimedRewards)} objective={game.Objective} near={world.Near} msg={game.Message}";
        void Require(bool ok, string msg) { if (!ok) throw new InvalidOperationException(msg); }
        void Go(string next)
        {
            phase = next; age=0;
            Trace(Snapshot());
        }
        void Press(params InputKey[] keysToSend)
        {
            sim=keysToSend;
            if (sim.Length>0 && !sim.SequenceEqual(prev)) Trace("adapter="+string.Join("+",sim));
        }
        bool ChooseRosterButton(string label)
        {
            if (Event.current.type!=EventType.Repaint || choice==null || label!=choice) return false;
            Trace("IMGUI button result injected: "+label);
            choice=null;
            return true;
        }
        void LateUpdate()
        {
            if (stopped) return;
            try
            {
                prev=sim; sim=Array.Empty<InputKey>(); ++age; ++ageTotal;
                Require(Application.isBatchMode && !Application.isEditor && DataFolder==Environment.GetEnvironmentVariable("P4_SOLO_DIR"), "bad isolated path: "+DataFolder);
                Require(error==null,"Awake: "+error);
                Require(ageTotal<36000 && age<7500,"timeout "+phase+" "+Snapshot());
                if (ageTotal==1) { Application.targetFrameRate=60; Trace("root="+DataFolder+" task="+task); }
                if (ageTotal<5) return;
                if (!focused && ageTotal==5) { Trace("simulated focus in batchmode"); OnApplicationFocus(true); }
                Require(focused,"not focused");
                if (release || phase!="FIGHT" && age<3) return;
                StepTest();
            }
            catch (Exception ex) { stopped=true; Debug.LogError("SOLO FAIL "+phase+" "+ex); Application.Quit(13); }
        }

        void StepTest()
        {
            switch (phase)
            {
                case "BOOT":
                    Require(game.Walking && !controls.Paused && world.Near=="gate" && atlas==AtlasPage.Closed, "spawn "+Snapshot());
                    Trace("scene="+gameObject.scene.name+" walking="+game.Walking+" atlas="+atlas+" gui="+passes+" "+Snapshot());
                    if (task=="fresh")
                    {
                        Require(RosterId==CharacterRoster.Original && game.P.encounterCounter==0 && roster.Count==1, "not fresh");
                        Go("PAUSE"); Press(Escape); return;
                    }
                    Require(RosterName==testName && RosterId!=CharacterRoster.Original && roster.Count==2, "wrong active slot");
                    CheckSaved();
                    Require(game.P.claimedRewards.Contains("c1_c01_clear"),"first reward lost");
                    if (task=="extend" || task=="deliver" || task=="chapter2") { Go("GATE"); return; }
                    Finish("reopened"); return;
                case "PAUSE":
                    Require(controls.Paused,"menu missing"); Trace("paused menu rows="+PauseCount);
                    Go("RESUME"); Press(Escape); return;
                case "RESUME":
                    Require(!controls.Paused,"still paused"); Go("ROSTER"); Press(F2); return;
                case "ROSTER":
                    Require(atlas==AtlasPage.Roster,"F2 did not open roster");
                    Trace("F2 opened "+atlas+" passes="+passes);
                    Go("CREATE"); choice="新建角色"; return;
                case "CREATE":
                    if (rosterForm!=RosterForm.Create)
                    {
                        if (age<12) return;
                        Require(passes==0,"rendered roster missing create");
                        Trace("no IMGUI in batchmode; invoke form callback"); RosterEdit(true); choice=null;
                    }
                    rosterDraft=testName; Trace("name field injected="+rosterDraft);
                    Go("NEXT"); choice="下一步"; return;
                case "NEXT":
                    if (rosterForm!=RosterForm.ConfirmCreate)
                    {
                        if (age<12) return;
                        Require(passes==0,"cannot validate: "+rosterNote);
                        Trace("no IMGUI; invoke name validation");
                        RosterRun(()=>{ rosterDraft=roster.CheckName(rosterDraft); rosterForm=RosterForm.ConfirmCreate; });
                    }
                    Go("SWITCH"); choice="确认创建";
                    if (passes==0) { Trace("no IMGUI; invoke create callback"); choice=null; RosterRun(()=>{ roster.CreateCampaign(rosterDraft,rosterClass,config); ReloadRoster(); }); }
                    return;
                case "SWITCH":
                    if (age<8) return;
                    Require(RosterName==testName && RosterId!=CharacterRoster.Original && game.Walking && world.Near=="gate" && roster.Count==2 && game.P.encounterCounter==0,"create: "+rosterNote);
                    CheckSaved(); Go("GATE"); return;
                case "GATE":
                    Require(world.Near=="gate" && game.Walking,"not at south gate");
                    Go("ROUTE"); Press(Z); return;
                case "ROUTE":
                    Require(game.SiteMenu && game.ActiveSite=="gate","gate menu missing");
                    Trace("row="+game.SiteRow(game.SiteIndex).title); Go("STEP"); Press(Z); return;
                case "STEP":
                    if (game.Trail.Active) { Go("TRAIL"); return; }
                    if (game.InRoom) { Go("FIGHT"); return; }
                    Require((task=="extend" || task=="deliver" || task=="chapter2") && game.Walking,"route not opened");
                    if (++actions>9 || task=="deliver" || game.P.claimedRewards.Contains("c2_q05_close")) { Go("SAVE"); return; }
                    Go("GATE"); return;
                case "TRAIL":
                    if (game.Trail.Near!=TrailStop.Stone) { Press(RightArrow); return; }
                    Trace("stone x="+game.Trail.X+" y="+game.Trail.Y); Go("FIGHT"); Press(Z); return;
                case "FIGHT":
                    Require(!game.Pending && game.Battle!=null,"battle blocked "+Snapshot());
                    if (game.Defeated)
                    {
                        Trace("defeat="+game.Battle.CurrentRoomName+" hp="+game.Battle.Hp+" retries="+retries+" "+Snapshot());
                        if (retries>=3) { Go("RETREAT"); Press(Z); return; }
                        ++retries; Go("RETRY"); Press(R); return;
                    }
                    if (game.Cleared) { ++wins; Go("TOWN"); Press(Z); return; }
                    FightTest(); return;
                case "RETRY":
                    Require(game.Running && game.Battle.Hp>0,"retry failed");
                    Trace("R retry="+game.Battle.CurrentRoomName+" hp="+game.Battle.Hp); Go("FIGHT"); return;
                case "RETREAT":
                    Require(game.Walking && world.Near=="gate","retreat failed");
                    Trace("retreated after defeat "+Snapshot()); Go("SAVE"); return;
                case "TOWN":
                    Require(game.Walking && !game.InRoom && !game.Pending && game.P.claimedRewards.Contains("c1_c01_clear"),"return "+Snapshot());
                    Trace("wins="+wins+" "+Snapshot());
                    if ((task=="extend" && wins<3) || task=="chapter2") Go("GATE"); else Go("SAVE"); return;
                case "SAVE": Go("CHECK"); Press(F5); return;
                case "CHECK": CheckSaved(); Go("EXIT"); Press(Escape); return;
                case "EXIT":
                    Require(controls.Paused,"exit menu");
                    if (pauseRow<3) {age=0; Press(DownArrow); return;}
                    Go("EXIT_PROMPT"); Press(Z); return;
                case "EXIT_PROMPT":
                    Require(danger,"exit confirm missing"); Go("EXIT_YES"); Press(DownArrow); return;
                case "EXIT_YES":
                    Require(danger && pauseRow==1,"exit choice"); Finish("saved"); Press(Z); return;
                case "EXPECT_QUIT": throw new InvalidOperationException("save and quit did not exit");
                default: throw new InvalidOperationException(phase);
            }
        }

        void FightTest()
        {
            BattleSimulation b=game.Battle;
            bool mine=task=="chapter2" && (b.EncounterId!="C2-03" || retries>0);
            var e=(mine ? b.MinePriority:null) ?? b.Enemies.Where(v=>v.IsAlive).OrderBy(v=>Math.Abs(b.X-v.X)+2*Math.Abs(b.Y-v.Y)).FirstOrDefault();
            if (age==1 || age%60==0) Trace($"room={b.CurrentRoomName} ms={b.ElapsedMs:F0} hp={b.Hp} atk={b.Action} enemy={e?.Health} pos={b.X:F0},{b.Y:F0} target={e?.X:F0},{e?.Y:F0}");
            if (e==null) return;
            var dx=e.X-b.X; var dy=e.Y-b.Y;
            var x=Math.Abs(dx)>47 || Math.Sign(dx)!=b.Facing ? dx>0? RightArrow : LeftArrow : None;
            var y=Math.Abs(dy)>5 ? dy>0 ? DownArrow : UpArrow : None;
            InputKey attack=None;
            if (Math.Abs(dy)<28 && Math.Abs(dx)<(mine?70:108) && age%3==0)
                attack=b.CanChase ? InputKey.A : game.P.level>1 && b.BreakCooldownMs<=0 && age%9==0 ? InputKey.S : InputKey.X;
            if (mine)
            {
                if (b.MineShieldFacingPlayer(e) || Math.Abs(dx)>130 && Math.Abs(dy)<30)
                {
                    x=dx>0?RightArrow:LeftArrow;
                    attack=age%3==0 && b.CrossingCooldown==0? E : None;
                }
                if (b.MineVenting && b.MineVentHits(b.Y) && e.WarningProgress>.64) attack=age%3==0?C:None;
            }
            Press(new [] {x,y,attack}.Where(k=>k!=None).ToArray());
        }
        void CheckSaved()
        {
            string path=game.Service.StorageDescription;
            Require(path==roster.SavePath(RosterId) && path.StartsWith(DataFolder+Path.DirectorySeparatorChar),"save escaped");
            var disk=new ProfileStorage(path).WithCatalog(game.Service.Catalog).Load();
            Require(disk.Status==ProfileLoadStatus.Current && ProfileCodec.Encode(disk.Profile)==ProfileCodec.Encode(game.P),"disk diverged");
            Trace("disk=current match path="+path+" "+Snapshot());
        }
        void Finish(string result)
        {
            if (task=="fresh" || task=="reopen") Require(game.P.claimedRewards.Count()==1 && game.P.encounterCounter==1 && game.Service.Catalog.Level(1).expToNext==60 && game.P.level==2 && game.P.experience==0,"first settlement");
            if (task=="extend" || task=="reload") Require(game.P.claimedRewards.Contains("c1_c04_boss") && game.P.encounterCounter==4,"boss not cleared");
            if (task=="deliver" || task=="readc2") Require(game.P.claimedRewards.Contains("c1_q05_chapter_close") && game.P.level==10 && game.Objective.StartsWith("C2-01"),"second chapter unavailable");
            if (task=="chapter2" || task=="readc3") Require(game.P.claimedRewards.Contains("c2_q05_close") && game.P.level==20 && game.Objective.StartsWith("C3-01"),"third chapter unavailable");
            Trace("PASS "+result+" "+Snapshot());
            if (result=="saved") { Go("EXPECT_QUIT"); return; }
            stopped=true; Application.Quit();
        }
    }
}
