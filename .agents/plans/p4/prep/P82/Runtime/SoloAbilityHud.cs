namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void SoloDoor(bool summit, string name, string note)
        {
            var rows = SoloAbility.Preview(game, summit);
            Panel(276,70,728,444);
            Label(315,87,658,name,title);
            Label(315,137,658,note,body,78);
            string guide = !summit ? "沿用已装招式 · 进入后锁定，重试保留原槽" : game.Summoner ?
                "三契与护阵可用 · 额外手令停用，回镇保留装配" : "基础招式可用 · 留痕开核后可用挑星与远岫";
            Label(315,221,658,guide,small,35);
            for (int i = 0; i < rows.Length; i++)
                Label(315,264+41*i,658,rows[i].Caption(Key(Campaign.Slots[i])),
                    rows[i].Use == SoloUse.Disabled ? small : body,39);
        }

        void SoloTrialBar(int y)
        {
            var rows = SoloAbility.Trial(game);
            Panel(22,y,1236,34);
            for (int i = 0; i < rows.Length; i++)
                Label(40+406*i,y+2,400,rows[i].Caption(Key(Campaign.Slots[i])),small,32);
        }

        string EchoSlot(int i) => SoloAbility.Echo(game,i).Caption(Key(Campaign.Slots[i]));
    }
}
