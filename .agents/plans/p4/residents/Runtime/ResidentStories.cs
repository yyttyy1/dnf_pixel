using System.Collections.Generic;

namespace DnfPixel.Adventure
{
    internal enum ResidentStage { Waiting, Rumor, Open, Home }

    // Read-only conversations. The original quest, not choosing a reply, unlocks each coda.
    internal readonly struct ResidentThread
    {
        internal readonly ResidentStage Stage;
        internal readonly string Title, News, Question, Reply;

        internal ResidentThread(ResidentStage stage, string title, string news, string question, string reply)
        {
            Stage = stage; Title = title; News = news; Question = question; Reply = reply;
        }
    }

    internal static class ResidentStories
    {
        internal static readonly (string id, string name, string role, string place, int x, int y)[] People = {
            ("smith", "严砧", "铁匠", "北街 · 工坊炉前", 903, 220),
            ("bard", "栖笛", "吟游诗人", "铃庭 · 花砖东侧", 790, 465),
            ("granny", "桂婆婆", "杂货商", "南街 · 井边果摊", 600, 608),
            ("mage", "璃灯", "魔法师", "东街 · 钟楼树下", 1244, 327),
            ("mayor", "庄伯", "村长", "铃庭 · 公告栏旁", 603, 399),
            ("guard", "青棠", "剑士", "南街 · 镇门内侧", 756, 676)
        };

        internal static readonly string[] Chapters = { "山道", "矿井", "裂谷", "深庭", "试炼", "归乡" };
        internal static readonly string[] States = { "闲谈", "传闻", "可探访", "后日谈" };

        // Each row belongs to a single speaker; columns advance only after hand-in.
        internal static readonly string[,] Greetings = {
            { "站远点，火星认不得新面孔。要听铁唱歌么？", "这炉火饿了三天，就等矿车那一声响。", "头车铜到了。拿它打船钉，能经得起几回潮。", "送往深庭的镜框？我给每道角都倒了圆。", "我把锤子借你？算了，你那把剑已经有自己的声音了。", "今儿不打剑。小娃娃排着队来打风铃呢！" },
            { "借你一小节曲子。下山时，记得把尾音带回来。", "矿车过弯像拨弦，听久了，我也想去井下开场。", "潮来四拍，潮去三拍。总有一拍没回来。", "河上又能通船了。我托人带去一曲月下小调。", "山门前风声空了一拍。你接上，我伴奏。", "镇上的歌本多了一页。这一回，留给你起调。" },
            { "绿果酸，红果甜。爬山带哪样？两样都揣上！", "挎篮里放了条湿布。矿道灰重，捂口鼻用的。", "别嫌这盐渍果子皱。上了船才知道它的好。", "深庭的月亮能照见篮底么？我丢了一枚铜钱。", "你去山门吧，回来替我看一会儿摊。说定了。", "来，坐下。今日果子你管卖，我管吃。" },
            { "我的星灯从来不指北。它只指向想回家的人。", "井底也有星星，只是得先学会听。", "别踩碎浅滩上的月亮，我在量它离天有多远。", "月晷投下的影子会分岔。你想沿哪一条走？", "深庭照亮了山门。今夜，连影子都不肯先睡。", "新画的星图挂好了。你瞧，暮铃镇在正中央。" },
            { "把巡山见闻挂在公告栏上，再谈镇里的修缮。", "首章的朱印干透了。矿井来信，说缺一双好耳朵。", "铜轨重开，下一封信却湿透了，还沾着白沙。", "从水路运回的刻盘指向月相。镇志得添一卷了。", "山门钥匙交给你。去之前，先看看谁还在等消息。", "你回得正好。镇志最后一页，得由当事人念。" },
            { "第一次出门？先看对手脚底，再看他手里的家伙。", "听说井里要绕到盾后。别跟一块铁板较劲。", "浪头起时别抢招。去道场看看有没有新练习。", "镜里有两个我。笨的那个，是先动手的那个。", "轮到你守最后一段路。别忘了躲和跳。", "门我替你守过了。下次轮到你，我要去逛果摊。" }
        };

        internal static int Chapter(ICollection<string> rewards, bool ended)
        {
            if (ended) return 5;
            if (rewards.Contains("c4_q05_close")) return 4;
            if (rewards.Contains("c3_q05_close")) return 3;
            if (rewards.Contains("c2_q05_close")) return 2;
            return rewards.Contains("c1_q05_chapter_close") ? 1 : 0;
        }

        internal static ResidentThread Thread(int i, ICollection<string> rewards, string route, bool ended,
            bool rescued, bool available)
        {
            bool Paid(string id) => rewards.Contains(id);
            switch (i)
            {
                case 0:
                    if (Paid("c2_h01_shift")) return new ResidentThread(ResidentStage.Home, "第七班 · 铜牌",
                        "空着的那格挂上了新铜牌。今后夜班收工，我给他们留一炉热炭。", "铜牌背面刻了什么？", "七个人的名字。正面写的是班次，背面才是咱们要记住的。");
                    if (Paid("c2_q04_bell")) return new ResidentThread(available ? ResidentStage.Open : ResidentStage.Rumor, "缺了一格的班表",
                        available ? "第七盏灯还暗着。南门有去「第七班」的路，找回夜班的消息再来。" : "提升井复鸣了，班次牌上却缺了一格。", "数错了么？", "七下铃，六盏灯。我敲了半辈子铁，不会数错拍子。");
                    return new ResidentThread(ResidentStage.Waiting, "铁匠的节拍", "严砧停了锤，侧耳听远处的动静。", "等什么呢？", "等一声收工铃。井里的人都出来了，我这边才好落锁。");
                case 1:
                    if (Paid("c3_h01_ferry")) return new ResidentThread(ResidentStage.Home, "迟归渡口 · 终曲",
                        "夜航灯亮起时，船头有人用桨敲出了我缺的那一拍。", "唱给我听吧", "一桨来，一桨往，水上长灯影，岸上小儿郎。猜猜最后一拍？是靠岸的响。");
                    if (Paid("c3_q04_record")) return new ResidentThread(available ? ResidentStage.Open : ResidentStage.Rumor, "无灯的船号",
                        available ? "渡口重新开了。去南门找「迟归渡口」，听到桨声后回来和我对一拍。" : "潮盘归位，舟册上多了一条无灯船号。得先等水路重开。", "你认得那条船？", "小时候我拿第一支曲子换过它的船票。船家说，夜里听歌就不怕了。");
                    return new ResidentThread(ResidentStage.Waiting, "渡船小调", "栖笛给琴拧紧了最后一根弦。", "这是什么调？", "渡船上学的。曲子唱完才许靠岸，所以我每次都多唱一遍。");
                case 2:
                    if (rescued || Paid("c1_h01_lamplighter")) return new ResidentThread(ResidentStage.Home, "一篮灯火 · 团圆",
                        "点灯人回来了！你看，连我这小摊上的梨都映着一街的灯。", "他的那份还在吗？", "早吃光了。果核他拿去种了，说往后要让每盏灯旁都长一棵梨树。");
                    if (available) return new ResidentThread(ResidentStage.Open, "旧塔微光", "镇口亮了，深巷里却还是黑的。从南门回访旧塔，留心墙缝里的微光。", "石墙怎么开？", "我哪推得动石墙？倒是守门人发起怒来，一头能撞裂半座山。");
                    return new ResidentThread(ResidentStage.Waiting, "留着的梨", "篮底垫着一块手帕，上面放着一颗金黄的梨。", "这颗也卖吗？", "这颗留给点灯人。他走街串巷，总是最后一个回家。");
                case 3:
                    if (Paid("c4_h01_star")) return new ResidentThread(ResidentStage.Home, "无名星位 · 倒影",
                        "井面拼出了完整的星图。我拿灯去照，井里的我也举起了灯。", "那颗星叫什么？", "先不取名。给每个晚归的人，都留一个可以写下名字的地方。");
                    if (Paid("c4_q04_map")) return new ResidentThread(available ? ResidentStage.Open : ResidentStage.Rumor, "星图上的暗点",
                        available ? "连镜回廊还藏着一道倒影。南门可查「无名星位」，再来告诉我看见了什么。" : "门上三道刻痕，星图却少了一点。", "会藏在哪里？", "有些星只在倒影里出现。试试把目光从天上挪下来。");
                    return new ResidentThread(ResidentStage.Waiting, "井底观星", "璃灯在杖尖系了一只小水桶。", "要打水吗？", "要打一桶星。水面一晃，它们就全跑了。");
                case 4:
                    if (route == "bridge") return new ResidentThread(ResidentStage.Home, "镇志 · 桥已通",
                        "那根绳用在了西桥。孩子们给踏板编了号，你走过哨塔侧路时听听。", "钟楼呢？", "只够修一处。钟声歇着的日子里，就让脚步报时吧。");
                    if (route == "clock") return new ResidentThread(ResidentStage.Home, "镇志 · 钟复鸣",
                        "绳结系在了钟楼。西桥依旧断着，钟楼旧门却能通往守门人。", "何时敲钟？", "等守门人预警或出招时用交互键敲响。每场只能借这一次钟声。");
                    if (Paid("c1_q04_tower_briefing")) return new ResidentThread(ResidentStage.Home, "镇志 · 山间旧路",
                        "你走了普通山道。地图上这条弯弯的细线，终于有人重新描过了。", "您也走过？", "我年轻时跑过这条路，想着抄近道。结果，比走大路晚了整整半日。");
                    if (available) return new ResidentThread(ResidentStage.Open, "共用的一根绳", "修桥直通侧路，修钟可借钟声。绳只有一根，去地标确认前先想清楚。", "也可以不修吗？", "可以，走普通山道。南门能看路线，公告栏收你的勘察记录。");
                    return new ResidentThread(ResidentStage.Waiting, "镇志 · 第一笔", "庄伯把朱印递过来，指了指一张空白的巡山图。", "从哪儿下笔？", "从南门走第一步，把沿途发生的事记下来。公告栏就缺这样一张图。");
                default:
                    if (ended) return new ResidentThread(ResidentStage.Home, "守夜人的交班",
                        "抹平者没能抹掉这道刻痕。你出发那天，我在门柱上偷偷刻的。", "换我守一班吧", "行！剑留给你，红穗借我扎头发。今夜第一声晚安，就由你来说。");
                    if (Paid("c4_q05_close")) return new ResidentThread(ResidentStage.Open, "山门最后一班岗",
                        "试炼之路亮了。从南门去会会抹平者，打完记得回镇找我交班。", "还练什么？", "格挡、跳跃、收手。最要紧的是第三样，别把每个空当都填满。");
                    return new ResidentThread(ResidentStage.Waiting, "守夜人的红穗", "青棠把剑穗绕在腕上，留出一截垂在风里。", "怕剑脱手吗？", "看风向呢。等有一天山门大开，你能从这根红线看出路在哪儿。");
            }
        }
    }
}
