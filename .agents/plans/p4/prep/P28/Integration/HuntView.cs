using System.Collections.Generic;
using DnfPixel.Combat;
using DnfPixel.SideHunts;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class CombatSliceView
    {
        HuntBattle hunt;
        readonly Dictionary<int, Sprite> huntFrames = new Dictionary<int, Sprite>();

        internal static Texture2D HuntSheet(int chapter) => Resources.Load<Texture2D>("P4/SideHunts/elite" + chapter);

        Sprite HuntPose()
        {
            int pose = hunt.Frame.Pose, chapter = hunt.Elite.Chapter;
            int key = chapter * 1024 + pose;
            if (huntFrames.TryGetValue(key, out var sprite)) return sprite;
            var sheet = HuntSheet(chapter);
            if (sheet && sheet.width == 1024 && pose >= 0 && pose / 8 < sheet.height / 128)
            {
                var rect = new Rect(128 * (pose % 8), sheet.height - 128 * (1 + pose / 8), 128, 128);
                sprite = Sprite.Create(sheet, rect, new Vector2(.5f, 12f / 128), 32, 0, SpriteMeshType.FullRect);
            }
            huntFrames.Add(key, sprite);
            return sprite;
        }

        void ReleaseHuntArt()
        {
            foreach (var sprite in huntFrames.Values) if (sprite) Object.Destroy(sprite);
            huntFrames.Clear();
        }
    }

    public sealed partial class M4Game
    {
        Texture2D railShield;

        void DrawHuntGuide()
        {
            var elite = game.HuntOffer;
            int n = elite.Chapter;
            bool framed = game.HasSeal(n);
            Label(876,145,335,"图鉴 · " + elite.Name,title);
            TrialLine(962,196,140,140,framed ? Gold : Jade);
            TrialLine(966,200,132,132,Ink);
            var sheet = CombatSliceView.HuntSheet(n);
            if (sheet)
            {
                float h = 128f / sheet.height;
                GUI.DrawTextureWithTexCoords(new Rect(968,202,128,128),sheet,new Rect(0,1-h,.125f,h));
            }
            Label(876,337,328,framed ? game.SealLabel(n) : "首次战胜可点亮纪念框",small,34);
            Label(876,371,328,elite.Guide,small,132);
        }

        // Project the same rectangular hit regions through the stage camera. Clip to the
        // walkable floor; the gold dashed line is a preview, solid red is the actual lock.
        void HuntMarkHud(HuntMark mark, int chapter)
        {
            float fit = Mathf.Min(Screen.width / 1280f, Screen.height / 720f);
            float scale = Screen.height / (stage.orthographicSize * 64f * fit);
            int X(float x) => Mathf.RoundToInt(640 + (x - BattleSimulation.Width / 2) * scale);
            int Y(float y) => Mathf.RoundToInt(360 + (y - BattleSimulation.Height / 2) * scale);
            bool shield = chapter == 2 && (mark.Kind == "prop" || mark.Kind == "target");
            int l = X(Mathf.Max(BattleSimulation.Left, mark.X - mark.HalfWidth));
            int r = X(Mathf.Min(BattleSimulation.Right, mark.X + mark.HalfWidth));
            int t = Y(Mathf.Max(BattleSimulation.Back, mark.Y - mark.HalfDepth));
            int b = Y(Mathf.Min(BattleSimulation.Front, mark.Y + mark.HalfDepth));
            if (l >= r || t >= b) return;
            bool preview = mark.Kind == "target" || mark.Kind == "track";
            Color color = mark.Kind == "ram" ? Ivory : mark.Kind == "safe" || shield && preview ? Jade :
                preview || shield ? Gold : new Color32(255,106,84,255);
            TrialLine(l,t,r-l,b-t,new Color(color.r,color.g,color.b,.15f));
            int span = preview && !shield ? 9 : 2048;
            for (int x = l; x < r; x += span + 6)
            {
                int w = Mathf.Min(span, r-x);
                TrialLine(x,t,w,3,color); TrialLine(x,b-3,w,3,color);
            }
            for (int y = t; y < b; y += span + 6)
            {
                int h = Mathf.Min(span, b-y);
                TrialLine(l,y,3,h,color); TrialLine(r-3,y,3,h,color);
            }
            if (mark.Kind == "safe" && r-l > 40)
                for (int i=0; i<8; i++)
                {
                    int y = (t+b)/2;
                    TrialLine(l+6+i,y-7+i,3,3,Ivory); TrialLine(l+6+i,y+7-i,3,3,Ivory);
                    TrialLine(r-9-i,y-7+i,3,3,Ivory); TrialLine(r-9-i,y+7-i,3,3,Ivory);
                }
            if (!shield) return;
            if (!railShield) railShield = Resources.Load<Texture2D>("P4/SideHunts/railshield");
            if (railShield) GUI.DrawTextureWithTexCoords(new Rect(l,t,r-l,b-t),railShield,
                mark.X < BattleSimulation.Width / 2 ? new Rect(0,0,1,1) : new Rect(1,0,-1,1));
        }

        void HuntHud()
        {
            var hunt = game.Hunt;
            var f = hunt.Frame;
            foreach (var mark in f.Marks) HuntMarkHud(mark,hunt.Elite.Chapter);
            Panel(22,18,1236,124);
            Label(45,25,700,$"{hunt.Elite.Name}  {f.EnemyHp:0}/{hunt.Elite.MaxHp:0}     生命 {f.Hp:0}/{f.MaxHp:0}    蓝量 {f.Mp:0}/{f.MaxMp:0}");
            Label(45,79,1090,f.Cue,small);
            ShowMobility(hunt.Battle);
        }

        void HuntResult()
        {
            Panel(230,160,820,365);
            Label(266,185,740,game.Hunt.Elite.Name + (game.Defeated ? " · 挑战失败" :
                game.HuntPending ? " · 纪念框未保存" : " · 挑战成功"),title);
            Label(266,240,740,game.Message,body,134);
            if (game.Defeated && Button(266,408,324,Key(Retry) + "   原地重试",true))
            { game.Retry(); controls.Flush(); DrawStage(); return; }
            if (game.HuntPending && Button(266,408,324,"放弃此次纪念并离开"))
            { game.LeaveHunt(); controls.Flush(); DrawStage(); return; }
            if (Button(662,408,346,Key(Interact) + (game.HuntPending ? "   重试保存" : "   回到原址"),!game.Defeated)) Confirm();
        }
    }
}
