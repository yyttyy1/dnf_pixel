// QA-only: sample the live game framebuffer after IMGUI, without mutating game state.
using System;
using System.IO;
using System.Collections;
using System.Globalization;
using System.Linq;
using System.Runtime.InteropServices;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static StreamWriter track;
        static string poseName;
        static int poseSlot;
        static string FolderFilm => Path.Combine(TestUserRoot(),"..");
        bool rolling, finished;
        int beats;
        int DigitIndex => -1;
        int DigitChoice => -1;
        internal static void RecordPose(string clip, int slot) { poseName=clip; poseSlot=slot; }

        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
        [DllImport("user32.dll")] static extern bool PostMessageW(IntPtr h, uint msg, IntPtr w, IntPtr l);
        void ToggleRun(int step)
        {
            if (step!=0 && step!=2 && step!=5 && step!=7) return;
            var window=new IntPtr(long.Parse(File.ReadAllText(Path.Combine(FolderFilm,"child.txt"))));
            Require(GetWindowThreadProcessId(window,out uint pid)!=0 && pid==System.Diagnostics.Process.GetCurrentProcess().Id,"window changed");
            uint msg=step==2?0x201u:step==5?0x202u:0x200u;
            int point=step==7? 920+(220<<16) : 967+(45<<16);
            Require(PostMessageW(window,msg,new IntPtr(step==2?1:0),new IntPtr(point)),"post failed");
        }

        void FlowInput()
        {
            Require(!game.Defeated && !game.Pending && !controls.Paused && fightTheme==0,"unexpected game state "+Snapshot());
            switch (phase)
            {
                case "BOOT":
                    Require(game.Walking && world.Near=="gate" && game.P.encounterCounter==0 && game.P.level==1,"fresh start expected");
                    Trace("gui="+passes+" "+Snapshot());
                    Go("PREPARE"); return;
                case "PREPARE":
                    if (age<28) { ToggleRun(age-12); return; }
                    Require(world.Running && age<210,"street blocked "+world.Nav.Y);
                    if (world.Nav.Y>604) { Press(UpArrow); return; }
                    Go("OPEN"); return;
                case "OPEN":
                    if (age<32) return;
                    rolling=true; Go("STREET"); return;
                case "STREET":
                    if (age<70) return;
                    Require(age<240,"south gate blocked");
                    if (world.Near!="gate") { Press(DownArrow); return; }
                    Go("GATE"); return;
                case "GATE":
                    Require(world.Near=="gate" && game.Walking,"not near gate");
                    if (age<54) return;
                    Go("ROUTE"); Press(Z); return;
                case "ROUTE":
                    Require(game.SiteMenu && game.ActiveSite=="gate" && game.SiteCount==1,"route missing");
                    if (age<145) return;
                    Trace("row="+game.SiteRow(game.SiteIndex).title);
                    Go("TRAIL"); Press(Z); return;
                case "TRAIL":
                    Require(game.Trail.Active && age<300,"trail not open or blocked");
                    if (age<49) return;
                    if (game.Trail.Near!=TrailStop.Stone) { Press(RightArrow); return; }
                    Go("STONE"); return;
                case "STONE":
                    Require(game.Trail.Active && game.Trail.Near==TrailStop.Stone,"missing trail stone");
                    if (age<63) return;
                    Press(Z); Go("FIGHT"); return;
                case "FIGHT":
                    Require(game.Battle!=null && game.Battle.EncounterId=="C1-01" && age<800,"first room missing");
                    if (age==1) CheckSceneSprites(false);
                    if (game.Cleared) { ++wins; Go("CLEAR"); return; }
                    if (age<92)
                    {
                        if (age==4) Press(Q);
                        else if (age==30) Press(C);
                        else if (age==73) Press(D);
                    }
                    else FightTest();
                    return;
                case "CLEAR":
                    Require(game.Cleared && game.P.level==2 && game.P.gold==30,"first clear missing");
                    if (age<234) return;
                    Go("TOWN"); Press(Z); return;
                case "TOWN":
                    Require(game.Walking && !game.InRoom && game.P.claimedRewards.Contains("c1_c01_clear"),"return "+Snapshot());
                    if (age<105) return;
                    Trace("wins="+wins+" "+Snapshot());
                    Go("BAG"); Press(I); return;
                case "BAG":
                    Require(atlas==AtlasPage.HubItems,"inventory missing");
                    if (age<145) return;
                    Go("END"); Press(Escape); return;
                case "END":
                    Require(game.Walking && atlas==AtlasPage.Closed,"return missing");
                    if (age<89) return;
                    rolling=false; Go("FINISH"); return;
                case "FINISH":
                    Require(finished,"capture did not close");
                    CheckSaved(); Go("SAVE"); return;
                default: throw new InvalidOperationException(phase);
            }
        }

        internal static void LogTrack(CampaignMixer m)
        {
            if (track==null) return;
            var c=CultureInfo.InvariantCulture;
            track.Write(Time.frameCount+"\t"+m.Current+"\t"+m.Position.ToString("R",c)+"\t"+m.MusicGain.ToString("R",c)+"\t"+m.SfxGain.ToString("R",c));
            foreach (var voice in m.Voices) track.Write("\t"+(voice==null?"-":voice.Serial+":"+voice.Id));
            track.WriteLine();
        }

        IEnumerator Film()
        {
            var wait=new WaitForEndOfFrame();
            using (track=new StreamWriter(Path.Combine(FolderFilm,"audio.tsv")))
            {
                while (!rolling) yield return wait;
                int start=Time.frameCount;
                Trace($"START_RECORD {Screen.width}x{Screen.height}");
                var frame=new Texture2D(Screen.width,Screen.height,TextureFormat.RGB24,false);
                using (var file=new FileStream(Path.Combine(FolderFilm,"frames.rgb"),FileMode.CreateNew,FileAccess.Write,FileShare.Read,1048576))
                using (var meta=new StreamWriter(Path.Combine(FolderFilm,"frames.tsv")))
                {
                    bool preview=Environment.GetEnvironmentVariable("P4_FLOW_PREVIEW")=="sparse";
                    string previousStage="STREET";
                    meta.WriteLine("index\tframe\tphase\tage\tms\ttheme\tpaused\tclip\tslot\taction\tsegment\tx\ty\tfacing\thp\tenemy\twarning\tcleared\tcombo\tlevel\tgold\tatlas\tlabels\troom\tstreet_x\tstreet_y\ttrail_x\ttrail_y\tsite\tkeys\tdigit\tdigit_choice");
                    while (rolling)
                    {
                        Require(beats++==Time.frameCount-start && Time.captureFramerate==60 && Mathf.Abs(Time.deltaTime-1f/60f)<.000001f,"capture clock");
                        if (!preview || age==12 || age%60==48)
                        {
                            frame.ReadPixels(new Rect(0,0,frame.width,frame.height),0,0,false);
                            if (!preview)
                            {
                                byte[] rgb=frame.GetRawTextureData();
                                file.Write(rgb,0,rgb.Length);
                            }
                            else File.WriteAllBytes(Path.Combine(FolderFilm,$"{Time.frameCount-start:D4}-{phase}.png"),frame.EncodeToPNG());
                        }
                        var b=game.Battle;
                        float hp=0; int warning=0;
                        if (b!=null) foreach(var enemy in b.Enemies) if (enemy.IsAlive) { hp+=enemy.Health; if(enemy.IsWarning) ++warning; }
                        // Go() queues a key to be consumed on the next Update. Log the UI actually drawn.
                        string shown=age==0 && sim.Length>0 ? previousStage : phase;
                        previousStage=phase;
                        string screen = atlas==AtlasPage.HubItems ? "BAG" : game.Cleared ? "CLEAR" : b!=null ? "FIGHT" : game.Trail.Active ? game.Trail.Near==TrailStop.Stone ? "STONE" : "TRAIL" : game.SiteMenu ? "ROUTE" : shown=="LOOK" ? "TOWN" : shown;
                        meta.WriteLine(FormattableString.Invariant($"{Time.frameCount-start}\t{Time.frameCount}\t{screen}\t{age}\t{b?.ElapsedMs:R}\t{fightTheme}\t{controls.Paused}\t{(b==null?null:poseName)}\t{poseSlot}\t{b?.Action}\t{b?.SegmentId}\t{b?.X:R}\t{b?.Y:R}\t{b?.Facing}\t{b?.Hp}\t{hp:R}\t{warning}\t{game.Cleared}\t{battleReport.Combo}\t{game.P.level}\t{game.P.gold}\t{atlas}\t{battleReport.Count}\t{b?.EncounterId}\t{world.Nav.X:R}\t{world.Nav.Y:R}\t{game.Trail.X:R}\t{game.Trail.Y:R}\t{game.ActiveSite}\t{string.Join("+",prev)}\t{DigitIndex}\t{DigitChoice}"));
                        yield return wait;
                    }
                }
                Destroy(frame);
                Trace($"END_RECORD start={start} count={Time.frameCount-start}");
                track.Flush(); track=null;
            }
            finished=true;
        }
    }
}
