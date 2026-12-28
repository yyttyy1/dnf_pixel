using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        const int FightIconCount = 10;
        Texture2D fightIconAtlas;

        void FIcon(int id, int x, int y, int size, bool dim = false)
        {
            if ((uint)id >= FightIconCount || size <= 0 || Event.current.type != EventType.Repaint) return;
            if (!fightIconAtlas) fightIconAtlas = CreateFightIcons();
            var uv = new Rect(id / (float)FightIconCount, dim ? 0f : .5f, 1f / FightIconCount, .5f);
            Color saved = GUI.color;
            GUI.color = Color.white;
            try { GUI.DrawTextureWithTexCoords(new Rect(x, y, size, size), fightIconAtlas, uv, true); }
            finally { GUI.color = saved; }
        }

        void DisposeFightIcons()
        {
            if (!fightIconAtlas) return;
            if (Application.isPlaying) Object.Destroy(fightIconAtlas);
            else Object.DestroyImmediate(fightIconAtlas);
            fightIconAtlas = null;
        }

        static Texture2D CreateFightIcons()
        {
            const int side = 16, width = side * FightIconCount;
            var ink = new Color32[128]; // '.' 留空，'#' 勾边。
            ink['#'] = new Color32(21, 19, 39, 255);
            ink['w'] = new Color32(255, 254, 224, 255);
            ink['i'] = new Color32(247, 255, 255, 255);
            ink['k'] = new Color32(59, 62, 103, 255);
            ink['m'] = new Color32(100, 105, 149, 255);
            ink['s'] = new Color32(158, 175, 228, 255);
            ink['p'] = new Color32(204, 234, 255, 255);
            ink['t'] = new Color32(31, 71, 105, 255);
            ink['u'] = new Color32(33, 118, 182, 255);
            ink['v'] = new Color32(49, 187, 236, 255);
            ink['x'] = new Color32(128, 247, 255, 255);
            ink['a'] = new Color32(112, 57, 63, 255);
            ink['b'] = new Color32(188, 100, 41, 255);
            ink['c'] = new Color32(252, 173, 62, 255);
            ink['d'] = new Color32(255, 225, 122, 255);
            ink['r'] = new Color32(144, 36, 66, 255);
            ink['e'] = new Color32(236, 65, 75, 255);
            ink['f'] = new Color32(255, 133, 67, 255);
            ink['n'] = new Color32(24, 80, 100, 255);
            ink['o'] = new Color32(22, 133, 123, 255);
            ink['g'] = new Color32(40, 217, 161, 255);
            ink['h'] = new Color32(171, 255, 186, 255);
            ink['2'] = new Color32(150, 72, 209, 255);
            ink['3'] = new Color32(204, 129, 255, 255);
            ink['4'] = new Color32(241, 189, 255, 255);
            ink['5'] = new Color32(149, 36, 100, 255);
            ink['6'] = new Color32(243, 72, 136, 255);
            ink['7'] = new Color32(255, 148, 185, 255);
            // 逐行从上到下；后三枚标识装配槽，槽内技能和按键可换。
            string[] art = {
                // 0 普攻 · 长剑
                "............###." +
                "....#......#pii#" +
                "...#d#....#iixp#" +
                "..#dwd#..#iixps#" +
                "...#c#..#iixpsm#" +
                "...##..#iixpsm#." +
                "..#w#.#iixpsm#.." +
                "..#dc#iixpsm#..." +
                "..#bwdixpsm#...." +
                "...#bdwssm#....." +
                "...#ka#dc#......" +
                "..#cmk#bwd#....." +
                ".#wca#.#bb#....." +
                "#wwb#...##......" +
                "#cb#............" +
                ".##.............",
                // 1 追斩 · 回弧
                "..........#####." +
                "........##uvxxx#" +
                "......##uvxiiiu#" +
                "....##uvxiiivt#." +
                "...#uvxiiivu##.." +
                "..#uvxiivu###v#." +
                ".#uvxiivt##ux#.." +
                ".#vxiivt#uvxv#.." +
                "#uxiiv##uxxuu#.." +
                "#uxiv##uxiu####." +
                "#vxvt#uxiv###vt#" +
                "#vxu##vxv##uv##." +
                "#xv#.#vu##vt#..." +
                "#xu#.#t#..##...." +
                "#v#...#........." +
                ".#..............",
                // 2 破势 · 裂岩
                "......#......#.." +
                "...#.#e#....#d#." +
                "..#f##ed#..#dc#." +
                "..#cf#ewd##cf#.." +
                ".###fwcwwcef#e#." +
                "#rekkdwwwwdre#.." +
                ".#pmk#dwde#kps#." +
                ".#ssmk#d##kmssm#" +
                ".#mksskc#ksmkmm#" +
                "..#mkmee#kmak##." +
                "..#rkrwdr#kr#..." +
                ".#eb#cfwe##be#.." +
                "..##dfe#we###e#." +
                "..#c#e##dc#..#.." +
                "...#.#..#f#....." +
                ".........#......",
                // 3 回风守 · 风盾
                ".......##......." +
                ".....##ww##....." +
                "..###ddwwdd###.." +
                ".#ddwcxhhpgcdd#." +
                ".#wcghggggoogc#." +
                ".#dhovtggtnnob#." +
                ".#dgttggggttob#." +
                ".#dgviwwwwhvob#." +
                ".#cgttghhgttob#." +
                "..#dgtghhgtnb#.." +
                "..#cgoohhonoa#.." +
                "...#cgoogonb#..." +
                "....#cdonbc#...." +
                ".....#cddb#....." +
                "......#ab#......" +
                ".......##.......",
                // 4 跳跃 · 翼靴
                ".........##....." +
                "........#ii#...." +
                ".......#ixxv#..." +
                "...#..#ix##vu#.." +
                "..#w#..######..." +
                "..#dw##cccdd#..." +
                ".##bwd#dwcba#..." +
                "#iiiic#smsmk#..." +
                ".#ixvu#msmkk#..." +
                "..#ixvusmmkpp#.." +
                "...#uvsmppipss#." +
                "....#mpppssssmk#" +
                "...#cbbmmmmbbb#." +
                "...#da#bbbbba#.." +
                "..#v####uu###..." +
                "...#....##......",
                // 5 借风印 · 升羽
                "........##......" +
                ".......#gg#..#.." +
                "......#ghhg##w#." +
                ".....#ghwwhg#g#." +
                "...##ghh##hhg#.." +
                "..#o##g####g#o#." +
                ".#gg###gggg##og#" +
                "#hh##ohhgggg#gg#" +
                "#whhogwhg##gg#h#" +
                ".#whoghh##og#hg#" +
                ".#ghogho#go#hgo#" +
                "..#ggho#og#hgo#." +
                "...#ho#og#hgo#.." +
                "..#hg#og#ggo#..." +
                ".#go#.#oo###...." +
                "..##...##.......",
                // 6 折霞三渡 · 三重锋
                "....#..........." +
                "...#7##........." +
                "...#w77###......" +
                "...##ww776###..." +
                "..#6##7www765#.." +
                "...#77#d777776#." +
                "...#w777#6655#.." +
                "...##ww776###..." +
                "..#6##7www765#.." +
                "...#77#d777776#." +
                "...#w777#6655#.." +
                "....#ww776###..." +
                ".....#7www765#.." +
                "......#d777776#." +
                ".......##6655#.." +
                ".........####...",
                // 7 符印一 · 破晓
                "......####......" +
                "...#.#dwwd#.#..." +
                "..#c##cwwc##c#.." +
                ".#cwdb#ww#bdwc#." +
                "..#cddcwwcddc#.." +
                ".##bcdwwwwdcb##." +
                "#cc##dwddwd##cc#" +
                "#dwwwdweewdwwwd#" +
                "#cdddweddewdcdc#" +
                "#bb##cweewc##bb#" +
                ".##ccbwwwwbcc##." +
                "..#bcdcwccdbb#.." +
                ".#bcbb#wd#bbcb#." +
                "..#b##cwc###b#.." +
                "...#.#cd#...#..." +
                "......##........",
                // 8 符印二 · 月轮
                "......#####....." +
                "....##23443#...." +
                "...#34443##3#..." +
                "..#3432###4#...." +
                ".#342##.#4w4#..." +
                ".#43#..#4wiw4#.." +
                "#34#..#34iw432#." +
                "#43#.#.#34w3##.." +
                "#43##4#.#34#...." +
                "#34#4w4#.###..#." +
                "#24##4#...#3##3#" +
                ".#34##....###43#" +
                ".#243#####3443#." +
                "..#2344444432#.." +
                "...##223332##..." +
                ".....######.....",
                // 9 符印三 · 雷契
                ".......###......" +
                "....###ixi#.#..." +
                "...#vx#xix##v#.." +
                "..#vx##ii###xv#." +
                ".#vx##iixxxxxu#." +
                "#xx##iixxxvu#uv#" +
                "#x##iiixvu###vx#" +
                "#v#viiiiiiiv##x#" +
                "#x####vxiiu##vx#" +
                "#vu##uviiu##vxu#" +
                ".#xxxviiv##vxu#." +
                ".#uvviiv##vxu#.." +
                "..#u#iv##uvu#..." +
                "...#xv##vu##...." +
                "..#v##..##......" +
                "...#............",
            };
            var pixels = new Color32[width * side * 2];
            for (int id = 0; id < art.Length; ++id)
            for (int y = 0; y < side; ++y)
            for (int x = 0; x < side; ++x)
            {
                Color32 c = ink[art[id][y * side + x]];
                if (c.a == 0) continue;
                // SetPixels32 从左下角开始，顶半区彩色、底半区冷灰。
                int at = (side - 1 - y) * width + id * side + x;
                pixels[at + width * side] = c;
                int value = (3 * c.r + 6 * c.g + c.b) / 20 + 9;
                pixels[at] = new Color32((byte)value, (byte)(value + 4), (byte)(value + 14), c.a);
            }
            var atlas = new Texture2D(width, side * 2, TextureFormat.RGBA32, false)
            {
                name = "FightIcons",
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp,
                hideFlags = HideFlags.HideAndDontSave
            };
            atlas.SetPixels32(pixels);
            atlas.Apply(false, true);
            return atlas;
        }
    }
}
