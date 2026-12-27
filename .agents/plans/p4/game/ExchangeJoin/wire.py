"""Replayable anchors for a *private* Hub + Exchange copy. No changes on import."""
from pathlib import Path
import difflib

HERE = Path(__file__).resolve().parent
RT = Path('Assets/Campaign/Runtime')
MARKET = RT/'Features/Market'


def wire(project, reverse=False):
    patches = []
    def edit(name, *changes):
        path = project/RT/name
        old = path.read_bytes()
        new = old
        for a,b in (reversed(changes) if reverse else changes):
            if reverse:
                a,b = b,a
            a,b = a.encode(), b.encode()
            if new.count(a) != 1:
                raise ValueError(f'Anchor drift: {name} {a[:60]!r}')
            new = new.replace(a,b)
        patches.append((path,old,new))

    edit('Features/lobby/LobbySession.cs',
         ('const string Prefix = "L|1|";', 'readonly Action<string> marketPacket;\n        string Prefix => marketPacket == null ? "L|1|" : "M|1|";'),
         ('Action<string> battlePacket)\n        {', 'Action<string> battlePacket, Action<string> marketPacket = null)\n        {\n            this.marketPacket = marketPacket;'),
         ('        internal void SendDuel(string text)', '        internal bool SendMarket(string text) => marketPacket != null && Active && Joined && Send(text);\n\n        internal void SendDuel(string text)'),
         ('        void Receive(string text)\n        {', '        void Receive(string text)\n        {\n            if (marketPacket != null && Joined) { marketPacket(text); return; }'))
    edit('Features/Market/M4Game.Trade.cs',
         ('if (tradeSeat == null)\n                TradeText(297, 0, 582, 52, "单机 · 未连接对方。报价仅供预览，不扣款、不占用物品。", Ivory);',
          '''if (tradeSeat == null)
            {
                TradeText(293, 0, 432, 52, "单机报价仅供预览，不扣款、不占用物品。", Ivory);
                if (TradeButton(734, 7, 158, 38, "联机寄售", true, true)) { SetAtlas(ExchangePage); return; }
            }'''))
    edit('Features/Market/TownHub.cs',
         ('foreach (var tab in HubTabs) if (tab.Id == id) return tab;', 'if (id == ExchangePage) return exchangeTab ??= new HubTab(ExchangePage, "联机寄售", draw: DrawExchange, open: OpenExchange);\n            foreach (var tab in HubTabs) if (tab.Id == id) return tab;'))
    edit('Adventure/TownAtlas.cs',
         ('            HubFind(atlas)?.Close?.Invoke();', '            if (atlas == ExchangePage) CloseExchange();\n            HubFind(atlas)?.Close?.Invoke();'),
         ('            if (PreferencesFrame()) return true;', '            if (atlas == ExchangePage) { ExchangeTick(!PreferencesFrame()); return true; }\n            if (PreferencesFrame()) return true;'))
    edit('Adventure/M4Game.cs',
         ('            CloseLobby();', '            CloseExchange();\n            CloseLobby();'))
    delta = []
    for path,old,new in patches:
        name = path.relative_to(project).as_posix()
        delta.extend(difflib.unified_diff(old.decode().splitlines(True), new.decode().splitlines(True), 'a/'+name, 'b/'+name))
        path.write_bytes(new)
    return ''.join(delta).encode()
