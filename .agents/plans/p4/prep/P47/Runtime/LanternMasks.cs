namespace DnfPixel.LanternWalk
{
    public sealed partial class LanternDuel
    {
        public const int FrameSize = 80, AnchorX = 40, AnchorY = 72, Columns = 8;
        public string Name => Puppet ? "灯罩傀" : "剪影狸";
        public string Hint => Phase switch {
            MaskPhase.Approach => Aid == LanternAid.SideLight ? "侧光照真身，迎面截下布袋" : "跟风标找真身，迎面截下布袋",
            MaskPhase.Grab => "袋口将合，打断偷火！",
            MaskPhase.Flee => Aid == LanternAid.SideLight ? "追上亮影，击中夺火！" : "沿风标追击，夺回灯芯！",
            MaskPhase.Pounce when Warning => "扑击锁向，离开警戒区",
            MaskPhase.Pounce => Sealed ? "灯芯已封，先击退剪影狸" : "灯芯安全，击退剪影狸",
            MaskPhase.Stun => "剪影狸失衡，追击！",
            MaskPhase.Arrive or MaskPhase.Lure => Sealed ? "靠近诱它举罩，绕后取回灯芯" : "靠近诱它抡空罩，等它露出破绽",
            MaskPhase.Raise or MaskPhase.Swing => "已锁向，绕到傀儡背后",
            MaskPhase.Open => Sealed ? "罩已掀开，攻击背侧取火！" : "空罩露隙，趁机攻击！",
            MaskPhase.Fallen => "引车重来，仍可守灯",
            _ => "灯火齐全，举灯返镇"
        };

        // Top-left row-major. The last four rows have parallel empty and burning frames.
        public int SpriteIndex
        {
            get
            {
                int shell = Sealed ? 4 : 0;
                return Phase switch {
                    MaskPhase.Approach => PhaseTick / 9 % 8,
                    MaskPhase.Grab => 8 + PhaseTick * 8 / GrabTicks,
                    MaskPhase.Flee => 16 + PhaseTick / 7 % 8,
                    MaskPhase.Pounce => locked ? 24 + PhaseTick * 4 / PounceTicks : PhaseTick / 9 % 8,
                    MaskPhase.Stun => 28 + PhaseTick * 4 / StunTicks,
                    MaskPhase.Arrive or MaskPhase.Lure => 32 + shell + PhaseTick / 14 % 4,
                    MaskPhase.Raise => 40 + shell + PhaseTick * 4 / RaiseTicks,
                    MaskPhase.Swing => 48 + shell + PhaseTick * 4 / SwingTicks,
                    MaskPhase.Open => 56 + shell + PhaseTick / 15 % 4,
                    MaskPhase.Finish => 59,
                    _ => Puppet ? 32 + shell : 0
                };
            }
        }
    }
}
