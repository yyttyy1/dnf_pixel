using System;
using DnfPixel.Input;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed class CoopDuel
    {
        readonly BellLink link;
        readonly InputRouter keys;
        readonly Font font;
        readonly Texture2D tower, actors, eraser;
        readonly Color ink = new Color32(21, 22, 44, 255), gold = new Color32(255, 211, 120, 255),
            cyan = new Color32(115, 231, 242, 255), red = new Color32(255, 105, 105, 255),
            green = new Color32(140, 243, 176, 255);
        GUIStyle text, button;
        BellRaid Raid => link.Raid;
        int Me => link.Host ? 0 : 1;
        internal bool ExitRequested { get; private set; }

        internal CoopDuel(bool host, Action<string> send, InputRouter keys, Font font = null)
        {
            link = new BellLink(host, send);
            this.keys = keys;
            this.font = font;
            tower = Resources.Load<Texture2D>("P4/duel/tower");
            actors = Resources.Load<Texture2D>("P4/duel/actors");
            eraser = Resources.Load<Texture2D>("P4/duel/eraser");
        }

        internal void Receive(string packet) => link.Receive(packet);
        bool Held(InputActionId id) => keys.IsHeld(id) || UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(id));
        string K(InputActionId id) => keys.KeyLabel(id);

        internal void Tick(float delta, bool allowInput)
        {
            int mask = 0;
            if (allowInput && Application.isFocused)
            {
                if (Held(MoveLeft)) mask |= BellRaid.Left;
                if (Held(MoveRight)) mask |= BellRaid.Right;
                if (Held(MoveUp)) mask |= BellRaid.Up;
                if (Held(MoveDown)) mask |= BellRaid.Down;
                if (Held(BasicAttack)) mask |= BellRaid.Slash;
                if (Held(Break)) mask |= BellRaid.Heavy;
                if (Held(Jump)) mask |= BellRaid.Jump;
                if (Held(Guard)) mask |= BellRaid.Guard;
                if (Held(Interact)) mask |= BellRaid.Help;
                if (Raid.Over && UnityKeyboardAdapter.IsDown(keys.Profile.GetKey(Retry))) link.Retry();
            }
            link.Advance(delta, mask);
        }

        void Block(int x, int y, int w, int h, Color color)
        {
            if (w <= 0 || h <= 0) return;
            GUI.color = color;
            GUI.DrawTexture(new Rect(x,y,w,h), Texture2D.whiteTexture);
            GUI.color = Color.white;
        }

        void Caption(int x, int y, int w, string s, Color c, int size = 17)
        {
            text.fontSize = size;
            text.normal.textColor = c;
            GUI.Label(new Rect(x,y,w,29), s, text);
        }

        void Frame(int x, int y, int w, int h, Color color)
        {
            Block(x, y, w, 2, color);
            Block(x, y + h - 2, w, 2, color);
            Block(x, y, 2, h, color);
            Block(x + w - 2, y, 2, h, color);
        }

        void Actor(int x, int y, int row, int column, bool left, Color shade, int scale = 1)
        {
            if (!actors) { Block(x-12*scale, y-46*scale, 24*scale, 46*scale, shade); return; }
            GUI.color = shade;
            GUI.DrawTextureWithTexCoords(new Rect(x-64*scale, y-90*scale, 128*scale, 96*scale), actors,
                new Rect((column+(left ? 1 : 0))/8f, (3-row)/4f, left ? -1/8f : 1/8f, .25f));
            GUI.color = Color.white;
        }

        // Host tick only. The weak core is independent of the beam: charging still
        // raises both hammers even if the two bells open the shield mid-cast.
        void Keeper()
        {
            if (!eraser)
            {
                Actor(BellRaid.X, BellRaid.Y, 3, Raid.Exposed ? 6 : 0, false, Color.white, 2);
                return;
            }
            int row = Raid.Exposed ? 3 : 0, frame = (Raid.Time / 12) % 8;
            int after = Raid.Time % BellRaid.BeamPeriod;
            if (Raid.BeamIn <= BellRaid.Warning)
            {
                row++;
                frame = (BellRaid.Warning - Raid.BeamIn) * 8 / BellRaid.Warning;
            }
            else if (Raid.Time >= BellRaid.BeamPeriod && after < 48)
            {
                row += 2;
                frame = after / 6;
            }
            int x = BellRaid.X, y = BellRaid.Y;
            Block(x-60,y-4,120,8,new Color(0,0,0,.32f));
            Block(x-43,y-6,86,12,new Color(0,0,0,.24f));
            GUI.color = Raid.Flash > 0 ? new Color(1,.8f,.74f) : Color.white;
            GUI.DrawTextureWithTexCoords(new Rect(x-160,y-180,320,192), eraser,
                new Rect(frame/8f, (5-row)/6f, 1/8f, 1/6f));
            GUI.color = Color.white;
            if (!Raid.Exposed) return;
            // Mirror the real flank condition and show the player which side is empty.
            bool left = false, right = false;
            foreach (var p in Raid.Team)
                if (p.Hp > 0 && p.InRange)
                {
                    left |= p.X < x;
                    right |= p.X > x;
                }
            for (int side=-1;side<=1;side+=2)
            {
                Color tint = (side < 0 ? left : right) ? green : gold;
                for (int n=0;n<4;n++)
                    Block(x + side * (31 + n*3) - 2, y+33-n*2, 4, 4+n*4, tint);
            }
            if (left && right)
            {
                Block(x-25,y+24,50,23,ink);
                Caption(x-25,y+20,50,"夹击",green,14);
            }
        }

        void Ground()
        {
            if (tower) GUI.DrawTexture(new Rect(0,52,900,317), tower);
            bool strike = Raid.Time >= BellRaid.BeamPeriod && Raid.Time % BellRaid.BeamPeriod < 18;
            if (Raid.BeamIn <= BellRaid.Warning || strike)
            {
                int top = Raid.Lane - BellRaid.HalfWidth;
                Block(0,top,900,67,new Color(1,.12f,.3f,strike ? .62f : .25f));
                Block(0,top,900,3,red);
                Block(0,top+64,900,3,red);
                int extent = strike ? 450 : (BellRaid.Warning - Raid.BeamIn) * 450 / BellRaid.Warning;
                Block(0, Raid.Lane-2, extent, 4, Color.white);
                Block(900-extent, Raid.Lane-2, extent, 4, Color.white);
            }
            if (Raid.Exposed)
            {
                Frame(318,213,265,105,gold);
                Block(318,265,265,2,new Color(1,.8f,.35f,.45f));
            }
            else for (int i = 0; i < 2; i++)
            {
                int x = Raid.PadX(i), y = Raid.PadY(i);
                bool lit = Raid.Lit(i);
                Color tint = lit ? green : gold;
                Block(x-50, y-28, 101,57, new Color(tint.r,tint.g,tint.b,.24f));
                Frame(x-50, y-28, 101,57,tint);
                Block(x-50, y+29, 101,6, ink);
                Block(x-50, y+29, 101*Raid.Hold/BellRaid.Charge,6, green);
                if (!lit)
                {
                    Block(x-29,y-14,58,28,ink);
                    Caption(x-29,y-15,58,i == 0 ? "西钟" : "东钟", gold);
                }
            }
        }

        void Fighter(int index)
        {
            var p = Raid.Team[index];
            int x = p.X, y = p.Y;
            Color c = index == 0 ? cyan : gold;
            Block(x-23,y-3,46,6,new Color(0,0,0,.47f));
            Block(x-13,y,26,3,c);
            if (p.Hp == 0)
            {
                Block(x-47,y-36,94,34,ink);
                Caption(x-47,y-36,94,"救援",green,15);
                Block(x-47,y-7,94*p.Rescue/BellRaid.Revive,5,green);
                return;
            }
            if (p.Airborne)
                y -= Mathf.RoundToInt(45 * Mathf.Sin(Mathf.PI * (BellRaid.LeapWait - p.Leap) / BellRaid.LeapTime));
            bool smash = p.Smash > BellRaid.HeavyWait - BellRaid.HeavyTime;
            int row = p.Swing == 0 ? 0 : smash ? 2 : 1;
            int col = p.Swing == 0 ? ((p.Input & 15) == 0 ? 2 : (Raid.Time/7)%8) :
                7-(p.Swing-1)*8/(smash ? BellRaid.HeavyTime : BellRaid.SlashTime);
            Actor(x,y,row,col,x>BellRaid.X,p.Hurt > 0 ? red : index == 0 ? Color.white : new Color(1,.87f,.62f));
            if (p.Guarding) Frame(x-25,y-63,50,64,cyan);
            Block(x-25,y-85,50,23,ink);
            Caption(x-25,y-88,50,index == Me ? "你" : index == 0 ? "房主" : "队友",c,14);
        }

        void Bars()
        {
            for (int i = 0; i < 2; i++)
            {
                var p = Raid.Team[i];
                int x = i == 0 ? 10 : 690;
                Color c = i == 0 ? cyan : gold;
                Caption(x,5,200,(i == Me ? "你  ·  " : "队友  ·  ") + p.Hp + " / 100", c,18);
                Block(x,36,200,7,new Color(.25f,.23f,.32f));
                Block(x,36,p.Hp*2,7,c);
            }
            Caption(214,5,472,"抹平者   " + Raid.Hp + " / " + BellRaid.Core + "      剩余 " + Seconds(BellRaid.MaxTime-Raid.Time) + " 秒",Color.white,19);
            Block(240,36,420,7,new Color(.25f,.23f,.32f));
            Block(240,36,420*Raid.Hp/BellRaid.Core,7,Raid.Exposed ? red : gold);
            bool fallen = Raid.Team[0].Hp == 0 || Raid.Team[1].Hp == 0;
            string task = fallen ? "靠近倒下的队友，持续救援 1 秒" : Raid.Exposed ?
                "进金框夹击！按住 " + K(BasicAttack) + " 连斩，" + K(Break) + " 破势" : "一人一座钟台，分站金框 1 秒破盾";
            Block(146,54,608,31,new Color(.05f,.06f,.15f,.86f));
            Caption(146,55,608,task + "    ·    " + Seconds(Raid.Timer) + " 秒",gold,18);
            var mine = Raid.Team[Me];
            string jump = K(Jump)+" 跳跃"+Wait(mine.Leap), heavy = K(Break)+" 破势"+Wait(mine.Smash);
            Caption(6,374,748,K(MoveLeft) + K(MoveRight) + K(MoveUp) + K(MoveDown) + " 移动     " + K(BasicAttack) + " 连斩     " + heavy + "     " + jump + "     " + K(Guard) + " 格挡",Color.white,17);
            Caption(6,408,748,Raid.BeamIn <= BellRaid.Warning ? "红线即将合拢！离开红带、起跳或按住格挡" :
                "红带锁定脚下横排    ·    双钟已响 " + Raid.Pairs + " 次", Raid.BeamIn <= BellRaid.Warning ? red : cyan);
        }

        static int Seconds(int ticks) => (ticks+BellRaid.Hz-1)/BellRaid.Hz;
        static string Wait(int ticks) => ticks > 0 ? " " + Seconds(ticks) + "秒" : "";

        void Result()
        {
            Block(0,0,900,450,new Color(.05f,.05f,.13f,.76f));
            Block(170,82,560,284,ink);
            Frame(170,82,560,284,gold);
            Caption(176,105,548,Raid.Hp == 0 ? "双钟回响  ·  抹平者已击破" : Raid.Time >= BellRaid.MaxTime ? "钟声散尽  ·  时间耗尽" : "双剑倒下  ·  挑战失败",gold,24);
            Caption(176,146,548,"本次练习   " + Seconds(Raid.Time) + " 秒      合作破盾 " + Raid.Pairs + " 次",Color.white);
            for (int i = 0; i < 2; i++)
            {
                var p = Raid.Team[i];
                Caption(176,182+i*31,548,(i == Me ? "你" : "队友") + "      伤害 " + p.Damage + "      救援 " + p.Saves + " 次", i == 0 ? cyan : gold);
            }
            bool voted = (Raid.Votes & (1 << Me)) != 0;
            if (voted) Caption(195,268,240,"等待队友同意重试…",green);
            else if (UiCaption.Button(new Rect(195,256,240,50),"再战一次    " + K(Retry),button)) link.Retry();
            if (UiCaption.Button(new Rect(463,256,240,50),"返回大厅",button)) ExitRequested = true;
            Caption(176,320,548,Raid.Votes != 0 && !voted ? "队友邀请你再战一次" : "练习不消耗材料，不结算奖励",cyan,16);
        }

        internal void Draw(Rect area)
        {
            if (text == null)
            {
                text = new GUIStyle(GUI.skin.label) { font = font, alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip };
                button = new GUIStyle(GUI.skin.button) { font = font, fontSize = 18, wordWrap = false,
                    contentOffset = new Vector2(0, -TownFrames.ButtonTextLift(18)) };
            }
            var old = GUI.color;
            try
            {
                Block(0,0,900,450,ink);
                Ground();
                Keeper();
                int far = Raid.Team[0].Y <= Raid.Team[1].Y ? 0 : 1;
                Fighter(far);
                Fighter(1-far);
                Bars();
                if (link.Waiting) { Block(0,52,900,317,ink); Caption(0,199,900,"正在等待房主同步战场…",gold,22); }
                if (Raid.Over) Result();
                else if (UiCaption.Button(new Rect(760,384,128,48),"返回大厅",button)) ExitRequested = true;
            }
            finally { GUI.color = old; }
        }
    }
}
