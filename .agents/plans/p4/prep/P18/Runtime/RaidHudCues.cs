using System;

namespace DnfPixel.Expedition
{
    public static partial class RaidHud
    {
        sealed partial class Painter
        {
            string Attack => key.Attack + (me.Summoner ? " 手击" : " 普攻");
            string Interrupt => key.Break + (me.Summoner ? " 截令" : " 破势");
            string Defend => me.Summoner ? key.Interact+" 护阵" : key.Guard+" 回风守";
            string Side(float x) => x < me.X ? key.Left+" 向左" : key.Right+" 向右";
            string Line(float y) => y < me.Y ? key.Up+" 向上" : key.Down+" 向下";
            string Position(float x, float y, int wide, int deep)
            {
                if (Math.Abs(y-me.Y)>deep) return Line(y)+"换线";
                if (Math.Abs(x-me.X)>wide) return Side(x)+"靠近";
                return null;
            }

            string Advice()
            {
                if (f.Failure == "Defeated") return "红带锁线时按 "+key.Jump+" 起跳避开脉冲";
                if (Fold && mate!=null && Fallen!=null) return "靠近倒地的队友，按住 "+key.Interact+" 救援";
                if (Fold && mate!=null) return "换到"+PadName(me)+"，本人留印后守到双钟齐鸣";
                if (Fold) return "第一印记亮起后，到另一座钟按 "+Attack;
                if (f.Step==2) return Attack+" 回蓝到 "+Count(me.Cost)+"，对线按 "+Interrupt+" 打断";
                if (f.Step==5) return "贴近中线，开核后连续按 "+Attack;
                return "等命中窗口开启，对准目标按两次 "+Attack;
            }

            string NextAction()
            {
                if (me.Down) return "倒地待援  ·  等队友靠近";
                if (Fallen != null) return Position(mate.X,mate.Y,66,40) ?? "按住 "+key.Interact+" 救援队友";
                if (Locked && f.PulseIn<=60)
                {
                    if (Math.Abs(me.Y-f.LaneY)>32) return "已在红带外  ·  等脉冲过去";
                    return Fold && me.Marked ? Defend+"  ·  守住钟台" : key.Jump+" 起跳  或  "+Defend;
                }
                if (Fold)
                {
                    if (me.Marked && me.Lit) return mate!=null && !mate.Marked ? "守住本人钟，等队友留印" : "守住钟台";
                    string move = Position(me.PadX,me.PadY,50,28);
                    if (move!=null) return move+"，站上"+PadName(me);
                    if (me.Airborne) return "落到"+PadName(me)+"钟台";
                    if ((me.PadX-me.X)*me.Facing<0) return Side(me.PadX)+"转身，面向钟心";
                    return !Open ? "站稳，等开窗" : Attack+"  ·  本人留印";
                }
                bool cut = f.Step==2 || (f.Step==5 && Locked);
                bool ready = me.Cooldown==0 && me.Mp>=me.Cost;
                string align = Position(f.TargetX,f.TargetY,cut && ready ? me.InterruptReach : me.BasicReach,32);
                if (align!=null) return align+"，面向目标";
                if ((f.TargetX-me.X)*me.Facing < 0) return Side(f.TargetX)+"转身";
                if (!Open) return "开窗后点按 "+Attack;
                if (cut && ready) return Interrupt+"  ·  打断脉冲";
                if (cut && me.Cooldown>0) return Interrupt+" 冷却 "+Time(me.Cooldown);
                if (cut) return Attack+" 回蓝至 "+Count(me.Cost);
                if (f.Step==5)
                {
                    if (me.Bond==100 && (me.FoxLife>0 || me.OwlLife>0 || me.StoneLife>0))
                        return "长按 "+key.Attack+" 0.3秒合击";
                    return (mate == null ? "对准核心" : f.Flank ? "夹击中" : "分站两侧")+"  ·  "+Attack;
                }
                return me.Summoner ? "本人点按 "+Attack+" 留印" : Attack+" 或 "+key.Chase+" 追斩";
            }

            void Instruction()
            {
                string timer = !Open ? Time(f.OpenTick-f.LocalTick)+"后开窗" : "命中窗口开启";
                if (f.PulseIn>0 && (Open || Locked)) timer = (Locked ? (f.LockedSeat == f.Seat ? "锁你 " : "锁队友 ") : "脉冲 ")+Time(f.PulseIn);
                string objective = Fold ? (mate==null ? "第"+(f.Marks+1)+"钟" : f.Step==3 ? "分站" : "换岗")+"  /  "+PadName(me) :
                    f.Step==2 ? "打断倒流" : f.Step==5 ? (f.ExtraTicks>0 ? "延时  +"+Time(f.ExtraTicks) : "击破核心") : "印记  "+f.Marks+" / 2";
                if (Fallen!=null) objective = "救援  "+Percent(Fallen.Rescue,f.RescueRequired);
                else if (Fold && mate!=null && f.Hold>0) objective = "双钟  "+Percent(f.Hold,f.HoldRequired);
                uint accent = Locked ? Red : Open ? Mint : Gold;
                if (Tall)
                {
                    Card(10,28,1174,122,accent);
                    Label(22,32,559,48,objective,Gold,31,true);
                    Label(596,32,570,48,timer,accent,30,true);
                    Label(22,89,1140,53,NextAction(),White,35,true);
                }
                else
                {
                    Card(79,104,1036,62,accent);
                    Label(88,110,260,46,objective,Gold,23,true);
                    Label(349,110,487,46,NextAction(),White,24,true);
                    Label(840,110,262,46,timer,accent,23,true);
                }
                int barY = Tall ? 80 : 151;
                if (Fallen != null) Bar(100,barY,Tall ? 383 : 235,6,Fallen.Rescue,f.RescueRequired,Mint);
                else if (Fold && mate!=null) Bar(100,barY,Tall ? 383 : 235,6,f.Hold,f.HoldRequired,Mint);
                if (Locked) Bar(Tall ? 691 : 860,barY,Tall ? 383 : 223,6,Charge,100,Red);
                string status = mate==null ? "单人" : f.Seat==0 ? "远征 · 房主" : "远征 · 客机";
                if (f.RttMs>=0 && f.Link==RaidHudLink.Online) status += " · "+f.RttMs+" ms";
                if (me.Summoner) status += "   共鸣 "+me.Bond+(me.OwlLife>0 ? "   鸮 "+((me.OwlLife+119)/120)+"秒" : "");
                if (HostPlaying) status = "队友断线  ·  重连剩余 "+((f.ReconnectMs+999)/1000)+" 秒";
                int statusY = Tall ? 158 : 169;
                Block(12,statusY,Tall ? 760 : 385,Tall ? 48 : 36,Ink);
                Label(17,statusY,Tall ? 750 : 375,Tall ? 48 : 36,status,HostPlaying ? Red : Cyan,Tall ? 28 : 19);
                string feedback = Fold && f.ExtraTicks>0 ? "救援宽限 +"+Time(f.ExtraTicks) : me.Feedback;
                if (!string.IsNullOrEmpty(feedback))
                {
                    Block(Tall ? 784 : 927,statusY,Tall ? 397 : 254,Tall ? 48 : 36,Ink);
                    Label(Tall ? 787 : 930,statusY,Tall ? 391 : 248,Tall ? 48 : 36,feedback,Gold,Tall ? 28 : 20,true);
                }
            }

            static string Percent(int value,int total) => (total>0 ? (int)(value*100L/total) : 0)+"%";
        }
    }
}
