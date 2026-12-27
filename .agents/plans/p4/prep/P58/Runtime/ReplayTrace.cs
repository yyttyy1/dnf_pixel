using System;
using System.Globalization;
using System.IO;

namespace DnfPixel.Expedition.Diagnostics
{
    // Offline diagnostics. Normalize each observed transition; never log raw tickets or save data.
    public sealed class ReplayTrace
    {
        public const string Header = "case\thost\tstep\tseat\tstage\tprobe\texpected\tactual\ttarget\toutcome";
        readonly TextWriter sink;
        readonly string name;
        readonly int host;
        int step;

        public ReplayTrace(TextWriter sink, string name, int host)
        {
            this.sink = sink;
            this.name = name;
            this.host = host;
        }

        static string Value(object v) => (Convert.ToString(v, CultureInfo.InvariantCulture) ?? "")
            .Replace('\t', ' ').Replace('\r', ' ').Replace('\n', ' ');

        public void Observe(int seat, string stage, string probe, object expected, object actual, string target)
        {
            bool ok = Equals(expected, actual);
            sink.WriteLine(string.Join("\t", name, host, ++step, seat, stage, probe, Value(expected), Value(actual),
                target, ok ? "PASS" : "FAIL"));
            sink.Flush();
            if (!ok) throw new InvalidDataException($"{stage}/{probe} seat={seat}, {target}: {expected} != {actual}");
        }
    }
}
