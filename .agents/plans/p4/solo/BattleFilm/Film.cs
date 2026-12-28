// QA only. Post mouse messages solely to the Unity child of this isolated test process.
using System;
using System.IO;
using System.Collections;
using System.Globalization;
using System.Runtime.InteropServices;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
        [DllImport("user32.dll")] static extern bool PostMessageW(IntPtr h, uint msg, IntPtr w, IntPtr l);
        int endFrames, menuFrames;
        float frozenAt;
        bool menuChecked, escaped;
        static StreamWriter track;
        static string poseName;
        static int poseSlot;
        static string FolderFilm => Path.Combine(TestUserRoot(),"..");

        internal static void RecordPose(string clip, int slot)
        {
            poseName=clip; poseSlot=slot;
        }

        void ClickAt(int step,int x)
        {
            if (step!=0 && step!=2 && step!=5 && step!=7) return;
            var window=new IntPtr(long.Parse(File.ReadAllText(Path.Combine(FolderFilm,"child.txt"))));
            Require(GetWindowThreadProcessId(window,out uint pid)!=0 && pid==System.Diagnostics.Process.GetCurrentProcess().Id,"window changed");
            uint msg=step==2?0x201u:step==5?0x202u:0x200u;
            int point=step==7? 920+(220<<16) : x+(68<<16);
            Require(PostMessageW(window,msg,new IntPtr(step==2?1:0),new IntPtr(point)),"post failed");
            Trace($"MOUSE {msg} point={point & 65535},{point >> 16} hud={fightTheme} age={age}");
        }

        bool CheckFilmControls()
        {
            // Mouse pause and resume on the second fight, well before recording.
            if (wins==1 && !menuChecked)
            {
                if (controls.Paused)
                {
                    if (++menuFrames==1) frozenAt=game.Battle.ElapsedMs;
                    Require(game.Battle.ElapsedMs==frozenAt && menuFrames<25,"pause clock");
                    if (menuFrames==10) Press(InputKey.Escape);
                    return true;
                }
                if (menuFrames>0)
                {
                    Require(menuFrames==10,"pause resume");
                    menuChecked=true;
                    Trace("CLICK_PAUSE_PASS");
                }
                else
                {
                    ClickAt(age-24,1234);
                    Require(age<42,"mouse pause button");
                }
            }
            if (wins!=3) return false;
            if (!escaped)
            {
                Require(menuChecked && fightTheme==0,"expected A");
                if (age==1)
                {
                    frozenAt=game.Battle.ElapsedMs;
                    Press(InputKey.Escape);
                    return true;
                }
                Require(game.Battle.ElapsedMs==frozenAt,"pause changed battle time");
                if (age<=18)
                {
                    Require(controls.Paused,"missing pause menu");
                    ClickAt(age-5,1128); // covered by pause: must not change to B
                    if (age==18) Press(InputKey.Escape);
                    return true;
                }
                Require(!controls.Paused,"failed resume");
                escaped=true;
                age=1; // resume the same QA input cadence
                Trace("ESC_PAUSE_PASS");
            }
            // Before the cut, capture three nearby states for the still comparisons.
            ClickAt(age-300,1128); ClickAt(age-317,1176); ClickAt(age-334,1080);
            ClickAt(age-871,1128); ClickAt(age-1271,1176);
            if (age==315 || age==900) Require(fightTheme==1,"expected B");
            if (age==332 || age==1300) Require(fightTheme==2,"expected C");
            if (age==350) Require(fightTheme==0,"return A");
            return false;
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
                while (phase!="FIGHT" || wins!=3) yield return wait;
                int start=Time.frameCount;
                Trace($"START_RECORD {Screen.width}x{Screen.height} {game.Battle.CurrentRoomName}");
                var frame=new Texture2D(Screen.width,Screen.height,TextureFormat.RGB24,false);
                using (var file=new FileStream(Path.Combine(FolderFilm,"frames.rgb"),FileMode.CreateNew,FileAccess.Write,FileShare.Read,1048576))
                using (var meta=new StreamWriter(Path.Combine(FolderFilm,"frames.tsv")))
                {
                    meta.WriteLine("index\tframe\tage\tms\ttheme\tpaused\tclip\tslot\taction\tsegment\tx\ty\tfacing\thp\tenemy\twarning\tcleared\tcombo\tkeeper_warning");
                    while (phase=="FIGHT" && wins==3)
                    {
                        frame.ReadPixels(new Rect(0,0,frame.width,frame.height),0,0,false);
                        byte[] rgb=frame.GetRawTextureData();
                        file.Write(rgb,0,rgb.Length);
                        var b=game.Battle;
                        float hp=0; int warning=0;
                        foreach(var enemy in b.Enemies) if (enemy.IsAlive) { hp+=enemy.Health; if(enemy.IsWarning) ++warning; }
                        meta.WriteLine(FormattableString.Invariant($"{Time.frameCount-start}\t{Time.frameCount}\t{age}\t{b.ElapsedMs:R}\t{fightTheme}\t{controls.Paused}\t{poseName}\t{poseSlot}\t{b.Action}\t{b.SegmentId}\t{b.X:R}\t{b.Y:R}\t{b.Facing}\t{b.Hp}\t{hp:R}\t{warning}\t{game.Cleared}\t{battleReport.Combo}\t{b.CourtKeeper?.IsWarning==true}"));
                        yield return wait;
                    }
                }
                Destroy(frame);
                Trace($"END_RECORD start={start} count={Time.frameCount-start}");
                track.Flush(); track=null;
            }
        }
    }
}
