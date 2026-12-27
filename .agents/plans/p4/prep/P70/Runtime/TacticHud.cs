namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        // Kept clear of the range top bar (ends at 177) and the post/arrow labels.
        void TacticHud()
        {
            var marks = game.Feedback.Recent;
            if (marks.Count == 0) return;
            Panel(937,184,321,10+marks.Count*31);
            for (int i=0; i<marks.Count; i++)
            {
                var m = marks[marks.Count-1-i];
                Label(949,189+i*31,303,m.Text,small,31);
            }
        }
    }
}
