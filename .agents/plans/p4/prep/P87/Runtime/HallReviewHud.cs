using System;
using System.Collections.Generic;
using DnfPixel.MirrorHall;
using DnfPixel.MirrorTrace;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        internal sealed partial class MirrorPairPanel
        {
            internal void Observe(MirrorView view) => screen.Review.Pair(view);
            internal bool ReviewStep(Func<DnfPixel.Input.InputActionId,bool> down,float seconds) => screen.Review.Step(down,seconds);
            internal bool DrawReview(WornAppearance first,WornAppearance second) => screen.DrawReview(first,second);
        }

        sealed partial class MirrorVisit
        {
            internal readonly HallReview Review;

            static string EventName(MirrorEvent e) => (e.Seat<0 ? "" : $"{e.Seat+1}席 ") + (e.Cue switch {
                MirrorCue.Sample=>"留印", MirrorCue.Lock=>"锁向", MirrorCue.Warning=>"预警",
                MirrorCue.Turn=>"拨镜", MirrorCue.Ray=>"射线", MirrorCue.Reflect=>"折返",
                MirrorCue.Break=>"破屏", MirrorCue.Hit=>"命中 −1", MirrorCue.Miss=>"失手",
                MirrorCue.Hurt=>"受伤 −1", MirrorCue.Clear=>"过关", MirrorCue.Defeat=>"败退", _=>"重练" });

            static string Actions(int bits)
            {
                if (bits<0) return "输入未收录";
                var i=MirrorPair.Decode(bits);
                return bits==0 ? "无输入" : (i.MoveX<0?"←":i.MoveX>0?"→":"")+
                    (i.MoveY<0?"↑":i.MoveY>0?"↓":"")+(i.Interact?" 拨镜":"")+(i.Attack?" 普攻":"");
            }

            internal bool DrawReview(WornAppearance first,WornAppearance second)
            {
                if (!Review.Visible) return false;
                var panel=Review.Panel;
                int seat=panel.Track.Seat;
                var f=Review.Current.Frame;
                var p=f.Pawn(seat);
                Room(f);
                void Actor(int index)
                {
                    var player=f.Pawn(index);
                    if (player.Hp==0) return;
                    var worn=index==0?first:second;
                    if (string.IsNullOrEmpty(worn.Hand.Class))
                        Box(player.X-5,player.Y-16,10,16,index==0?Jade:Gold);
                    else Player(f,index,worn,Review.Frame(index).Walking,Review.Hurt(index),Review.Paired);
                    if (seat==index) Box(player.X-11,player.Y+3,22,2,Gold);
                }
                int behind=f.First.Y<=f.Second.Y?0:1;
                if (!Review.Paired) Actor(0); else { Actor(behind); Actor(1-behind); }
                hud.Panel(16,12,1248,163);
                string gap=Review.Missing>0?$"  缺 {Review.Missing} 拍":"";
                hud.Label(38,14,770,$"演武回看    {seat+1} 席    第 {f.Tick} / {Review.LastTick} 拍    {f.Tick/120f:0.000} 秒"+gap);
                if (Review.Paired && hud.Button(820,21,193,hud.Key(Jump)+"  换席")) Review.Switch();
                if (hud.Button(1034,21,202,hud.Key(Pause)+"  返回")) { Review.Close(); return true; }
                string state=(f.ActiveMask & ~f.LeavingMask & (1<<seat))==0 ? "已离队" :
                    $"体力 {p.Hp}/3    脚点 ({p.X}, {p.Y})    "+(panel.CanMove?"可移动":"暂不可动");
                hud.Label(38,52,780,state+"    输入："+Actions(Review.Current.Bits(seat)),hud.small,35);
                hud.Label(38,86,1194,panel.MirrorLine()+$"    摹影匠 {f.BossHp}/{f.BossMaxHp}",hud.small,35);
                var names=new List<string>();
                foreach (var e in f.Events) names.Add(EventName(e));
                if (panel.Frame.EventCount>0)
                    foreach (var e in Review.Events())
                        if (e.Kind=="accept" || e.Kind=="free") names.Add(e.Kind=="accept"?"普攻受理":"可再行动");
                hud.Label(38,122,1194,names.Count==0?"本拍无新事件":string.Join("  ·  ",names),hud.body,38);
                hud.Panel(16,573,1248,138);
                float X(int n) => 46f+(n-1)*1186f/Math.Max(1,panel.Count-1);
                Box(23,296,594,1,Jade);
                foreach (int t in panel.Markers) Box((int)(X(t)/2),294,1,5,Gold);
                Box((int)(X(panel.Tick)/2),292,2,9,Color.white);
                if (panel.Count>1) panel.Seek(Mathf.RoundToInt(GUI.HorizontalSlider(new Rect(41,605,1198,19),panel.Tick,1,panel.Count)));
                if (hud.Button(30,638,143,hud.Key(Chase)+" 前事件")) panel.Jump(false);
                if (hud.Button(181,638,141,hud.Key(MoveUp)+" 退120")) panel.Seek(panel.Tick-120);
                if (hud.Button(330,638,133,hud.Key(MoveLeft)+" 上拍")) panel.Seek(panel.Tick-1);
                if (hud.Button(471,638,155,hud.Key(Interact)+(panel.Playing?"  暂停":"  播放"),true)) panel.Toggle();
                if (hud.Button(634,638,159,hud.Key(Guard)+(panel.Slow?"  ¼ 倍":"  原速"))) panel.ChangeSpeed();
                if (hud.Button(801,638,133,hud.Key(MoveRight)+" 下拍")) panel.Seek(panel.Tick+1);
                if (hud.Button(942,638,141,hud.Key(MoveDown)+" 进120")) panel.Seek(panel.Tick+120);
                if (hud.Button(1091,638,158,hud.Key(Break)+" 后事件")) panel.Jump(true);
                return true;
            }
        }
    }
}
