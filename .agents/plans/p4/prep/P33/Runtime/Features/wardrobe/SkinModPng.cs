using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text;

namespace DnfPixel.Adventure
{
    // Only non-interlaced RGBA8. No native image loader, color conversion or metadata decompression.
    internal sealed class SkinModPng
    {
        internal readonly int Width, Height;
        internal readonly byte[] Rgba;
        static readonly byte[] Magic = { 137, 80, 78, 71, 13, 10, 26, 10 };
        static readonly Dictionary<string, int> Metadata = new Dictionary<string, int>
        {
            ["sRGB"] = 1, ["gAMA"] = 4, ["cHRM"] = 32, ["pHYs"] = 9,
            ["sBIT"] = 4, ["bKGD"] = 6, ["tIME"] = 7
        };
        static readonly uint[] CrcTable = MakeTable();

        static uint[] MakeTable()
        {
            var table = new uint[256];
            for (uint i = 0; i < table.Length; ++i)
            {
                uint v = i;
                for (int b = 0; b < 8; ++b) v = (v >> 1) ^ ((v & 1) == 1 ? 0xedb88320u : 0u);
                table[i] = v;
            }
            return table;
        }

        static uint U32(byte[] data, int i) => ((uint)data[i] << 24) | ((uint)data[i + 1] << 16) |
            ((uint)data[i + 2] << 8) | data[i + 3];

        static void Require(bool ok)
        {
            if (!ok) throw new InvalidDataException("PNG 损坏或不支持，请导出非交错 RGBA8。");
        }

        internal SkinModPng(byte[] png, Action<int> reserve)
        {
            Require(png.Length >= 45);
            for (int i = 0; i < Magic.Length; ++i) Require(png[i] == Magic[i]);
            int at = Magic.Length, count = 0, compressed = 0;
            var seen = new HashSet<string>();
            while (true)
            {
                Require(++count <= 256 && at <= png.Length - 12 && U32(png, at) <= png.Length - at - 12);
                int n = (int)U32(png, at), start = at + 8;
                string chunk = Encoding.ASCII.GetString(png, at + 4, 4);
                uint crc = uint.MaxValue;
                for (int i = at + 4; i < start + n; ++i) crc = CrcTable[(crc ^ png[i]) & 255] ^ (crc >> 8);
                Require(~crc == U32(png, start + n));
                at = start + n + 4;
                if (count == 1)
                {
                    Require(chunk == "IHDR" && n == 13);
                    uint w = U32(png, start), h = U32(png, start + 4);
                    Require(w > 0 && w <= 256 && h > 0 && h <= 192 && png[start + 8] == 8 &&
                        png[start + 9] == 6 && png[start + 10] == 0 && png[start + 11] == 0 && png[start + 12] == 0);
                    Width = (int)w; Height = (int)h;
                    reserve(Width * Height * 4);
                }
                else if (chunk == "IDAT")
                {
                    // This private input buffer needn't survive decoding. Join IDATs in place.
                    Buffer.BlockCopy(png, start, png, compressed, n);
                    compressed += n;
                }
                else if (chunk == "IEND")
                {
                    Require(n == 0 && at == png.Length && compressed >= 8);
                    break;
                }
                else Require(compressed == 0 && Metadata.TryGetValue(chunk, out int length) && length == n && seen.Add(chunk));
            }
            Rgba = Decode(png, compressed, Width * 4, Height);
        }

        static int Paeth(int a, int b, int c)
        {
            int da = Math.Abs(b - c), db = Math.Abs(a - c), dc = Math.Abs(a + b - 2 * c);
            return da <= db && da <= dc ? a : db <= dc ? b : c;
        }

        static byte[] Decode(byte[] data, int size, int stride, int height)
        {
            Require((data[0] & 15) == 8 && data[0] <= 120 && (data[1] & 32) == 0 &&
                (data[0] * 256 + data[1]) % 31 == 0);
            var row = new byte[stride + 1];
            var pixels = new byte[stride * height];
            uint a = 1, b = 0;
            using (var source = new MemoryStream(data, 2, size - 6, false))
            using (var deflate = new DeflateStream(source, CompressionMode.Decompress))
            {
                int outAt = 0;
                for (int y = 0; y < height; ++y)
                {
                    int read = 0;
                    while (read < row.Length)
                    {
                        int got = deflate.Read(row, read, row.Length - read);
                        Require(got > 0);
                        read += got;
                    }
                    foreach (byte v in row) { a = (a + v) % 65521; b = (b + a) % 65521; }
                    Require(row[0] <= 4);
                    for (int x = 0; x < stride; ++x, ++outAt)
                    {
                        int left = x >= 4 ? pixels[outAt - 4] : 0;
                        int up = y > 0 ? pixels[outAt - stride] : 0;
                        int diagonal = y > 0 && x >= 4 ? pixels[outAt - stride - 4] : 0;
                        int predict = row[0] == 0 ? 0 : row[0] == 1 ? left : row[0] == 2 ? up :
                            row[0] == 3 ? (left + up) / 2 : Paeth(left, up, diagonal);
                        pixels[outAt] = unchecked((byte)(row[x + 1] + predict));
                    }
                }
                Require(deflate.ReadByte() < 0 && source.Position == source.Length);
            }
            Require((b << 16 | a) == U32(data, size - 4));
            return pixels;
        }
    }
}
