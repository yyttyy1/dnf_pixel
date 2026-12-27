using UnityEngine;

namespace DnfPixel.MirrorTrace
{
    // Draw inside the campaign's existing 640 × 360 logical canvas. No gameplay inputs or clock changes.
    public static class ReviewScreen
    {
        public static void Draw(ReviewPanel panel, Rect rect)
        {
            if (panel == null || panel.Count == 0) return;
            GUI.BeginGroup(rect);
            if (!panel.Visible)
            {
                if (GUI.Button(new Rect(16, 12, 122, 30), "战后回看")) panel.Open();
                GUI.EndGroup();
                return;
            }
            var prior = GUI.color;
            void Bar(float x, float y, float w, float h, Color tint)
            {
                GUI.color = tint;
                GUI.DrawTexture(new Rect(x, y, w, h), Texture2D.whiteTexture);
                GUI.color = prior;
            }
            Bar(0, 0, 640, 360, new Color(.065f, .093f, .14f, .98f));
            var frame = panel.Frame;
            GUI.Label(new Rect(20, 12, 502, 25),
                $"双影演武   /   席 {panel.Track.Seat + 1}     第 {frame.Tick} / {panel.Count} 拍      {frame.Tick / 120f:0.000} 秒");
            if (GUI.Button(new Rect(534, 10, 86, 26), "返回")) panel.Close();
            GUI.Label(new Rect(20, 43, 600, 24),
                $"主人   {(panel.CanMove ? "可移动" : "暂不可动")}     生命 {frame.Hp:0.#}     蓝量 {frame.Mp:0.#}     " +
                $"脚点 ({frame.X:0}, {frame.Y:0})    {frame.Segment} {(frame.Frozen ? "顿帧" : "")}");
            GUI.Label(new Rect(20, 68, 600, 23), panel.MirrorLine());
            var gold = new Color(1, .73f, .36f);
            float At(int tick) => 22 + (tick - 1) * 594f / Mathf.Max(1, panel.Count - 1);
            Bar(22, 103, 595, 3, new Color(.29f, .36f, .43f));
            foreach (int tick in panel.Markers) Bar(At(tick), 98, 2, 12, gold);
            Bar(At(panel.Tick) - 1, 94, 4, 20, Color.white);
            if (panel.Count > 1)
            {
                float value = GUI.HorizontalSlider(new Rect(17, 116, 605, 17), panel.Tick, 1, panel.Count);
                panel.Seek(Mathf.RoundToInt(value));
            }
            GUI.Label(new Rect(20, 135, 480, 22), frame.EventCount == 0 ? "本拍无新动作" : "来源与命中");
            if (panel.Pages > 1 && GUI.Button(new Rect(508, 133, 110, 23), $"换页 {panel.Page + 1}/{panel.Pages}")) panel.More();
            for (int row = 0; row < ReviewPanel.Rows; row++)
            {
                int offset = row + panel.Page * ReviewPanel.Rows;
                if (offset >= frame.EventCount) break;
                var e = panel.Track.Events[frame.FirstEvent + offset];
                int y = 165 + row * 29;
                Bar(20, y, 3, 19, e.Actor == "pet" ? new Color(.38f, .87f, .81f) : e.Actor == "command" ? gold : Color.white);
                GUI.Label(new Rect(31, y - 2, 587, 25), ReviewPanel.Describe(e));
            }
            if (GUI.Button(new Rect(20, 298, 94, 34), "上一事件")) panel.Jump(false);
            if (GUI.Button(new Rect(119, 298, 94, 34), "上一拍")) panel.Seek(panel.Tick - 1);
            if (GUI.Button(new Rect(218, 298, 94, 34), panel.Playing ? "暂停" : "播放")) panel.Toggle();
            if (GUI.Button(new Rect(317, 298, 94, 34), panel.Slow ? "¼ 倍速" : "正常速度")) panel.ChangeSpeed();
            if (GUI.Button(new Rect(416, 298, 94, 34), "下一拍")) panel.Seek(panel.Tick + 1);
            if (GUI.Button(new Rect(515, 298, 103, 34), "下一事件")) panel.Jump(true);
            GUI.EndGroup();
        }
    }
}
