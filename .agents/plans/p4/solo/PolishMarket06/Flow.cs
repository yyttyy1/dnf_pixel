// QA-only: sample the live game framebuffer after IMGUI, without mutating game state.
using System;
using System.IO;
using System.Collections;
using System.Globalization;
using System.Linq;
using DnfPixel.Progression;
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
        int DigitIndex => DigitStyles.Current(game.P);
        int DigitChoice => digitPage ? digitChoice : -1;
        internal static void RecordPose(string clip, int slot) { poseName=clip; poseSlot=slot; }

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
                    string previousStage="TOWN";
                    meta.WriteLine("index\tframe\tphase\tage\tms\ttheme\tpaused\tclip\tslot\taction\tsegment\tx\ty\tfacing\thp\tenemy\twarning\tcleared\tcombo\tlevel\tgold\tatlas\tlabels\troom\tstreet_x\tstreet_y\ttrail_x\ttrail_y\tsite\tkeys\tdigit\tdigit_choice\tore\torders\tauction_tab\tselection\tqty\tunit\tfocus\tstatus\tdisplayed_gold\tshop_mode\tshop_qty");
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
                                // Share the same native-resolution frame used by the export as soon as each page opens.
                                if (age==43) File.WriteAllBytes(Path.Combine(FolderFilm,$"{Time.frameCount-start:D4}-{phase}.png"),frame.EncodeToPNG());
                            }
                            else File.WriteAllBytes(Path.Combine(FolderFilm,$"{Time.frameCount-start:D4}-{phase}.png"),frame.EncodeToPNG());
                        }
                        var b=game.Battle;
                        float hp=0; int warning=0;
                        if (b!=null) foreach(var enemy in b.Enemies) if (enemy.IsAlive) { hp+=enemy.Health; if(enemy.IsWarning) ++warning; }
                        // Go() queues a key to be consumed on the next Update. Log the UI actually drawn.
                        string shown=age==0 && sim.Length>0 ? previousStage : phase;
                        previousStage=phase;
                        string screen = shown;
                        int ore=game.P.materials.Find(m=>m.itemId=="iron_ore")?.quantity ?? 0;
                        string note=atlas==AtlasPage.HubAuction ? auctionNote : digitPage ? digitNote : shop?.Note;
                        meta.WriteLine(FormattableString.Invariant($"{Time.frameCount-start}\t{Time.frameCount}\t{screen}\t{age}\t{b?.ElapsedMs:R}\t{fightTheme}\t{controls.Paused}\t{(b==null?null:poseName)}\t{poseSlot}\t{b?.Action}\t{b?.SegmentId}\t{b?.X:R}\t{b?.Y:R}\t{b?.Facing}\t{b?.Hp}\t{hp:R}\t{warning}\t{game.Cleared}\t{battleReport.Combo}\t{game.P.level}\t{game.P.gold}\t{atlas}\t{battleReport.Count}\t{b?.EncounterId}\t{world.Nav.X:R}\t{world.Nav.Y:R}\t{game.Trail.X:R}\t{game.Trail.Y:R}\t{game.ActiveSite}\t{string.Join("+",prev)}\t{DigitIndex}\t{DigitChoice}\t{ore}\t{auctionBook?.Orders.Count}\t{auctionTab}\t{(auctionBook==null?string.Empty:AuctionSelection?.ItemId)}\t{auctionCount}\t{auctionPrice}\t{auctionFocus}\t{note}\t{GoldText.Format(game.P.gold)}\t{shop?.Reviewing}\t{shop?.Quantity}"));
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
