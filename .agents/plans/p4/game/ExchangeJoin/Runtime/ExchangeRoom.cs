using System;
using System.IO;
using System.Text;
using DnfPixel.Combat;
using DnfPixel.Progression;
using Pair = DnfPixel.Progression.ProgressionService.TradePair;

namespace DnfPixel.Adventure
{
    // A room's economy belongs only to these two roster identities, on this host.
    // Reopening under a different room title, nickname, port or address is not a new grant.
    internal sealed class ExchangeRoom : IDisposable
    {
        const string Hello = "account:", Bound = "bound:", Changed = "changed";
        readonly CombatConfig config;
        readonly string root;
        readonly LobbySession lobby;
        string localId, pendingFile;
        ExchangeSeat local, remote;
        ExchangeGuest client;
        float elapsed;
        bool greeted;

        internal bool Active => lobby.Active;
        internal bool Host => lobby.Host;
        internal string PeerName => Host ? lobby.GuestName : lobby.HostName;
        internal bool Waiting { get; private set; }
        internal bool Ready => Active && client?.Seller != null;
        internal string Message => lobby.Message ?? (Ready ? client.Message : Active ? "正在核对双人角色档…" : null);
        internal ExchangeGuest View => client;
        internal int Version { get; private set; }
        internal static long Capital => checked(3 * MarketEconomy.WinGold("C1-01"));
        internal const int Surplus = 5;

        internal ExchangeRoom(CombatConfig config, string dataFolder, string roster)
        {
            if (string.IsNullOrWhiteSpace(roster)) throw new ArgumentException("缺少本机角色");
            this.config = config ?? throw new ArgumentNullException(nameof(config));
            // File-safe, stable local roster key; the network only sees a generated room identity.
            using var sha = System.Security.Cryptography.SHA256.Create();
            string key = BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(roster))).Replace("-", "");
            root = Path.Combine(dataFolder, "duo-market", key.Substring(0, 32));
            lobby = new LobbySession(_ => { }, _ => { }, Receive);
        }

        static void Persist(string path, string text, bool create = false)
        {
            string temp = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
            ProfileStorage.WriteComplete(temp, Encoding.UTF8.GetBytes(text));
            if (File.ReadAllText(temp) != text) throw new IOException("未能保存交易进度");
            if (!create && File.Exists(path)) File.Replace(temp, path, null, true);
            else File.Move(temp, path);
        }

        internal bool Connect(bool host, string name, string room, string address, string port, string bind = "0.0.0.0")
        {
            if (Active) return false;
            lobby.Open(host, name, room, address, port, bind);
            if (!Active) return false;
            return Guard(() => {
                Directory.CreateDirectory(root);
                string key = Path.Combine(root, "seat.id");
                if (!File.Exists(key)) Persist(key, Guid.NewGuid().ToString("N"), true);
                localId = File.ReadAllText(key);
                if (!Guid.TryParseExact(localId, "N", out _)) throw new InvalidDataException();
                elapsed = 0;
                greeted = Waiting = false;
            });
        }

        bool Guard(Action work)
        {
            try { work(); return Active; }
            catch (Exception ex) when (ex is IOException || ex is UnauthorizedAccessException || ex is InvalidDataException ||
                ex is ArgumentException || ex is FormatException || ex is InvalidOperationException || ex is OverflowException)
            {
                Leave("双人档或交易记录不可用。请检查存储空间、版本和角色，再重新连接。");
                return false;
            }
        }

        internal void Tick(float seconds)
        {
            if (!Active) return;
            Guard(() => {
                lobby.Tick(seconds);
                if (!Active) { Clear(); return; }
                if (!lobby.Joined) return;
                if (!Host && !greeted)
                {
                    greeted = true;
                    Send(Hello + localId);
                }
                if (!Ready || Waiting)
                {
                    elapsed += Math.Max(0, seconds);
                    if (elapsed > 12) Leave("同步超时，请重连原搭档核对上次请求。");
                }
            });
        }

        static MarketQuote OpeningLot(ProgressionService role, string item) => MarketLedger.Quote(role, d => {
            d.Gold(Capital);
            d.Material(item, checked(MarketEconomy.Reserve(d.Profile, item) + Surplus));
            return null;
        });

        void BindHost(string guestId)
        {
            string file = Path.Combine(root, localId + "-" + guestId + ".duo");
            string a = "房主·" + localId.Substring(0, 8), b = "队友·" + guestId.Substring(0, 8);
            var pair = File.Exists(file) ? Pair.Open(config, file, a, b) :
                Pair.Create(config, file, a, b, CharacterClassCatalog.Swordsman, CharacterClassCatalog.Swordsman);
            // Both grants form one atomic change. A crash after creating the empty envelope
            // can only resume it if neither seat has ever changed or received anything.
            bool Fresh(GameProfile p) => p.market.Revision == 0 && p.gold == 0 && p.materials.Count == 0 &&
                p.market.Exchange == "" && p.market.Orders.Count == 0 && p.market.Mails.Count == 0;
            if (pair.Receipt == "" && Fresh(pair.Left.Profile) && Fresh(pair.Right.Profile))
                pair.Settle(Guid.NewGuid().ToString("N"), OpeningLot(pair.Left, "iron_ore"), OpeningLot(pair.Right, "ash_wood"));
            local = new ExchangeSeat(pair, pair.Left);
            remote = new ExchangeSeat(pair, pair.Right);
            client = new ExchangeGuest();
            ReadLocal();
            Send(Bound + localId);
        }

        void ReadLocal()
        {
            if (!local.Reply(ExchangeSeat.Request + client.Pending, out var frame) || !client.Receive(frame))
                throw new InvalidDataException();
            ++Version;
        }

        void Send(string data)
        {
            if (!lobby.SendMarket(data)) Clear();
        }

        void Receive(string frame)
        {
            if (client == null)
            {
                string prefix = Host ? Hello : Bound;
                if (!frame.StartsWith(prefix, StringComparison.Ordinal)) throw new InvalidDataException();
                string id = frame.Substring(prefix.Length);
                if (!Guid.TryParseExact(id, "N", out var guid) || guid.ToString("N") != id) throw new InvalidDataException();
                if (id == localId) { Leave("请用两个不同角色进入双人寄售。"); return; }
                if (Host) BindHost(id);
                else
                {
                    pendingFile = Path.Combine(root, id + "-" + localId + ".pending");
                    client = new ExchangeGuest(File.Exists(pendingFile) ? File.ReadAllText(pendingFile) : "");
                    Request();
                }
                return;
            }
            if (Host)
            {
                long revision = local.Revision;
                if (!remote.Reply(frame, out var answer)) throw new InvalidDataException();
                if (revision != local.Revision) ReadLocal();
                Send(answer);
            }
            else if (frame == Changed)
            {
                // TCP preserves ordering: if already waiting, that request is either
                // checked against the new shelf or its response arrives before Changed.
                if (!Waiting) Request();
            }
            else
            {
                if (!Waiting || !client.Receive(frame)) throw new InvalidDataException();
                if (File.Exists(pendingFile)) File.Delete(pendingFile);
                Waiting = false;
                ++Version;
            }
        }

        void Request()
        {
            if (Host) { ReadLocal(); return; }
            elapsed = 0;
            Waiting = true;
            Send(ExchangeSeat.Request + client.Pending);
        }

        internal bool Sync() => Ready && !Waiting && Guard(Request);

        internal bool Submit(ExchangeCard card, int count, long unit)
        {
            if (!Ready || Waiting || !client.Confirm(card, count, unit)) return false;
            return Guard(() => {
                if (!Host) Persist(pendingFile, client.Pending);
                Request();
                if (Host && client.Accepted) Send(Changed);
            });
        }

        void Clear()
        {
            client = null;
            local = remote = null;
            pendingFile = null;
            Waiting = greeted = false;
            ++Version;
        }

        internal void Leave(string message = "已断开。重新连接原搭档可继续上次交易。")
        {
            lobby.Disconnect(message);
            Clear();
        }

        public void Dispose() { lobby.Dispose(); Clear(); }
    }
}
