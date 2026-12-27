using System;

namespace DnfPixel.Expedition
{
    public static partial class RaidHud
    {
        sealed partial class Painter
        {
            string PadName(RaidHudMember p)
            {
                var cue = Adventure.CampaignTables.Cues[f.Step];
                return p.PadX == Math.Min(cue.TargetX, cue.FarX) ? "西钟" : "东钟";
            }
            string Role(RaidHudMember p) => p.Down ? "待援" : Fold ? PadName(p) + (p.Marked ? "已印" : p.Lit ? "到位" : "待站") :
                f.Step == 5 ? "攻核 " + Count(p.CoreDamage) : "节拍 " + p.Beats;

            void Vitals(int x, RaidHudMember p, bool local)
            {
                uint c = p.Down ? Red : local ? Cyan : Gold;
                if (Tall)
                {
                    x = local ? 10 : 603;
                    Card(x,-223,581,119,c);
                    Label(x+6,-217,282,46,(local ? "你  " : "队友  ")+p.Job,c,32,true);
                    Label(x+289,-217,282,46,Role(p),White,30);
                    Bar(x+14,-171,261,7,p.Hp,p.MaxHp,p.Down ? Red : Mint);
                    Bar(x+302,-171,261,7,p.Mp,p.MaxMp,Cyan);
                    Label(x+7,-160,281,43,"生命 "+Count(p.Hp),White,29);
                    Label(x+298,-160,271,43,"蓝量 "+Count(p.Mp),White,29);
                    return;
                }
                Card(x,8,298,92,c);
                Label(x+6,13,144,34,(local ? "你  " : "队友  ")+p.Job,c,22,true);
                Label(x+151,13,140,34,Role(p),White,19);
                Bar(x+14,50,127,7,p.Hp,p.MaxHp,p.Down ? Red : Mint);
                Bar(x+154,50,130,7,p.Mp,p.MaxMp,Cyan);
                Label(x+7,59,140,32,"生命 "+Count(p.Hp),White,19);
                Label(x+150,59,138,32,"蓝量 "+Count(p.Mp),White,19);
            }

            void Header()
            {
                Vitals(10,me,true);
                if (mate != null) Vitals(886,mate,false);
                else if (Tall)
                {
                    Card(603,-223,581,119,Gold);
                    Label(615,-210,557,46,"单人远征  ·  双钟院",Gold,32,true);
                    Label(615,-162,557,45,Fold ? "先后换位  ·  本人留印" : "节拍 "+me.Beats+"   打断 "+me.Interrupts,White,29);
                }
                else
                {
                    Card(886,8,298,92,Gold);
                    Label(891,16,288,35,"单人远征  ·  双钟院",Gold,22,true);
                    Label(891,53,288,33,Fold ? "先后换位  ·  本人留印" : "节拍 "+me.Beats+"   打断 "+me.Interrupts,White,20);
                }
                if (Tall)
                {
                    Card(10,-95,1174,116,Gold);
                    Label(17,-91,440,50,"抹平者  /  "+Stages[f.Step],Gold,34,true);
                    Label(464,-91,291,50,"核 "+Count(f.BossHp),White,31);
                    Label(757,-91,411,50,Live ? Time(f.LastTick-f.LocalTick) : "已结束",White,32,true);
                    Bar(20,-41,1154,6,f.BossHp,f.MaxBossHp,Gold);
                    for (int i=0;i<Stages.Length;i++)
                    {
                        int x = 23+i*192;
                        if (i==f.Step) Block(x,-31,185,45,Gold);
                        Label(x,-31,185,45,Stages[i],i==f.Step ? Ink : i<f.Step ? Mint : Dim,29,i==f.Step);
                    }
                    return;
                }
                Card(316,8,562,92,Gold);
                Label(321,13,222,36,"抹平者  /  "+Stages[f.Step],Gold,24,true);
                Label(545,13,157,36,"核 "+Count(f.BossHp),White,21);
                Label(706,13,164,36,Live ? Time(f.LastTick-f.LocalTick) : "已结束",Live && f.LastTick-f.LocalTick<=60 ? Red : White,22,true);
                Bar(329,49,536,6,f.BossHp,f.MaxBossHp,Gold);
                for (int i=0; i<Stages.Length; ++i)
                {
                    int x = 327+i*90;
                    if (i == f.Step) Block(x,60,86,31,Gold);
                    Label(x,59,86,32,Stages[i],i == f.Step ? Ink : i<f.Step ? Mint : Dim,19,i == f.Step);
                }
            }

            void Connection()
            {
                string message = f.Link == RaidHudLink.Closed ? "连接已结束  ·  返回大厅或本镇" :
                    f.Link == RaidHudLink.Release ? "已同步  ·  先松开所有按键，再重新操作" :
                    f.Link == RaidHudLink.Joining ? "等待房主同步战场" :
                    (f.IsHost ? "队友断线" : "与房主失联")+"  ·  重连剩余 "+((f.ReconnectMs+999)/1000)+" 秒";
                Card(211,103,772,59,Gold);
                Label(218,110,758,43,message,White,25,true);
            }

            void Hotbar()
            {
                // Even a pulse aimed at the closest legal foot (582 + 32) clears this strip.
                Card(10,618,1174,Tall ? 158 : 53,Bevel);
                string Life(int ticks) => ticks<=0 ? "" : " " + ((ticks+119)/120)+"秒";
                int slot = 0;
                void Slot(int x,int w,string label,string action,uint color)
                {
                    if (Tall)
                    {
                        x = 31+(slot%3)*384;
                        int y = 636+(slot++/3)*69;
                        Block(x,y,139,53,color);
                        Label(x,y,139,53,label,Ink,30,true);
                        Label(x+140,y,232,53,action,White,30);
                        return;
                    }
                    int wide = label.Length > 2 ? 75 : 42;
                    Block(x,627,wide,34,color);
                    Label(x,627,wide,34,label,Ink,19,true);
                    Label(x+wide+2,623,w-wide-4,42,action,White,20);
                }
                string cd = me.Cooldown > 0 ? Life(me.Cooldown) : "";
                if (Fallen != null)
                {
                    Label(26,623,1142,Tall?141:42,me.Down ? "你已倒下  ·  等队友靠近救援" : "靠近倒地标记，按住 "+key.Interact+" 救援  ·  进度中断会重置",White,Tall?31:23,true);
                    return;
                }
                Slot(27,187,key.Attack,me.Summoner ? "手击" : "普攻",Cyan);
                Slot(214,211,key.Chase,me.Summoner ? "火狐"+Life(me.FoxLife) : "追斩",Dim);
                Slot(425,221,key.Break,(me.Summoner ? "截令" : "破势")+cd,me.Cooldown>0 || me.Mp<me.Cost ? Dim : Gold);
                Slot(646,214,key.Guard,me.Summoner ? "矿甲犰"+Life(me.StoneLife) : "回风守",Dim);
                Slot(860,156,key.Jump,"跳跃",Dim);
                if (me.Summoner || mate!=null) Slot(1016,156,key.Interact,me.Summoner ? "护阵" : "救援",Mint);
            }

            void Results()
            {
                bool won = f.State == RaidHudOutcome.Cleared;
                string reason = f.Failure == "Defeated" ? "队伍倒下" : "阶段超时";
                Card(109,176,976,327,won ? Mint : Red);
                Label(124,188,946,46,won ? "双钟远征  /  抹平者已击破" : Stages[f.Step]+"  /  "+reason,won ? Mint : Red,29,true);
                Label(124,238,946,38,won ? "用时 "+Time(f.Elapsed)+"   ·   本场岗位贡献" : Advice(),White,23);
                const int start = 128, stride = 108;
                string[] titles = { "节拍", "打断", "换位", "救援", "格挡", "夹击", "攻核" };
                for (int i=0; i<titles.Length; ++i) Label(start+180+i*stride,289,stride,32,titles[i],Dim,21);
                for (int r=0; r<f.Seats.Length; ++r)
                {
                    var p = r==0 ? me : mate;
                    int y=324+r*45;
                    Block(start,y,936,41,Ink);
                    Label(start,y,180,41,(r==0 ? "你  " : "队友  ")+p.Job,r==0 ? Cyan : Gold,21,true);
                    float[] values = {p.Beats,p.Interrupts,p.Swaps,p.Saves,p.Blocks,p.Flanks,p.CoreDamage};
                    for (int i=0;i<values.Length;++i) Label(start+180+i*stride,y,stride,41,Count(values[i]),White,22);
                }
                if (Connected) Label(124,434,946,46,won ? "战斗已结束  ·  等待结算" : key.Retry+
                    (mate == null ? "   从起拍重试" : "   同意重试  ·  等待双方确认"),Gold,24,true);
            }
        }
    }
}
