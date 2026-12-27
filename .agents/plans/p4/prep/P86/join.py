"""P86: apply after P85.install_review, before P87. Unfrozen private joins only."""
from hashlib import sha256
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
RT = Path('Assets/Campaign/Runtime')
ADV = RT/'Adventure'
HALL = ADV/'ExpeditionHall.cs'
P49 = PREP/'P49'
SPLICE = ('ExpeditionSession', 'ExpeditionSeat', 'ExpeditionOwner', 'ExpeditionLedger', 'GuestBuildGate')
UI = ('M4Game', 'QuayRoom', 'QuayPanel', 'CampaignHud', 'QuayTravel', 'QuayHud', 'QuayCanvas', 'MirrorVisit')


def stage(project):
    j = runpy.run_path(str(PREP/'P85/join.py'))
    rows = j['checked'](P49/'manifest.sha256','ab4f3e3d00eb26d1e26c60ff80de18d3a27ec841e2ce48b92daf704e0f33835d')
    inputs = {}
    for row in rows.decode().splitlines():
        pin, name = row.split('  ',1)
        if name == 'splice.py' or name.startswith('Runtime/'):
            inputs[name] = j['checked'](P49/name,pin)
    runpy.run_path(str(P49/'splice.py'))['splice'](project/RT)
    for src in sorted((HERE/'Runtime').glob('*.cs')):
        inputs['Local/'+src.name] = src.read_bytes()
    for name, data in inputs.items():
        if not name.endswith('.cs'):
            continue
        out = project/RT/Path(name).name
        guid = sha256(('dnf_pixel:P86:'+out.name).encode()).hexdigest()[:32]
        with out.open('xb') as f:
            f.write(data)
        with out.with_suffix('.cs.meta').open('xb') as f:
            f.write(f'fileFormatVersion: 2\nguid: {guid}\n'.encode())

    def edit(name, *pairs):
        j['edits'](project,name,pairs)

    edit('../MirrorSession', ('cues.ToArray());', 'cues.ToArray()) { Outstanding=pending[0]!=null || pending[1]!=null };'))
    edit('../MirrorView', ('public string Kind, Ticket;\n        public QuaySnapshot', 'public string Kind, Ticket;\n        public bool Outstanding;\n        public QuaySnapshot'),
         ('public readonly QuaySnapshot Quay;', 'public bool Outstanding { get; internal set; }\n        public readonly QuaySnapshot Quay;'),
         ('Kind=MirrorPair.Kind, Ticket=Ticket, Quay=Quay,', 'Kind=MirrorPair.Kind, Ticket=Ticket, Quay=Quay, Outstanding=Outstanding,'),
         ('return new MirrorView(q,frame,data.Ticket,recent);','return new MirrorView(q,frame,data.Ticket,recent) { Outstanding=data.Outstanding };'))
    edit('ExpeditionHall',
         ('sealed class ExpeditionHall :','sealed partial class ExpeditionHall :'),
         ('pending != null || active?.Active', 'pending != null || Pair != null || active?.Active'),
         ('pending?.Port ?? Seat?.Link.Port', 'pending?.Port ?? Pair?.Port ?? Seat?.Link.Port'),
         ('if (pending == null) { active?.Poll', 'if (Pair != null) { PollMirror(seconds,focused,menu); return; }\n            if (pending == null) { active?.Poll'),
         ('"|", Hello, Version, room', '"|", Greeting, Version, room'),
         ('fields[0] != Hello', '!AcceptRoom(fields[0])'),
         ('var ledger = host ?', 'if (MirrorRoom) { AdmitMirror(partner,hostSeat); return; }\n                var ledger = host ?'),
         ('pending?.Dispose(); pending = null;', 'CloseMirror();\n            pending?.Dispose(); pending = null;'))
    edit('QuayRoom',
         ('void Navigate(ExpeditionDestination target)', 'if (PairDesk != null) { LeavePair(destination); return; }\n            void Navigate(ExpeditionDestination target)'),
         ('if (expedition == null) return;', 'ClearPair();\n            if (expedition == null) return;'),
         ('if (expedition == null || !openingExpedition', 'if (PairDesk != null) { PumpPair(seconds); return; }\n            if (expedition == null || !openingExpedition'),
         ('if (world.Party == null || !focused', 'if (PairDesk != null) return false;\n            if (world.Party == null || !focused'))
    edit('M4Game', ('if (TickHomecoming() ||', 'if (PairFrame(Time.unscaledDeltaTime) || TickHomecoming() ||'))
    edit('CampaignHud', ('if (world.Party != null) { ExpeditionPanel(); return; }',
         '''if (PairDesk != null || game.Sides?.PairPending == true) { DrawPair(); return; }
                if (world.Party != null) { ExpeditionPanel(); return; }'''))
    edit('QuayPanel', ('Label(40,386,826,expedition.Status', '''if (PairEnabled && world.PartyEligible)
            {
                if (Button(40,386,380,"创建演武 · 双影馆")) BeginPair(true);
                if (Button(480,386,380,"加入演武 · 双影馆")) BeginPair(false);
                return;
            }
            Label(40,386,826,expedition.Status'''))
    edit('QuayTravel', ('int gate = NearDoor();\n            if (Party != null', '''int gate = NearDoor();
            if (MirrorParty && gate == QuayMap.Summit) { game.Message = "演武请前往摆渡牌。"; return; }
            if (Party != null'''))
    edit('QuayCanvas', ('if (world.FerrySign) DrawFerryPointer();', 'if (world.FerrySign || world.MirrorParty) DrawFerryPointer();'))
    edit('MirrorVisit', ('if (p.Hp<=0) return;', 'if (p.Hp<=0 || (f.ActiveMask & (1<<seat))==0) return;'))
    edit('QuayHud', ('if (south && CanOfferExpedition', '''if (world.MirrorParty && south) note = "双影演武 · 两人落地后，前往摆渡牌分别确认。";
            if (south && CanOfferExpedition'''))


def apply(project):
    api = runpy.run_path(str(PREP/'P85/join.py'))
    root = api['private'](project)
    paths = [HALL, *(ADV/(n+'.cs') for n in UI)]
    for n in SPLICE:
        src, = (root/RT).rglob(n+'.cs')
        paths.append(src.relative_to(root))
    for file, anchor in [('MirrorVisit','internal void Listen('), ('Campaign','SideStore Sides'), ('QuayWorld','QuayEndpoint BindParty(')]:
        if (root/ADV/(file+'.cs')).read_text('utf8').count(anchor) != 1:
            raise ValueError('Missing prerequisite: '+file)
    return api['transact'](root,stage,paths)


if __name__ == '__main__':
    print('P86 changes:',len(apply(sys.argv[1])))
