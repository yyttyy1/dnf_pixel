using System;
using DnfPixel.Combat;
using DnfPixel.MistCrossing;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    internal sealed partial class WorldDriver
    {
        internal void WalkMist(float ms, int x, int y, Func<double,double,bool> move) => MoveWalker(ms,x,y,move);
    }

    internal sealed partial class TownCanvas
    {
        internal static Texture2D LoadMistAtlas() => Load("Mist/mist-atlas",1920,1080);
    }

    public sealed partial class M4Game
    {
        partial void RegisterMist() => world.Ferries.Register(FerryBoard.Mist, trip =>
            trip.MapId == FerryBoard.Mist && FerryBoard.CanBoard(trip,false,false) && !game.Pending ?
                new MistVisit(game,world,keys,DrawMist) : null);

        bool DrawMistStage()
        {
            if (!(world.Ferries.Visit is MistVisit visit) || !visit.Voyage.Fighting) return false;
            trial.SetActive(false); view.SetVisible(true);
            stage.orthographicSize = Mathf.Max(BattleSimulation.Height, BattleSimulation.Width / stage.aspect) / 64f;
            var room = visit.Rooms;
            view.SetBackdrop(battleMountain);
            if (room.Crew != null) view.Draw(room.Crew.Battle,room.Paused,Appearance);
            else view.DrawPilot(room.Pilot,room.Paused,Appearance);
            return true;
        }

        void DrawMist(MistVisit visit)
        {
            var v = visit.Voyage;
            var room = visit.Rooms;
            string signal = v.Signal == MistCrossing.Signal.ShortFlash ? "短闪" : "长照";
            string interact = Key(Interact), cancel = Key(Pause);
            void Dialog(string titleText,string note,string primary,string secondary = null)
            {
                Panel(261,202,758,308);
                Label(301,226,689,titleText,title);
                Label(301,282,680,note,body,94);
                if (Button(301,411,325,interact+"   "+primary,true)) visit.Click = true;
                if (secondary != null && Button(657,411,322,cancel+"   "+secondary)) visit.Back = true;
            }
            if (v.Fighting)
            {
                if (room.Crew != null) DrawCrew(room.Crew);
                else DrawPilotHud(room.Pilot);
                if (room.Paused) Dialog("暂歇一刻", "离开后引航信号会熄灭。下一趟可重新选择航路。", "结束并返埠", "继续战斗");
                return;
            }
            visit.Paint(canvas);
            if (v.Phase == MistPhase.Record)
            { Dialog("雾帆 · 待收录", "镇志尚未写入。请稍后再试，毋须重新挑战。", "重试收录"); return; }
            if (v.Phase == MistPhase.Complete)
            { Dialog("夜航归来", "「雾帆」已收入镇志，暮铃镇的渡口亮起了航灯。", "返回候钟埠"); return; }
            if (v.Phase == MistPhase.Retry)
            {
                Dialog("雾中失航", v.LampTested ? "引航信号「"+signal+"」仍在。可从船头重新挑战艄公。" :
                    "航路仍在。可以重新挑战，或返埠后另选一条。", "重试当前战斗", "返回候钟埠"); return;
            }
            if (v.Phase == MistPhase.Confirm)
            {
                switch (v.Prompt)
                {
                    case MistSite.Cable: Dialog("西侧缆桥 · 缆爪蟹", "引双钳锁住你，再回身打断绷索。胜后获得「短闪」。", "走缆桥", "再看看"); break;
                    case MistSite.Reed: Dialog("东侧苇滩 · 罩灯蛾", "点亮一盏灯，待飞蛾扑来时闪开。胜后获得「长照」。", "走苇滩", "再看看"); break;
                    case MistSite.Board: Dialog("北栈桥 · 逆桨艄公", signal+"已试亮。可用引航信号，也可避浪后绕背反击。", "登船挑战", "暂不上船"); break;
                    case MistSite.Quay: Dialog("返回候钟埠", "本趟航程结束，信号随船熄灭。下次可另选航路。", "免费返埠", "继续夜航"); break;
                }
                return;
            }
            // Leave the ferry's sail and both hand signals unobstructed in the centre.
            Panel(18,14,475,84);
            Label(34,17,422,"雾渡  /  夜航",body,34);
            Label(34,52,450,v.Route == Route.None ? "西行缆桥，东走苇滩。确认前可以换路。" :
                v.LampTested ? signal+"已试亮 · 继续向北登船" : "已获「"+signal+"」 · 沿栈桥向北，在帆灯下试亮",small,36);
            if (Button(1036,20,207,cancel+"  返埠")) visit.Back = true;
            string hint = v.Nearby() switch {
                MistSite.Cable => "查看缆桥", MistSite.Reed => "查看苇滩", MistSite.Board => "准备登船",
                MistSite.Lamp => "试灯 · "+signal, MistSite.Quay => "返回候钟埠", _ => null
            };
            if (hint != null)
            {
                int y = v.Y > 264 ? 361 : 628;
                Panel(431,y,418,74);
                if (Button(447,y+12,386,interact+"   "+hint,true)) visit.Click = true;
            }
        }
    }
}
