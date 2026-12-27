using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Text;

namespace DnfPixel.Adventure
{
    // The baker writes ONLY opaque clothing pixels shared by all six tones. Each entry is
    // an upper-left pixel index (u16) and its unchanged RGB. Transparent means no overlay.
    internal sealed class SkinCloth
    {
        internal sealed class Family
        {
            internal int W, H, Start, End;
        }

        sealed class Sheet
        {
            internal string Basis;
            internal int Size;
            internal readonly Dictionary<int,Family> Cells = new Dictionary<int,Family>();
            internal byte[] Pixels;

            internal Sheet(byte[] index)
            {
                using var input = new BinaryReader(new MemoryStream(index,false));
                Basis = Encoding.ASCII.GetString(input.ReadBytes(64));
                if (Basis.Length != 64 || (index.Length-64)%22 != 0) throw new InvalidDataException();
                while (input.BaseStream.Position < index.Length)
                {
                    var group = new Family();
                    for (int t=0;t<6;++t) Cells[input.ReadUInt16()] = group;
                    group.W = input.ReadUInt16(); group.H = input.ReadUInt16();
                    group.Start = input.ReadInt32();
                    group.End = checked(group.Start + 5 * input.ReadUInt16());
                    if (group.Start != Size || group.W < 1 || group.W > 256 || group.H < 1 || group.H > 192 ||
                        group.End > 8*1024*1024) throw new InvalidDataException();
                    Size = group.End;
                }
            }

            internal void Inflate(byte[] compressed)
            {
                using var source = new GZipStream(new MemoryStream(compressed,false),CompressionMode.Decompress);
                var raw = new byte[Size];
                for (int n=0;n<raw.Length;)
                {
                    int read = source.Read(raw,n,raw.Length-n);
                    if (read <= 0) throw new InvalidDataException();
                    n += read;
                }
                if (source.ReadByte() != -1) throw new InvalidDataException();
                Pixels = raw;
            }
        }

        readonly Func<string,byte[]> read;
        readonly Dictionary<string,Sheet> sheets = new Dictionary<string,Sheet>();
        readonly Queue<Sheet> loaded = new Queue<Sheet>();
        internal SkinCloth(Func<string,byte[]> read) { this.read = read; }

        Sheet Index(string actor, string atlas)
        {
            string name = actor + "-" + atlas;
            if (!sheets.TryGetValue(name,out var sheet))
                sheets.Add(name,sheet = new Sheet(read(name+"-index")));
            return sheet;
        }

        internal string Validate(SkinModPack pack)
        {
            try
            {
                var used = new HashSet<Family>();
                foreach (var patch in pack.Patches)
                {
                    var sheet = Index(pack.Actor,patch.Atlas);
                    if (patch.Basis != sheet.Basis) return "局部图与当前图集版本不符。";
                    if (!sheet.Cells.TryGetValue(patch.Cell,out var family)) return "局部图未指向衣料。";
                    if (family.W != patch.Width || family.H != patch.Height) return "局部图尺寸不符。";
                    if (!used.Add(family)) return "同一衣料的六种肤色只能指定一张局部图。";
                }
                return null;
            }
            catch (Exception) { return "无法读取衣料索引。"; }
        }

        internal sealed class Dye
        {
            readonly SkinCloth owner;
            internal readonly SkinModPack Pack;
            readonly Dictionary<int,int> palette = new Dictionary<int,int>();
            readonly Dictionary<Family,byte[]> overlays = new Dictionary<Family,byte[]>();
            readonly Dictionary<string,Sheet> active = new Dictionary<string,Sheet>();

            internal Dye(SkinCloth owner, SkinModPack pack)
            {
                this.owner = owner;
                Pack = pack;
                foreach (var color in pack.Colors) palette.Add(color.From,color.To);
                foreach (var patch in pack.Patches)
                    overlays.Add(owner.Index(pack.Actor,patch.Atlas).Cells[patch.Cell],patch.Rgba);
            }

            internal Family Find(string atlas, int cell)
            {
                if (!active.TryGetValue(atlas,out var sheet))
                    active.Add(atlas,sheet = owner.Index(Pack.Actor,atlas));
                return sheet.Cells.TryGetValue(cell,out var family) ? family : null;
            }

            // A zero-alpha pixel is untouched. All changed texels are fully opaque, so drawing
            // immediately above the original layer is identical to replacing RGB in that layer.
            internal byte[] Draw(string atlas, Family family)
            {
                overlays.TryGetValue(family,out var patch);
                if (patch == null && palette.Count == 0) return null;
                var sheet = active[atlas];
                if (sheet.Pixels == null)
                {
                    sheet.Inflate(owner.read(Pack.Actor+"-"+atlas));
                    owner.loaded.Enqueue(sheet);
                    if (owner.loaded.Count > 2) owner.loaded.Dequeue().Pixels = null;
                }
                var src = sheet.Pixels;
                byte[] rgba = null;
                for (int n=family.Start;n<family.End;n+=5)
                {
                    int pixel = src[n] | src[n+1]<<8, p = pixel*4;
                    int old = src[n+2]<<16 | src[n+3]<<8 | src[n+4];
                    int rgb;
                    if (patch != null && patch[p+3] != 0) rgb = patch[p]<<16 | patch[p+1]<<8 | patch[p+2];
                    else if (!palette.TryGetValue(old,out rgb)) continue;
                    if (old == rgb) continue;
                    rgba ??= new byte[family.W*family.H*4];
                    int dst = ((family.H-1-pixel/family.W)*family.W+pixel%family.W)*4;
                    rgba[dst] = (byte)(rgb>>16); rgba[dst+1] = (byte)(rgb>>8);
                    rgba[dst+2] = (byte)rgb; rgba[dst+3] = 255;
                }
                return rgba;
            }
        }

        internal void Release()
        {
            while (loaded.Count > 0) loaded.Dequeue().Pixels = null;
            sheets.Clear();
        }
    }
}
