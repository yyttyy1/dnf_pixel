using System;
using System.Globalization;
using System.IO;
using System.Text;
using DnfPixel.Progression;

namespace DnfPixel.SideAdventures
{
    // A request records an accepted terminal event only. No map, combat or replay state is restored.
    internal sealed class SideRequest
    {
        internal readonly SideActivity Activity;
        internal readonly string Run, Ticket;
        static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
        internal SideRequest(SideActivity activity, string run, string ticket = null)
        { Activity = activity; Run = run; Ticket = ticket; }

        internal bool Same(SideRequest other) => Activity == other.Activity && Run == other.Run && Ticket == other.Ticket;
        internal static bool GuidId(string id) => Guid.TryParseExact(id, "N", out var guid) && guid.ToString("N") == id;
        internal static bool Valid(SideActivity activity, string run, int version) =>
            Enum.IsDefined(typeof(SideActivity), activity) && (int)activity <= version && GuidId(run);

        // This is only a type and owner check. P49 verifies the fixed seat, player and committed match.
        internal static bool MirrorTicket(string run, string id, string ticket)
        {
            if (!GuidId(run) || string.IsNullOrEmpty(ticket) || ticket.Length > 460) return false;
            var f = ticket.Split('.');
            if (f.Length != 7 || f[0] != "mirror" || f[1] != "v1" || f[2] != Convert.ToBase64String(Utf8.GetBytes(run)) ||
                f[4] != "badge" || f[5] != id || !GuidId(f[6])) return false;
            try
            {
                var player = Convert.FromBase64String(f[3]);
                return player.Length > 0 && player.Length <= 128 && Utf8.GetString(player).Length != 0 &&
                       Convert.ToBase64String(player) == f[3];
            }
            catch (Exception e) when (e is FormatException || e is DecoderFallbackException) { return false; }
        }

        string Encode(string id, GameProfile p)
        {
            string data = string.Join("|", "side.1", id, p.weaponForge.salt.ToString(CultureInfo.InvariantCulture),
                Activity.ToString(), Run, Ticket ?? "");
            return SaveEnvelope.Create(data, 1);
        }

        internal static SideRequest Load(string file, string id, GameProfile p, int version)
        {
            string text;
            try { text = File.ReadAllText(file, Utf8); }
            catch (FileNotFoundException) { return null; }
            var obj = SaveJson.Parse(text) as System.Collections.Generic.Dictionary<string, object>;
            if (obj != null && obj.TryGetValue("payload", out var value) && value is string data)
            {
                var f = data.Split('|');
                if (f.Length == 6 && Enum.TryParse(f[3], out SideActivity activity) && Valid(activity, f[4], version) &&
                    (f[5] == "" || activity == SideActivity.MirrorHall && MirrorTicket(f[4], id, f[5])))
                {
                    var request = new SideRequest(activity, f[4], f[5] == "" ? null : f[5]);
                    if (request.Encode(id, p) == text) return request;
                }
            }
            throw new InvalidDataException("待领取纪念与角色或版本不符，请恢复本角色的完整存档。");
        }

        internal void Store(string file, string id, GameProfile p)
        {
            string tmp = file + ".tmp";
            var text = Encode(id, p);
            ProfileStorage.WriteComplete(tmp, Utf8.GetBytes(text));
            if (File.ReadAllText(tmp, Utf8) != text) throw new IOException("支线凭据写入失败。");
            File.Move(tmp, file);
        }
    }
}
