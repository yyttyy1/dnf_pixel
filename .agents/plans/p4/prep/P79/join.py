"""Install C2 formal party support on a private, unfrozen J30 + P78 tree."""
import argparse
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
J30 = TMP/'p4-j30'
PIN = 'ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
RT = Path('Assets/Campaign/Runtime')


def need(ok, what):
    if not ok:
        raise ValueError(str(what))


def digest(raw):
    return sha256(raw).hexdigest()


def manifest(path, pin):
    raw = path.read_bytes()
    need(digest(raw) == pin, path)
    return {k:h for h,k in (line.split('  ',1) for line in raw.decode().splitlines())}


def apply(project):
    project = Path(project).absolute()
    need(project.name == 'Project' and project.is_relative_to(TMP) and
         project.relative_to(TMP).parts[0].startswith('p4-prep-') and project.resolve(strict=True) == project and
         not (project.parent/'candidate.sha256').exists(), 'use an unfrozen private prep Project')
    base = manifest(J30/'candidate.sha256', PIN)
    rt = project/RT
    saved, edits = {}, {}

    def read(name, baseline=False):
        path = rt/name
        need(path.resolve(strict=True) == path and path.stat().st_nlink == 1, path)
        data = path.read_bytes()
        if baseline:
            need(digest(data) == base[(RT/name).as_posix()], 'P79 conflict: '+name)
        saved[path] = data
        return data

    def edit(name, *changes):
        data = read(name, True)
        text = data.decode().replace('\r\n','\n')
        for old,new in changes:
            need(text.count(old) == 1, (name,old))
            text = text.replace(old,new)
        edits[rt/name] = (text.replace('\n','\r\n') if b'\r\n' in data else text).encode()

    for name,pattern in [('Eraser/EraserRaid.cs',b'CombatBuild[] builds, string[][] slots)'),
                         ('Eraser/RaidFrame.cs',b'LiftCooldownMs, ArcCooldownMs'),
                         ('Eraser/RaidFighter.cs',b'SwordForms.Reaches'),
                         ('Combat/SwordForms.cs',b'swordsman_star_lift')]:
        need(pattern in read(name), 'P78 prerequisite: '+name)
    for name in ['ExpeditionForms.cs', 'ExpeditionForms.cs.meta']:
        dest = rt/'Adventure'/name
        need(dest.resolve() == dest and not dest.exists(), dest)
        edits[dest] = (HERE/'Runtime'/name).read_bytes()
    tables = 'Adventure/CampaignTables.cs'
    edit('Adventure/RaidBuildLock.cs',
         ('entry = null; reason = e.Message;', 'entry = null; reason = ExpeditionForms.Reason(e);'),
         ('reason = e is ArgumentException ? e.Message : "构筑无法读取";', 'reason = ExpeditionForms.Reason(e);'))
    edit('Adventure/ExpeditionHall.cs', ('const string Version = "0.9-J30";',
                                          'const string Version = ExpeditionForms.Version;'))
    edit('Features/j28/ExpeditionSeat.cs',
         (base[(RT/tables).as_posix()],digest(read(tables))),
         ('writer.Write(Tables);','writer.Write(Tables);\n            writer.Write(ExpeditionForms.Version);'),
         ('readonly GuestBuildGate guestGuard;', 'readonly GuestBuildGate guestGuard;\n        readonly ExpeditionForms.Roster roster;\n        readonly string[] playable;'),
         ('build = RaidBuildLock.Pack(service.Profile);', '''build = RaidBuildLock.Pack(service.Profile);
            playable = ExpeditionForms.Playable(service.Profile.classId, service.Profile.skillLoadout.Snapshot(service.CreateBuild()));'''),
         ('guestGuard = new GuestBuildGate', '''roster = new ExpeditionForms.Roster();
                Link.ValidateBuild = (seat, player, wire) => player != partner.PlayerId ? "房主席位与名册不符" :
                    roster.Admit(Link, shared, rules, build, seat, player, wire);
                guestGuard = new GuestBuildGate'''),
         ('if (!guestGuard.Sync(view, local))','if (!roster.Matches(view, Link.LocalSeat) || !guestGuard.Sync(view, local))'),
         ('fighting, view?.Slots);','fighting, playable);'))
    edit('Features/j28/ExpeditionWire.cs',
         ('            PeerId = id;\n            PeerBuild = loadout;\n            RoomId = room;', '''            if (!established && ValidateBuild != null)
            {
                string reason = ValidateBuild(PeerSeat, id, loadout);
                if (!string.IsNullOrEmpty(reason)) { Reject(reason); return; }
            }
            PeerId = id;
            PeerBuild = loadout;
            RoomId = room;'''))
    edit('Adventure/ExpeditionSession.cs',
         ('var next = new EraserRaid(catalog.Config, seed, jobs, builds);', '''var next = new EraserRaid(catalog.Config, seed, jobs, builds, slots);
                // The encounter owns the original frozen rows. Resolve input only from the usable subset.
                for (int seat = 0; seat < 2; seat++) slots[seat] = ExpeditionForms.Playable(jobs[seat], slots[seat]);'''))
    edit('Adventure/QuayPanel.cs',
         ('练习不发奖励。','双剑练习停用装配技，无奖励。'),
         ('if (seat?.HudView?.Battle != null) expeditionHud.Draw(seat.HudView.Battle,keys,font,seat.Link);', '''var view = seat?.HudView;
                if (view?.Battle != null)
                {
                    var mapped = RaidHudUnity.ReadKeys(keys);
                    mapped.SlotHint = ExpeditionForms.Hints(view, seat.Link.LocalSeat, keys, game.Service.Catalog.Config);
                    expeditionHud.Draw(RaidHudAdapter.Project(view.Battle, seat.Link.LocalSeat, mapped, seat.Link), font);
                }'''),
         ('Panel(18,85,660,60);', '''Panel(18,85,660,60);
                if (hall.Seat.View?.Slots != null)
                {
                    Panel(680,85,582,60);
                    Label(690,94,562,ExpeditionForms.Hints(hall.Seat.View, s.Ticket.Seat, keys, game.Service.Catalog.Config),small);
                }'''))
    edit('Eraser/RaidHudFrame.cs',('public string Attack = "X"','public string SlotHint;\n        public string Attack = "X"'))
    edit('Eraser/RaidHudCues.cs', ('string feedback = Fold', '''if (!string.IsNullOrEmpty(key.SlotHint))
                {
                    int row = Tall ? 208 : statusY;
                    Block(Tall ? 12 : 403,row,Tall ? 1169 : 518,Tall ? 45 : 36,Ink);
                    Label(Tall ? 17 : 408,row,Tall ? 1159 : 508,Tall ? 45 : 36,key.SlotHint,White,Tall ? 27 : 18);
                }
                string feedback = Fold'''))
    for path,raw in saved.items():
        need(path.read_bytes() == raw, 'input changed: '+str(path))
    for path,raw in edits.items():
        with path.open('wb' if path in saved else 'xb') as stream:
            stream.write(raw)
    return {p.relative_to(project).as_posix():digest(raw) for p,raw in edits.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply',type=Path,required=True)
    print('P79 installed',len(apply(parser.parse_args().apply)))
