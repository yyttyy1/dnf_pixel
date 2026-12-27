using System;
using System.Collections.Generic;
using System.IO;

namespace DnfPixel.MirrorHall
{
    // The two inputs are the exact pair applied by the authority, after seat gating.
    internal readonly struct MirrorMoment
    {
        internal readonly MirrorFrame Frame;
        internal readonly int Left, Right;
        internal MirrorMoment(MirrorFrame frame, int left, int right)
        { Frame=frame; Left=left; Right=right; }
        internal int Bits(int seat) => seat==0 ? Left : Right;
    }

    // Optional, presentation-only window in a P49 snapshot. Never feeds input back to the run.
    internal sealed class MirrorHistory
    {
        internal const int Window=64;
        readonly Queue<MirrorMoment> recent=new Queue<MirrorMoment>(Window);
        MirrorMoment[] snapshot;
        internal void Reset() { recent.Clear(); snapshot=null; }
        internal void Push(MirrorFrame f,int a,int b)
        {
            if (recent.Count==Window) recent.Dequeue();
            recent.Enqueue(new MirrorMoment(f,a,b)); snapshot=null;
        }
        internal MirrorMoment[] Read() => snapshot ??= recent.ToArray();

        // Explicit fixed-width little endian fields keep this below E2's snapshot limit.
        internal static string Pack(MirrorMoment[] rows)
        {
            if (rows==null || rows.Length==0) return null;
            using var stream=new MemoryStream();
            using var w=new BinaryWriter(stream);
            void Pawn(MirrorPawn p)
            {
                w.Write((short)p.X); w.Write((short)p.Y); w.Write((sbyte)p.Facing);
                w.Write((byte)p.Hp); w.Write((byte)p.Recovery);
            }
            w.Write((byte)rows.Length);
            foreach (var row in rows)
            {
                var f=row.Frame;
                if (f.ActiveMask!=3 || f.LeavingMask!=0 || f.Mode!=MirrorMode.Full) return null;
                w.Write((byte)row.Left); w.Write((byte)row.Right);
                w.Write(f.Round); w.Write((short)f.RoundTick); w.Write((byte)f.Owner);
                w.Write((short)f.MarkX); w.Write((short)f.MarkY); w.Write((sbyte)f.Direction);
                w.Write((sbyte)f.Screen); w.Write((sbyte)f.Operator); w.Write(f.LitTick);
                w.Write((byte)f.BreakTicks); w.Write((byte)f.BossHp); w.Write((byte)f.BrokenMask);
                w.Write(f.Locked); w.Write((byte)f.Phase); w.Write((byte)f.Stop);
                Pawn(f.First); Pawn(f.Second); w.Write((byte)f.Events.Count);
                foreach (var e in f.Events) { w.Write((byte)e.Cue); w.Write((sbyte)e.Seat); }
            }
            return Convert.ToBase64String(stream.ToArray());
        }

        internal static MirrorMoment[] Unpack(string text,MirrorFrame? live)
        {
            if (!live.HasValue || string.IsNullOrEmpty(text) || text.Length>6500) return null;
            var last=live.Value;
            try
            {
                using var r=new BinaryReader(new MemoryStream(Convert.FromBase64String(text)));
                int[] Pawn() => new int[]{r.ReadInt16(),r.ReadInt16(),r.ReadSByte(),r.ReadByte(),r.ReadByte()};
                bool Valid(int[] p) => p[0]>=56 && p[0]<=584 && p[1]>=184 && p[1]<=312 &&
                    Math.Abs(p[2])==1 && p[3]<=3 && p[4]<=36;
                int n=r.ReadByte();
                if (n<1 || n>Window || n>last.Tick) return null;
                var result=new MirrorMoment[n];
                for (int i=0;i<n;i++)
                {
                    int a=r.ReadByte(), b=r.ReadByte();
                    var s=new MirrorSample(last) {
                        Tick=last.Tick-(n-1-i), Round=r.ReadInt32(), RoundTick=r.ReadInt16(), Owner=r.ReadByte(),
                        MarkX=r.ReadInt16(), MarkY=r.ReadInt16(), Direction=r.ReadSByte(), Screen=r.ReadSByte(),
                        Operator=r.ReadSByte(), LitTick=r.ReadInt32(), BreakTicks=r.ReadByte(), BossHp=r.ReadByte(),
                        BrokenMask=r.ReadByte(), Locked=r.ReadBoolean(), Phase=(MirrorPhase)r.ReadByte(),
                        Stop=(MirrorStop)r.ReadByte(), First=Pawn(), Second=Pawn(), Cues=new int[2*r.ReadByte()]
                    };
                    if (a>63 || b>63 || !Valid(s.First) || !Valid(s.Second) || s.BossHp>last.BossMaxHp ||
                        s.BrokenMask>3 || s.BreakTicks>MirrorHallMap.OpenTicks || s.Cues.Length>32 ||
                        s.MarkX<56 || s.MarkX>584 || s.MarkY<184 || s.MarkY>312) return null;
                    for (int k=0;k<s.Cues.Length;k+=2) { s.Cues[k]=r.ReadByte(); s.Cues[k+1]=r.ReadSByte(); }
                    if (!s.Decode(out var f) || i<n-1 && f.Ended) return null;
                    result[i]=new MirrorMoment(i==n-1?last:f,a,b);
                }
                return r.BaseStream.Position==r.BaseStream.Length ? result : null;
            }
            catch (FormatException) { return null; }
            catch (EndOfStreamException) { return null; }
        }
    }
}
