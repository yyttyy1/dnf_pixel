using System.Collections.Generic;
using UnityEngine;

namespace DnfPixel.Adventure
{
    // Town menu enamel. Each row is a top-down 20 px scanline; dots are transparent.
    internal static class TownGlyphs
    {
        const int Size = 20;
        static readonly Dictionary<string, Texture2D> Cache = new Dictionary<string, Texture2D>();

        internal static Texture2D Get(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            if (Cache.TryGetValue(id, out var icon) && icon) return icon;
            string art = Design(id);
            if (art == null) return null;
            var pixels = new Color32[Size * Size];
            for (int y = 0; y < Size; ++y)
                for (int x = 0; x < Size; ++x)
                    pixels[(Size - y - 1) * Size + x] = Ink(art[y * Size + x]);
            icon = new Texture2D(Size, Size, TextureFormat.RGBA32, false)
            {
                name = "TownGlyph/" + id,
                filterMode = FilterMode.Point,
                wrapMode = TextureWrapMode.Clamp,
                hideFlags = HideFlags.HideAndDontSave
            };
            icon.SetPixels32(pixels);
            icon.Apply(false, true);
            Cache[id] = icon;
            return icon;
        }

        internal static void Dispose()
        {
            foreach (var texture in Cache.Values)
            {
                if (!texture) continue;
                if (Application.isPlaying) Object.Destroy(texture);
                else Object.DestroyImmediate(texture);
            }
            Cache.Clear();
        }

        static Color32 Ink(char c)
        {
            switch (c)
            {
                case 'K': return new Color32(33, 26, 44, 255);
                case 'a': return new Color32(80, 43, 50, 255);
                case 'b': return new Color32(141, 72, 49, 255);
                case 'c': return new Color32(206, 117, 53, 255);
                case 'd': return new Color32(254, 185, 82, 255);
                case 'e': return new Color32(255, 226, 146, 255);
                case 'f': return new Color32(255, 250, 209, 255);
                case 't': return new Color32(24, 49, 76, 255);
                case 'u': return new Color32(24, 85, 107, 255);
                case 'v': return new Color32(25, 138, 148, 255);
                case 'w': return new Color32(55, 196, 186, 255);
                case 'x': return new Color32(161, 255, 223, 255);
                case 'r': return new Color32(138, 33, 52, 255);
                case 's': return new Color32(233, 71, 61, 255);
                case 'y': return new Color32(255, 147, 97, 255);
                case 'i': return new Color32(68, 66, 101, 255);
                case 'j': return new Color32(123, 136, 174, 255);
                case 'h': return new Color32(187, 221, 239, 255);
                case 'l': return new Color32(247, 255, 255, 255);
                case 'm': return new Color32(232, 168, 105, 255);
                case 'n': return new Color32(246, 206, 138, 255);
                default: return new Color32(0, 0, 0, 0);
            }
        }

        static string Design(string id)
        {
            switch (id)
            {
                case "style":
                    return
                        ".........KK........." +
                        "........KedK........" +
                        ".......KefdcK......." +
                        ".....KKccddcbKK....." +
                        "....KeeeffeeedcK...." +
                        "....KvwwwwvvuutK...." +
                        "...KxwxvwwuvuvutK..." +
                        ".KKwwvwwvvuvuvuutKK." +
                        "KeuwvuwvuvvuvuvuutdK" +
                        "KdefffeeeeeeeeeeeddK" +
                        ".KcdcbdcdcbdcdcbdcK." +
                        "..KabbbbbbbbbbbbaK.." +
                        "...KedryyssrrrdcK..." +
                        "...KdcbeeeeddbcK...." +
                        "...KdcafnlanmacK...." +
                        "...KdcafnlanmacK...." +
                        "...KcbadddaccabK...." +
                        "..KdddcbbbbbbcdcK..." +
                        "..KbbbaaaaaaaabbK..." +
                        "...KKKKKKKKKKKKK....";
                case "run":
                    return
                        "...................." +
                        "...........KKKKK...." +
                        ".........KKffeedK..." +
                        "........KeffdddcK..." +
                        ".......KddddcbaaK..." +
                        ".KKKKKKKaccbvvutK..." +
                        "KllhhhhhtuvvwwuK...." +
                        ".KhlhlhhhtvwwutK...." +
                        "..KjjlllhuvwvutK...." +
                        "..KlhhhhtdedduK....." +
                        "...KjjjtdfxwdbK....." +
                        "....KhtuvdddcuK....." +
                        ".....KtwwwvuvutKKK.." +
                        "....KtxwwvuuvutuucK." +
                        "....KdvvuvvwwvvwvedK" +
                        "...KdeddcuvvvuuuddcK" +
                        "...KabccdeeeeedccbaK" +
                        "....KKaaabbbbbbaKKK." +
                        "......KKKKKKKKKK...." +
                        "....................";
                case "walk":
                    return
                        "...KKKKKKKKKK......." +
                        "..KffeeeeedddK......" +
                        "..KeddddddcccK......" +
                        "..KcccbbbbbbaK......" +
                        "...KdysssrraK......." +
                        "...KcysssbbaK......." +
                        "...KdccccbbaK......." +
                        "...KbysssrraK......." +
                        "...KbssrrbbbK......." +
                        "...KfeeeedcbaK......" +
                        "...KeduxwdcbaK......" +
                        "...KccduccbbbaKKK..." +
                        "...KbyssrrrssrcdcK.." +
                        "...KcsrrbbbbyydddcK." +
                        "...KbbbbbbbbbbbbbbK." +
                        "...KfeedddddeeeedcK." +
                        "...KccbaaacccccccbK." +
                        "...KaaaKKKKaaaaaaK.." +
                        "....KKK....KKKKKK..." +
                        "....................";
                case "map":
                    return
                        "...................." +
                        "......KK.....KK....." +
                        "....KKeeKK.KKedKK..." +
                        "..KKefffnbKeeefdcK.." +
                        ".KeefffencdeffedmcK." +
                        "KefffffemcdeffedmcK." +
                        "KffwwffenmdeffedmcK." +
                        "KexwwveenmdefsrnmcK." +
                        "KewvvefenmdesysnmcK." +
                        "KeevwefenmderrrnmcK." +
                        "KefvvffesmdsffedmcK." +
                        "KeffvvsenmseeffnmcK." +
                        "KeffvsvenmdewvenmcK." +
                        "KefsffvenmdexwvnmcK." +
                        "KdefffennmdewvvdmcK." +
                        "KdeffeecmmdennnbbcK." +
                        "KdedcbKKbmdecbKKKbK." +
                        "KcbKKK..KKbcKK...K.." +
                        ".KK.......KK........" +
                        "....................";
                case "quest":
                    return
                        "....KKKKKKKKKKKKKK.." +
                        "...KeffffffffeeedcK." +
                        "..KefeeedeeeededebK." +
                        "..KfennddeeeeeddcbK." +
                        "..KemceffffffffebK.." +
                        "...KbceffnnnnnfebK.." +
                        "....KdeffcbbbffebK.." +
                        "....KdeffffffffebK.." +
                        "....KdeffcbccffebK.." +
                        "....KdefffffffeebK.." +
                        "....KdeffnnnerrrccK." +
                        "...KKdeefffaryyssaK." +
                        "..KfffffeefaysysraK." +
                        ".KefnneeeedarsysraK." +
                        ".KefceeeeecarrsrrbK." +
                        ".KdebdddddcbrsrraK.." +
                        "..KcbbbbbbarrarrK..." +
                        "...KKKKKKKsrKKrrK..." +
                        "..........KK..KK...." +
                        "....................";
                case "book":
                    return
                        ".....KKKKKKKKKKKK..." +
                        "....KceeeeeeeeeecK.." +
                        "...KeffffffffffebK.." +
                        "..KdnhhhhhhhhhhmcK.." +
                        "..KcbbbbbbbbbbbbaK.." +
                        "..KvweeeedddddddcK.." +
                        "..KxwdtuvvwwwvudbK.." +
                        "..KvwduvwvvvvuudbK.." +
                        "..KfeduvvdevvuudbK.." +
                        "..KvwduvdffdvutdbK.." +
                        "..KvwdvefffeduudbK.." +
                        "..KvwdtvdffduutdbK.." +
                        "..KfedttudeuuttdbK.." +
                        "..KvwdttuuuttutdbK.." +
                        "..KuweeeeeeeddddcK.." +
                        "..KteffffffeenmcaK.." +
                        "..KtjnmmmysrnmcbaK.." +
                        "...KtttttsyrttttK..." +
                        "....KKKKKsKrKKKK...." +
                        ".........K.K........";
                case "settings":
                    return
                        "........KKKK........" +
                        ".......KfeedK......." +
                        "...KK..KeddcK.KK...." +
                        "..KedKKcdccbKKedK..." +
                        ".KeffdceedeeceddbK.." +
                        ".KeddeeddddddcdcbK.." +
                        "..KcddcbbaabcccbK..." +
                        ".KKedcbKvwvuKbcbKKK." +
                        "KfeedbKvxffwvKaccdcK" +
                        "KedddbKwfttwwKbdddcK" +
                        "KddcccKvxttvvKbcccbK" +
                        "KccbbcKuvwwvuKbbbbaK" +
                        ".KKcdcbaKuuKabbbKKK." +
                        "..KcdddbbaabbccbK..." +
                        ".KdddcdedddccddcaK.." +
                        ".KdcbbccdddccbcbaK.." +
                        "..KbaKKbcbbbKKbaK..." +
                        "...KK..KdcccK.KK...." +
                        ".......KcbbaK......." +
                        "........KKKK........";
                case "coin":
                    return
                        "...................." +
                        "......KKKKKKK......." +
                        "....KKeffeeedKK....." +
                        "...KeffeedddedcK...." +
                        "..KeffccbbbbcedcK..." +
                        ".KefcbdeeeeeddcdbK.." +
                        ".KefbefeeeddddcdbK.." +
                        "KeedcefddddccdcccbK." +
                        "KefbcfdcaaabdccedbK." +
                        "KedbcedaKKKedccddbK." +
                        "KddbcddaKKKedccccbK." +
                        "KdccdddbKKKedccedbK." +
                        "KcdcdddefffedccddbK." +
                        ".KcdccddddddbcddbK.." +
                        ".KcdccbbccbbdcccbK.." +
                        "..KccdeeeeedcccbK..." +
                        "...KbccddddccbbK...." +
                        "....KKbbbbbbbKK....." +
                        "......KKKKKKK......." +
                        "....................";
                case "bell":
                    return
                        "........KKKK........" +
                        ".......KdeddK......." +
                        "....KKKdeKKecKKK...." +
                        "...KyssrdcedrssrK..." +
                        "...KsyrseffedssrK..." +
                        "...KrrdeffeedcraK..." +
                        "....KdeffeedddcK...." +
                        "....KefdeeddddcK...." +
                        "...KdeffeddccdccK..." +
                        "...KdfedddcccdcbK..." +
                        "...KdedddcccccbbK..." +
                        "...KcbvvvvvuutbbK..." +
                        "..KdexxxxxxwwwvdcK.." +
                        "..KeedddedddddddcK.." +
                        ".KeffffeeeeeeedddcK." +
                        ".KddccccbbbbbbbbbaK." +
                        "..KKaaaaaccaaaaaKK.." +
                        "....KKKKdeddKKKK...." +
                        "........KcbK........" +
                        ".........KK.........";
                case "mail":
                    return
                        "...................." +
                        "...................." +
                        "..KKKKKKKKKKKKKKKK.." +
                        ".KeffffffffffffeecK." +
                        "KeffffffffffffffeedK" +
                        "KdefeffffffffffeddeK" +
                        "KddedbeffffffebdnedK" +
                        "KdneedbeeffeebdeendK" +
                        "KdneenebrrrrbeeeendK" +
                        "KdneeeeryyysreeeendK" +
                        "KdneeerysysysreeendK" +
                        "KdneebrsyeysrbneendK" +
                        "KdnebcbrsssrbbbeendK" +
                        "KdebeeedrrrdeeeccndK" +
                        "KdeeeeeeeeeeeeeecdcK" +
                        ".KcccccccccccccccbK." +
                        "..KKKKKKKKKKKKKKKK.." +
                        "...................." +
                        "...................." +
                        "....................";
                case "sword":
                    return
                        "...............KKK.." +
                        "..............KhllK." +
                        ".............KhllhK." +
                        "............KhllhjK." +
                        "...........KhllhjiK." +
                        "..........KhllhjiK.." +
                        ".....KK..KhllhjiK..." +
                        "....KfeKKhllhjiK...." +
                        "....KeddhllhjiK....." +
                        "....KcdddhhjiK......" +
                        ".....KceeddiaK......" +
                        "......KdxwdedK......" +
                        ".....KstvvcddeK....." +
                        "....KysrdcKKdeK....." +
                        "...KysraKK..KcK....." +
                        "..KdsraK.....K......" +
                        ".KefdcK............." +
                        ".KdexbK............." +
                        "..KcbK.............." +
                        "...KK...............";
                case "summon":
                    return
                        "............K......." +
                        "...........KeK......" +
                        "....K.....KefcK....." +
                        "...KxK....KefcK....." +
                        "..KxlxKKKKefedcKKKK." +
                        "...KxKeeeefxxveeedcK" +
                        "....K.KdefxllxvedcK." +
                        ".......KdewlxwdccK.." +
                        "........KewwvvdcK..." +
                        ".......KdeeddddccK.." +
                        "......KcedcKKcdcK..." +
                        ".....KefedK..KKK...." +
                        "....KdcacK..K......." +
                        "...KdwdbK..KxK......" +
                        "...KwvbK..KxfxK....." +
                        "..KwvbK....KxK......" +
                        ".KedbK......K......." +
                        "KeecK..............." +
                        "KdcK................" +
                        ".KK.................";
                case "pin":
                    return
                        "........KKKK........" +
                        ".......KeeccK......." +
                        "...KKKKKdccaKKKK...." +
                        "..KdfffeeeeeeeedK..." +
                        "..KedddddddbbddedK.." +
                        "..KdcbddddddbbddedK." +
                        "..KddcddbbbbbbbddecK" +
                        "..KddcddddddbbddcbK." +
                        "..KcbbbbbbbbbbccbK.." +
                        "...KKKKKdccaKKKKK..." +
                        "...KyyyyyyyyyyysrK.." +
                        "..KyssseesssssyrrK.." +
                        ".KyssseeesssssrrrK.." +
                        "KysseeeeeeeeessrrK.." +
                        ".KrssseeessssssrrK.." +
                        "..KrssseesssssrrrK.." +
                        "...KrrrrrrrrrrrraK.." +
                        "....KKKKdcbaKKKKK..." +
                        ".......KbcbaK......." +
                        "........KKKK........";
                default: return null;
            }
        }
    }
}
