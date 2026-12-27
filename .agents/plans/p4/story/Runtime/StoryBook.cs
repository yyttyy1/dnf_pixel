using System.Collections.Generic;

namespace DnfPixel.Adventure
{
    // A projection of the committed profile, never a second quest or save cursor.
    internal sealed class StoryBook
    {
        internal readonly List<(int chapter, string art, string title, string text)> Pages =
            new List<(int, string, string, string)>(19);
        internal readonly int[] First = { -1, -1, -1, -1, -1, -1 };
        internal readonly int Lamps;
        internal readonly string Line;

        void Add(int chapter, string art, string title, string text)
        {
            if (First[chapter] < 0) First[chapter] = Pages.Count;
            Pages.Add((chapter, art, title, text));
        }

        internal StoryBook(ICollection<string> rewards, ICollection<string> flags, string landmark,
            bool rescued, bool ended)
        {
            bool Paid(string reward) => rewards.Contains(reward);
            bool Choice(string id) => flags.Contains("choice:" + id);
            bool Won(int n) => Paid("c" + n + "_c04_boss") && flags.Contains("clear:C" + n + "-04");
            bool lamp = rescued || Paid("c1_h01_lamplighter");
            bool shift = Paid("c2_h01_shift"), ferry = Paid("c3_h01_ferry"), star = Paid("c4_h01_star");
            Lamps = (lamp ? 1 : 0) + (shift ? 1 : 0) + (ferry ? 1 : 0) + (star ? 1 : 0);

            Add(0, "south", "红穗上的结", "青棠从剑穗上拆下一根红线，系在你的护腕上。\n“听说山那头的风会把名字吹掉。”她划了道门痕。\n“回来对一对。要是忘了名字，我就认这个结。”");
            Line = "青棠在南门等你的巡山消息。";
            if (Paid("c1_q01_patrol_report") || Won(1) || lamp || landmark == "bridge" || landmark == "clock")
            {
                Add(1, "roll", "空出来的一格", "巡山图挂上公告栏。庄伯蘸足了朱砂，没盖下去。\n“看，点灯人每天在这儿画一个圈。”最后一行空着。\n桂婆婆把一只梨塞进你手里，梨还带着炉边的热气。");
                Line = "点灯人的巡山记号断在旧塔前。";
            }
            if (landmark == "bridge")
                Add(1, "bridge", "木桥报时", "绳子用在了西桥。钟楼静着，踏板却一块块唱起来。\n你在哨塔侧路捡到半截焦黑的灯芯，塞进护腕。\n一下，两下。桥那头有比脚步更沉的声音。");
            else if (landmark == "clock")
                Add(1, "clock", "绳子另一头", "钟绳打了双结，西桥留在雾里。你推开钟楼旧门。\n铜壁里传来一声很轻的敲击。隔了好久，又一声。\n你没急着拉绳。门里还有人，你决定等个好时机。");
            else if (Paid("c1_q04_tower_briefing"))
                Add(1, "path", "最远的一条路", "没有借钟，也没有过桥。鞋底把旧山道走出了新色。\n你在第三道石阶停下，摸到一块沾着灯油的石头。\n松林深处传来冲撞声。风声盖不住墙里的回音。");
            if (Won(1))
            {
                Add(1, "gate", "守门人的耳朵", "守门人倒下时，头盔磕出一片扁铜。你以为是护甲，\n擦干净才见上头凿着两字：收工。铜片一直在响。\n严砧听了两下：“井底的人还在敲。得往矿上走。”");
                Line = "守门人倒下了，庄伯等你回报。";
            }
            if (lamp) Add(1, "pear", "梨核", "点灯人回来那晚，巷子里的灯一盏接一盏地亮。\n他吃完桂婆婆的梨，把籽拣出来，埋进灯柱旁的土。\n“等它结果，晚归的人就不必空着肚子走夜路了。”");

            if (!Paid("c1_q05_chapter_close")) return;
            Add(2, "ore", "空车", "严砧把扁铜钉在空矿车上，让你伏在车板上听。\n一阵风过，铜片响了七下。井口却只挂了六块工牌。\n“我认得最后那一锤。小徒弟手小，敲完总要补一下。”");
            Line = "矿井传来七响，井口只有六块牌。";
            if (Paid("c2_q03_switch"))
            {
                if (Choice("C2-A")) Add(2, "wind", "高坡风井", "上层风叶重新转动，空轨上滚来一只小手套。\n一针一线，破了又补。手腕处绣的也是一截红线。\n你举起手套，风一吹，它就像在招手。");
                else if (Choice("C2-B")) Add(2, "pump", "低轨泵房", "下轨泵轮咬住水流，一只小手套慢慢浮出水面。\n严砧的针脚歪歪扭扭。你认出他替小徒弟补的红线。\n水退尽了，湿漉漉的轨道上有两排新鲜的鞋印。");
            }
            if (Won(2))
            {
                Add(2, "hammer", "锤底的信", "铜轨督工松开巨锤。锤底粘着一叠薄薄的铜箔，\n每一张都压着同一句话：“当班无人，照常出车。”\n最后一张折成了一条小船。船肚里，白沙簌簌地落。");
                Line = "铜轨已通，严砧在等第一车铜。";
            }
            if (shift) Add(2, "shift", "第七班", "夜班灯亮了。小徒弟数着人，把最后一块牌挂上去。\n严砧把那七个人的名字刻在牌背，一刀比一刀深。\n收工铃响到第七下，有人没忍住，又补了一小下。");

            if (!Paid("c2_q05_close")) return;
            Add(3, "sand", "没唱完的歌", "铜船里的白沙，栖笛一眼认了出来。“我在那儿学的琴。”\n他把琴横在膝上，潮来四拍，潮去三拍。\n“最后一拍是船头靠岸。已经好些天没听见了。”");
            Line = "栖笛的渡船小调少了一拍。";
            if (Paid("c3_q03_gate"))
            {
                if (Choice("C3-A")) Add(3, "east", "东泄口", "东渠见底，上岸露出一线白沙。你拾起半枚船钉，\n按着栖笛教的节拍敲在闸柄上。水下有人应声。\n那一刻，朝山上倒流的水停了一停。");
                else if (Choice("C3-B")) Add(3, "west", "西泄口", "西渠露石，下岸的青苔间嵌着半枚船钉。\n你拿它往闸柄上轻敲三下。第四下从石头底下传来。\n你贴着干岸往上走，水声越来越像一张拉紧的弓。");
            }
            if (Won(3))
            {
                Add(3, "tide", "闸心的月亮", "逆潮司闸沉入水底。涛声平下来，你捞起一面刻盘。\n每条航线都被刮得一模一样，只有月影在细缝里动。\n你顺着它的方向望过去，远处的深庭有灯一闪。");
                Line = "刻盘指着月亮，带它回镇。";
            }
            if (ferry) Add(3, "ferry", "迟归渡口", "缆绳绷紧，夜航灯亮起来。船头轻轻碰了一下岸。\n栖笛突然把琴一搁，笑得直不起腰。\n“唱错好多年了。这最后一拍，比我想的还要轻。”");

            if (!Paid("c3_q05_close")) return;
            Add(4, "dial", "同一张脸", "璃灯把刻盘往井沿一搁，井里竟映出许多个你。\n他们同时拔剑，同时收手。每只手腕都空空的。\n“把红线攥紧。”她说，“镜子还没学会打那个结。”");
            Line = "井里的倒影，少了你腕上的结。";
            if (Paid("c4_q03_beam"))
            {
                if (Choice("C4-A")) Add(4, "dawn", "晨星台", "晨星的光从上廊一路穿过庭心。影子跟着你抬手，\n你忽然把红线往反方向一拧。它慢了半拍。\n你就从那半拍里钻了过去。");
                else if (Choice("C4-B")) Add(4, "dusk", "暮星台", "你俯身把星光送进水廊，倒影举起一模一样的剑。\n你却用指尖轻轻点了一下水。剑碎成几百片月光，\n脚下的缺口开了，足够一个人过去。");
            }
            if (Won(4))
            {
                Add(4, "keeper", "守晷人的刻刀", "守晷人的刻刀落地，刀背上密密麻麻全是小缺口。\n你把它放回日晷。影子从缺口穿过，拼出一扇山门。\n门后有个声音问：“每天等人回来，你们不累吗？”");
                Line = "晷影指向山门，带消息回镇。";
            }
            if (star) Add(4, "star", "无名星位", "井水静下来，最后一颗星浮到璃灯的指尖。\n她没有给它取名，只在星图旁画了一把小小的椅子。\n“留个座。谁回来得最晚，就让谁坐这儿。”");

            if (!Paid("c4_q05_close")) return;
            Add(5, "blank", "抹平者", "“抹掉名字，钟就不会迟，空船也不必靠岸。”\n门里传来的声音，和你一模一样。你摸了摸腕上的结。\n“我答应过一个人，回去和她交班。”");
            Line = "山门亮了，青棠在等你交班。";
            if (!ended) return;
            if (Lamps == 4)
            {
                Add(5, "chorus", "尾声 · 满座", "铜铃多响一下，桨声慢了一拍。梨树下的灯映进井里，\n星星挤成一桌。青棠把最后一张椅子踢到你面前。\n“这回认得你。”她说，“就数你回来得最晚。”");
                Line = "四盏灯都亮了，井边只缺你。";
            }
            else if (lamp)
            {
                Add(5, "lit", "尾声 · 灯下交班", "抹平者散去。你走过一街灯火，门上的刻痕还在。\n青棠把剑穗扎进头发，转身去买梨。你接过她的岗，\n把门再推开一点。山路上，说不定还有人正往回走。");
                Line = "青棠去买梨了，换你守一班。";
            }
            else
            {
                Add(5, "watch", "尾声 · 留门", "抹平者消失了。镇口那盏灯下，青棠认出了你的红线。\n“交班。”她打了个呵欠，递来一盏小油灯。\n你把灯挂得高了些。旧塔方向，还有一条巷子没亮。");
                Line = "夜岗轮到你了，旧塔还有微光。";
            }
        }
    }
}
