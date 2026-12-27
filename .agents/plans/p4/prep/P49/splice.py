"""V15-Join: apply once to a private tree already containing E2, J28, J29 and G10.

Only widen the minimum existing boundaries. Keep the default receipt parser formal-only,
and the original constructors/operations as the only path for the formal raid.
"""
from pathlib import Path


def splice(root):
    sources = {}

    def change(file, before, after, count=1):
        if file not in sources:
            path, = root.rglob(file+'.cs')
            if not path.resolve().is_relative_to(root.resolve()) or path.stat().st_nlink != 1:
                raise ValueError(path)
            sources[file] = path, path.read_text('utf-8-sig')
        path, text = sources[file]
        if text.count(before) != count:
            raise ValueError(f'anchor drift or duplicate splice: {path}: {before}')
        sources[file] = path, text.replace(before, after)

    change('ExpeditionSession', 'sealed class ExpeditionSession', 'sealed partial class ExpeditionSession')
    change('ExpeditionSession', 'if (!link.Host ||', 'if (ledger.IsMirror || !link.Host ||')
    change('ExpeditionSeat', 'static string Rules(', 'internal static string Rules(')
    # Domain-private receipt codec. A default Read, Claim, Resume or TryConfirm can never parse a mirror row.
    change('ExpeditionOwner', 'ExpeditionOwner owner, Guid handle)', 'ExpeditionOwner owner, Guid handle, bool mirror = false)')
    change('ExpeditionOwner', 'Ticket = ClaimKey +', '''string key = mirror ? "mirror.v1." + ExpeditionOwner.Encode(run) + "." +
                ExpeditionOwner.Encode(owner.PlayerId) + ".badge" : ClaimKey;
            Ticket = key +''')
    change('ExpeditionOwner', 'ExpeditionReceipt Read(string ticket)', 'ExpeditionReceipt Read(string ticket, bool mirror = false)')
    change('ExpeditionOwner', 'f[5]), handle);', 'f[5]), handle, mirror);')
    change('ExpeditionLedger', 'readonly string folder;', '''readonly string folder;
        internal readonly bool IsMirror;
        internal ExpeditionLedger(string root, bool mirror) : this(Path.Combine(root,"mirror"))
        {
            if (!mirror) throw new ArgumentException(nameof(mirror));
            IsMirror = true;
        }''')
    change('ExpeditionLedger', '.Select(ExpeditionReceipt.Read)', '.Select(t => ExpeditionReceipt.Read(t, IsMirror))')
    change('ExpeditionLedger', 'ExpeditionReceipt.Read(committedTicket)', 'ExpeditionReceipt.Read(committedTicket, IsMirror)', 2)
    change('ExpeditionLedger', 'p, Guid.NewGuid()).Ticket', 'p, Guid.NewGuid(), IsMirror).Ticket')
    change('ExpeditionLedger', '        public bool Confirms(', '''        internal bool SameMirrorParty(string run, ExpeditionOwner[] roster)
        {
            if (!IsMirror || roster.Length != 2) return false;
            var rows = Load(FileFor(run));
            return rows.Length == 2 && rows[0].Owner.Key == roster[0].Key && rows[1].Owner.Key == roster[1].Key;
        }

        public bool Confirms(''')
    # G10 keeps sole ownership of guest reservation/adoption. A mirror cannot fabricate a RaidFrame.
    gate = 'GuestBuildGate'
    change(gate, '''            if (view == null || active != null || pending != null) return false;
            var q = view.Quay;''', '''            return view != null && Send(view.Quay, command, local,
                req => link.Request(ExpeditionJson<ExpeditionRequest>.Write(req)));
        }

        internal bool Send(QuaySnapshot q, QuayCommand command, ProgressionService local,
            Func<ExpeditionRequest, bool> send)
        {
            if (active != null || pending != null) return false;''')
    change(gate, 'if (!link.Request(ExpeditionJson<ExpeditionRequest>.Write(new ExpeditionRequest {',
           'if (!send(new ExpeditionRequest {')
    change(gate, 'hold.Fingerprint })))', 'hold.Fingerprint }))')
    change(gate, '''            if (view == null || !Mine(view.Quay.Ticket)) return false;
            var q = view.Quay;''', '''            return view != null && Sync(view.Quay, view.Battle != null, local);
        }

        internal bool Sync(QuaySnapshot q, bool hasBattle, ProgressionService local)
        {
            if (!Mine(q.Ticket)) return false;''')
    change(gate, 'if (view.Battle == null ||', 'if (!hasBattle ||')
    for path, text in sources.values():
        path.write_bytes(text.encode('utf8'))
    return [path for path, _ in sources.values()]


if __name__ == '__main__':
    import sys
    directory = Path(sys.argv[1]).resolve(strict=True)
    if not directory.is_relative_to(Path(__file__).resolve().parents[4]/'tmp/p4-v15-join'):
        raise SystemExit('Use the private V15-Join runtime only')
    for source in splice(directory):
        print(source)
