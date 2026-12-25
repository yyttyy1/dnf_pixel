namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        JournalBook journal;
        int journalChapter;

        void OpenJournal()
        {
            journal = game.ReadJournal();
            journalChapter = Math.Max(0, journal.Current);
            tab = 4;
        }

        void ShowJournal()
        {
            Panel(48,120,1180,82);
            if (Button(72,136,126,"返回")) { tab = page = 0; return; }
            Label(220,138,160,"冒险手记",title);
            for (int i = 0; i < journal.Chapters.Length; ++i)
            {
                int x = 395 + 204*i;
                string caption = "第" + "一二三四"[i] + "章";
                if (!journal.Chapters[i].Known) Label(x+14,139,175,caption + " · 未到达",small);
                else if (Button(x,136,190,caption + (i == journal.Current ? " · 当前" : ""),i == journalChapter))
                    journalChapter = i;
            }

            Panel(48,213,652,387);
            var chapter = journal.Chapters[journalChapter];
            Label(76,223,600,chapter.Summary,body);
            for (int i = 0; i < chapter.Rows.Count; ++i)
            {
                var row = chapter.Rows[i];
                int y = 269 + 36*i;
                Label(76,y,285,row.title,body,36);
                Label(368,y,310,row.state,row.todo ? small : body,36);
            }
            Label(76,489,600,chapter.Note,small,50);
            Label(76,539,600,chapter.Side,small,50);

            Panel(712,213,516,387);
            Label(737,223,463,"镇里现在能做的事",body);
            for (int i = 0; i < journal.Actions.Length; ++i)
            {
                bool marked = i == journal.Selected;
                Label(737,264 + 45*i,473,(marked ? "›   " : "") + journal.Actions[i],marked ? small : body,45);
            }
            Label(737,541,468,Key(Pause) + " 返回镇里，再选行动。翻阅不领取奖励。",small,52);
        }
    }
}
