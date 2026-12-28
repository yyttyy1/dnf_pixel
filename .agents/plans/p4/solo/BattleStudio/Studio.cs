// Compiled only into the isolated QA driver. No writes to the build or active save.
using System;
using System.Collections;
using System.IO;
using UnityEngine;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal static readonly bool NoFlashes = Environment.GetEnvironmentVariable("STUDIO_NO_FLASH") == "1";
        static int sampleFrame, poseIndex, lightCount;
        static string poseName;
        static bool mesh;
        static float scale;

        internal static void StudioPose(string clip, int slot, bool bend, float size)
        {
            sampleFrame=Time.frameCount; poseName=clip; poseIndex=slot;
            mesh=bend; scale=size; lightCount=0;
        }

        internal static bool DrawLight()
        {
            if (!NoFlashes) ++lightCount;
            return !NoFlashes;
        }

        void StudioKeys()
        {
            var b=game.Battle;
            Require(game.Running && !controls.Paused && view.AppearanceIssue==null && b.EncounterId=="C4-01","unexpected room");
            if (age==1) StartCoroutine(StudioFilm());
            // Keep the three traversals clear of the stationary target, then return to
            // the same lane for X. Only its normal hit unlocks the reverse A input.
            if (age<=15) Press(UpArrow);
            if (age==18 || age==30 || age==43) Press(RightArrow,E);
            if (age>=70 && age<91) Press(LeftArrow,DownArrow);
            if (age==92) Press(LeftArrow,X);
            if (age==132) { Require(b.CanChase,"chase window"); Press(RightArrow,A); }
            if (age==172) Press(S);
            if (age==228) Press(X);
            if (age>=272 && age<299) Press(RightArrow,UpArrow);
            if (age==322 || age==334 || age==347) Press(LeftArrow,E);
            Require(age<400,"capture stalled");
        }

        IEnumerator StudioFilm()
        {
            var wait=new WaitForEndOfFrame();
            var path=Path.Combine(TestUserRoot(),"..",NoFlashes?"no-flash":"original-fx");
            var frame=new Texture2D(Screen.width,Screen.height,TextureFormat.RGB24,false);
            Trace($"STUDIO {Screen.width}x{Screen.height} {game.Battle.CurrentRoomName} noFlash={NoFlashes} weapon={Appearance.Hand.Visual}");
            using (var file=new FileStream(Path.Combine(path,"frames.rgb"),FileMode.CreateNew,FileAccess.Write,FileShare.Read,1048576))
            using (var meta=new StreamWriter(Path.Combine(path,"frames.tsv")))
            {
                meta.WriteLine("i\tframe\tposeFrame\tms\tclip\tslot\tbend\tscale\tlights\taction\tsegment\tstep\ttick\tx\ty\tface\thp\tmp\ttarget\tcanChase");
                for (int i=0;i<390;i++)
                {
                    yield return wait;
                    frame.ReadPixels(new Rect(0,0,frame.width,frame.height),0,0,false);
                    var rgb=frame.GetRawTextureData();
                    file.Write(rgb,0,rgb.Length);
                    var b=game.Battle;
                    var foot=stage.WorldToScreenPoint(CombatSliceView.Position(b.X,b.Y));
                    meta.WriteLine(FormattableString.Invariant($"{i}\t{Time.frameCount}\t{sampleFrame}\t{b.ElapsedMs:R}\t{poseName}\t{poseIndex}\t{mesh}\t{scale:R}\t{lightCount}\t{b.Action}\t{b.SegmentId}\t{b.Crossing}\t{b.CrossingTick}\t{foot.x:R}\t{Screen.height-foot.y:R}\t{b.Facing}\t{b.Hp:R}\t{b.Mp:R}\t{b.Enemies[0].Health:R}\t{b.CanChase}"));
                }
            }
            Destroy(frame);
            Trace("PASS STUDIO frames=390");
            stopped=true;
            Application.Quit();
        }
    }
}
