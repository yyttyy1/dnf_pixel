using System;
using System.Collections.Generic;
using DnfPixel.MirrorHall;

namespace DnfPixel.MirrorTrace
{
    public enum ReviewCue { Open, Seek, Play, Pause, Close }

    public sealed class ReviewPanel
    {
        public readonly ReviewTrack Track;
        public event Action<ReviewCue> Cue;
        public int Tick { get; private set; }
        public bool Visible { get; private set; }
        public bool Playing { get; private set; }
        public bool Slow { get; private set; }
        public int Count => Track.Frames.Count;
        public TraceFrame Frame => Tick == 0 ? default : Track.Frames[Tick - 1];
        public bool CanMove => Frame.CanMove && (!Track.Mirrors.TryGetValue(Tick, out var m) ||
            (!m.Ended && m.Pawn(Track.Seat).CanMove));
        public int Page { get; private set; }
        public const int Rows = 4;
        public int Pages => Math.Max(1, (Frame.EventCount + Rows - 1) / Rows);
        double fraction;
        readonly SortedSet<int> markers = new SortedSet<int>();
        public IEnumerable<int> Markers => markers;

        public ReviewPanel(ReviewTrack track)
        {
            Track = track ?? throw new ArgumentNullException(nameof(track));
            foreach (var e in track.Events) markers.Add(e.Tick);
            foreach (var kv in track.Mirrors) if (kv.Value.Events.Count > 0) markers.Add(kv.Key);
        }

        public void Open()
        {
            if (Visible || Count == 0) return;
            Visible = true; Tick = 1; Page = 0; fraction = 0;
            Cue?.Invoke(ReviewCue.Open);
        }

        public void Close()
        {
            if (!Visible) return;
            Visible = Playing = false;
            Cue?.Invoke(ReviewCue.Close);
        }

        public void Seek(int tick)
        {
            if (!Visible) return;
            int next = Math.Clamp(tick, 1, Count);
            if (next == Tick) return;
            Playing = false; fraction = 0; Tick = next; Page = 0;
            Cue?.Invoke(ReviewCue.Seek);
        }

        public void More() => Page = (Page + 1) % Pages;
        public void ChangeSpeed() => Slow = !Slow;

        public void Jump(bool forward)
        {
            if (!Visible) return;
            if (forward)
            {
                if (Tick < Count) foreach (int n in markers.GetViewBetween(Tick + 1, Count)) { Seek(n); return; }
                Seek(Count);
            }
            else
            {
                if (Tick > 1) foreach (int n in markers.GetViewBetween(1, Tick - 1).Reverse()) { Seek(n); return; }
                Seek(1);
            }
        }

        public void Toggle()
        {
            if (!Visible) return;
            Playing = !Playing;
            if (Playing && Tick == Count) { Tick = 1; Page = 0; fraction = 0; }
            Cue?.Invoke(Playing ? ReviewCue.Play : ReviewCue.Pause);
        }

        public void Advance(double seconds)
        {
            if (!Playing || !(seconds > 0) || double.IsInfinity(seconds)) return;
            fraction += Math.Min(seconds * (Slow ? 30 : 120), Count);
            int delta = (int)fraction;
            fraction -= delta;
            if (delta > 0) Page = 0;
            Tick = Math.Min(Count, Tick + delta);
            if (Tick == Count) Playing = false;
        }

        static string Name(string id) => id switch {
            "swordsman_basic_attack" => "普通攻击", "swordsman_chase" => "追斩", "swordsman_break" => "破势",
            "swordsman_guard" => "回风守", "swordsman_whirlwind" => "旋风", "swordsman_parry" => "招架",
            "swordsman_skyfall" => "天落", "swordsman_edge_storm" => "刃风", "swordsman_star_lift" => "挑星",
            "swordsman_far_arc" => "远岫", "summoner_basic" => "手击", "summoner_ember" => "火狐",
            "summoner_mist" => "铃鸮", "summoner_stone" => "矿甲犰", "summoner_ward" => "护阵",
            "summoner_rally" => "共鸣合击", "summoner_wind" => "风跃", "summoner_blink" => "瞬移",
            "summoner_jump" => "跳跃", "summoner_drive" => "齐驱", "summoner_recall" => "回哨",
            "summoner_feather" => "落羽", "summoner_shelter" => "镇场", "summoner_return_arc" => "折返令",
            "summoner_step_wall" => "踏垒令", _ => id
        };

        public static string Describe(TraceEvent e)
        {
            string actor = e.Actor == "pet" ? $"伙伴 {e.Pet}" : e.Actor == "command" ? "手令" : "主人";
            string verb = e.Kind switch {
                "accept" => "受理", "hit" => $"命中 {e.Target}  −{e.Amount:0.#}", "cancel" => "取消",
                "expire" => "失效", "block" => "拦截", "swing" => "出击", "segment" => "进入",
                "lock" => $"锁点 ({e.X:0}, {e.Y:0})", "free" => "招式可走", _ => e.Kind
            };
            string phase = e.Phase switch {
                "out" => "去程", "back" => "回程", "step" => "踏垒", "timeout" => "伙伴到期",
                "hurt" => "受击", "focus" => "失焦", "miss" => "落空", "recall" => "回哨",
                "chain" => "衔接", "end" => "收招", _ => e.Segment
            };
            string key = e.Command == 0 ? $"动作 {e.Action}" : $"令 {e.Command}";
            if (e.Attack > 0) key += $" / 击 {e.Attack}";
            return $"{actor} · {Name(e.Skill)}   {key}   {phase}   {verb}";
        }

        public string MirrorLine()
        {
            if (!Track.Mirrors.TryGetValue(Tick, out var m)) return "";
            var pawn = m.Pawn(Track.Seat);
            string state = m.Phase switch {
                MirrorPhase.Mark => m.Locked ? "锁向" : "留位", MirrorPhase.Reflect => "折返",
                MirrorPhase.Break => $"破屏余 {m.BreakTicks} 拍", MirrorPhase.Cleared => "完成", _ => "失手"
            };
            string turn = m.Operator < 0 ? "未拨镜" : $"席 {m.Operator + 1} 在第 {m.LitTick} 拍拨镜";
            string pause = m.Ended || pawn.CanMove ? "" : $" · 场地限制余 {pawn.Recovery} 拍";
            return $"{state} · 印 ({m.MarkX}, {m.MarkY}) {(m.Direction < 0 ? "←" : "→")} · {turn}{pause}";
        }
    }
}
