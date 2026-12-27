"""P90: apply to an isolated P73 + P28 + P56 + P57 + P45 copy after J30."""
import argparse
import difflib
import hashlib
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3] / 'tmp'
RT = Path('Assets/Campaign/Runtime')


def plan(project):
    project = Path(project).absolute()
    if project.resolve(strict=True) != project or project.name != 'Project' or not project.is_relative_to(TMP):
        raise ValueError('Expected private Project under .agents/tmp')
    if not re.fullmatch('p4-prep-p[0-9]+|p4-v15-join', project.relative_to(TMP).parts[0]):
        raise ValueError('Use a disposable prep or V15 join copy')
    if (project.parent/'candidate.sha256').exists():
        raise ValueError('Frozen copy')
    root = project / RT
    adv = root / 'Adventure'
    original, changed = {}, {}

    def read(path):
        if path.resolve() != path or path.is_symlink() or (path.exists() and path.stat().st_nlink != 1):
            raise ValueError('Not a private file: ' + str(path))
        return path.read_bytes() if path.exists() else None

    def edit(file, old, new):
        p = (adv if '/' not in file else root) / (file + '.cs')
        if p not in original:
            original[p] = read(p)
        raw = changed.get(p, original[p])
        if raw is None:
            raise ValueError('Missing ' + str(p))
        newline = b'\r\n' if b'\r\n' in raw else b'\n'
        token = old.encode().replace(b'\n', newline)
        if raw.count(token) != 1:
            raise ValueError(f'{file}: anchor conflict: {old}')
        changed[p] = raw.replace(token, new.encode().replace(b'\n', newline))

    sources = [read(p) for p in root.rglob('*.cs') if p.name in
               ('HuntCampaign.cs', 'Campaign.cs', 'FerryRoutes.cs', 'JournalTasks.cs', 'QuayWalk.cs')]
    for signature in ('bool HasSeal(int chapter)', 'string SealLabel(int chapter)', 'SideStore Sides;',
                      'class FerryRoutes', 'class JournalTask', 'class QuayWalk'):
        if not any(signature.encode() in raw for raw in sources):
            raise ValueError('Missing prerequisite: ' + signature)

    edit('JournalTasks', 'AddBounties(rows);', 'AddBounties(rows);\n            AddOptionalTasks(rows);')
    edit('WorldDriver', 'this.game = game; this.controls = controls; this.keys = keys;',
         'this.game = game; this.controls = controls; this.keys = keys;\n            game.AttachJournalRoutes(Ferries);')
    begin = 'if (!f.Begin()) { CloseSite(); return true; }'
    edit('Features/lanternTown/LanternBoard', begin, begin+'\n                DiscoverSailings(true);')
    edit('FerryDriver', 'PickFerry(0);', 'game.DiscoverSailings(false);\n            PickFerry(JournalBoat());')
    edit('FerryDriver', 'Quay.Land(QuayMap.Home);', 'Quay.Land(QuayMap.Home);\n            SyncJournalRoute();')
    edit('QuayTravel', 'game.StopTracking(); FaceLanding(1); BlockTravelInput();',
         'CrossWithJournal(); FaceLanding(1); BlockTravelInput();')
    edit('QuayTravel', 'entered = -1; Quay = null; UnmarkDoor(); game.StopTracking();',
         'entered = -1; Quay = null; UnmarkDoor();\n            if (spawn || game.OptionalLead == null) game.StopTracking();')
    edit('QuayTravel', 'if (game.TrackedSite != null && Destination >= 0) UnmarkDoor();',
         'if (game.TrackedSite != null && Destination >= 0) UnmarkDoor();\n                SyncJournalRoute();')
    edit('QuayWalk', 'Guide = gate;', 'FerryGuide = false;\n            Guide = gate;')
    edit('QuayWalk', 'if (Guide < 0) yield break;', 'if (Guide < 0 && !FerryGuide) yield break;')
    edit('QuayCanvas', 'if (q.Guide >= 0 && near != q.Guide)',
         'if (q.FerryGuide ? !q.CanTouchFerry() : q.Guide >= 0 && near != q.Guide)')
    edit('QuayHud', 'Label(373,23,350,target < 0 ? "北院终局 · 四角回响 · 南阵回镇" : "引路 · " + QuayMap.Names[target],small);',
         '''var journalTarget = world.QuayLead;
            if (journalTarget != null)
            {
                string via = journalTarget.Site == "south_ring" ? "摆渡牌" : "南阵回镇";
                Label(373,23,350,via + " · " + journalTarget.Title,small);
                if (Button(730,20,137,"取消追踪")) world.CancelQuayLead();
            }
            else Label(373,23,350,target < 0 ? "北院终局 · 四角回响 · 南阵回镇" : "引路 · " + QuayMap.Names[target],small);''')

    for file in ('JournalRoute.cs', 'OptionalJournal.cs'):
        p = adv / file
        guid = hashlib.sha256(('dnf_pixel:P90:'+file).encode()).hexdigest()[:32]
        for dest, data in [(p, (HERE/'Runtime'/file).read_bytes()),
                           (p.with_suffix('.cs.meta'), f'fileFormatVersion: 2\nguid: {guid}\n'.encode())]:
            if read(dest) is not None:
                raise ValueError('Already installed: '+str(dest))
            original[dest] = None
            changed[dest] = data
    return original, changed, read


def apply(project):
    before, changes, read = plan(project)
    for p, old in before.items():
        if read(p) != old:
            raise ValueError('Changed during preflight: '+str(p))
    for p, raw in changes.items():
        with p.open('xb' if before[p] is None else 'wb') as f:
            f.write(raw)
    return list(changes)


def patches(project, original, changed):
    parts = {'journal.patch': [], 'route.patch': []}
    for path, raw in changed.items():
        if original[path] is None:
            continue
        name = path.relative_to(project).as_posix()
        key = 'journal.patch' if path.stem in ('JournalTasks','WorldDriver','LanternBoard') else 'route.patch'
        parts[key].extend(difflib.unified_diff(original[path].decode().splitlines(True),
                                              raw.decode().splitlines(True), 'a/'+name, 'b/'+name))
    return {key: ''.join(value).encode() for key, value in parts.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    print('P90 installed:', len(apply(parser.parse_args().project)))
