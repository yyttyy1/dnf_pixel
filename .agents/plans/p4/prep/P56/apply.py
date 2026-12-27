"""Install in a private campaign copy only. No changes until every anchor matches."""
from pathlib import Path
import hashlib
import sys

HERE = Path(__file__).resolve().parent
TEMP = HERE.parents[3] / 'tmp'
ADVENTURE = Path('Assets/Campaign/Runtime/Adventure')


def apply(project):
    project = Path(project).absolute()
    if project.resolve(strict=True) != project or not project.is_relative_to(TEMP):
        raise ValueError('Use an isolated .agents/tmp/ copy')
    owner = project.relative_to(TEMP).parts[0]
    if not owner.startswith(('p4-prep-p', 'p4-v13-', 'p4-v14-', 'p4-v15-')):
        raise ValueError('Refusing an upstream candidate')
    root = project / ADVENTURE
    if root.resolve(strict=True) != root:
        raise ValueError(root)
    updates = {}

    def edit(file, before, after):
        p = root / (file + '.cs')
        raw = updates[p] if p in updates else p.read_bytes()
        newline = '\r\n' if b'\r\n' in raw else '\n'
        token = before.replace('\n', newline).encode()
        if raw.count(token) != 1:
            raise ValueError(f'{file}: anchor changed or already installed: {before}')
        updates[p] = raw.replace(token, after.replace('\n', newline).encode())

    edit('QuayWalk', '        internal QuayWalk(QuayMap map, byte[] floor)', '''        internal bool FerryConnected { get; }
        internal bool CanTouchFerry() => FerryConnected && FerryBoard.CanTouch(X, Y, mask);
        internal QuayWalk(QuayMap map, byte[] floor)''')
    edit('QuayWalk', 'Flood(map.arrival.solo);', '''Flood(map.arrival.solo);
            FerryConnected = parent[FerryBoard.Y * 640 + FerryBoard.X] != 0;''')
    edit('WorldDriver', 'if (AtQuay) return null;', '''if (FerryAway) return null;
                if (AtQuay) return FerryNear && !TravelOpen ? FerryBoard.Site : null;''')
    party = 'Party == null' if (root/'QuayWorld.cs').exists() else 'true'
    edit('QuayTravel', 'internal string MapId => Quay?.Map.mapId', f'''bool FerrySolo => {party};
        internal string MapId => Ferries.Current ?? Quay?.Map.mapId''')
    edit('QuayTravel', 'bool AtQuay => Quay != null;', 'bool AtQuay => Quay != null && !FerryAway;')
    edit('QuayTravel', 'bool TravelOpen => Prompt >= 0 || Departing;',
         'bool TravelOpen => Prompt >= 0 || Departing || FerryMenu || FerryAway;')
    edit('QuayTravel', 'if (!Free) return -1;', 'if (!Free || FerryMenu || FerryAway) return -1;')
    edit('QuayTravel', 'if (gate < 0) { if (!AtQuay)', '''if (id == FerryBoard.Site) { OpenFerryMenu(); return; }
            if (gate < 0) { if (!AtQuay)''')
    edit('QuayTravel', 'if ((!TravelOpen && !DoorResult) || controls.Paused) return false;', '''if ((!TravelOpen && !DoorResult) || controls.Paused) return false;
            if (FerryMenu || FerryAway) { FerryFrame(ms); return true; }''')
    edit('QuayCanvas', 'DrawWalker(world,2*(int)(q.X+.5),2*(int)(q.Y+.5));', '''if (world.FerrySign) DrawFerryPointer();
            DrawWalker(world,2*(int)(q.X+.5),2*(int)(q.Y+.5));''')
    edit('QuayHud', 'world.LoadQuay = canvas.PrepareQuay;', '''AttachFerries();
            world.LoadQuay = canvas.PrepareQuay;''')
    edit('QuayHud', 'int near = world.Quay.Nearby();', '''int near = world.Quay.Nearby();
            if (world.FerrySign) FerrySignHud();''')
    edit('QuayHud', 'if (near >= 0)', '''if (world.Near == FerryBoard.Site)
            {
                if (Button(785,y+12,457,Key(Interact)+"   摆渡牌 · 查看行程",true)) TouchSite();
            }
            else if (near >= 0)''')
    edit('CampaignHud', 'if (game.Trail.Active) DrawTrailWorld();', '''if (world.FerryAway)
                {
                    if (focused && !controls.Paused && !settingsOpen && !(release && Event.current.isMouse)) world.DrawFerry();
                }
                else if (game.Trail.Active) DrawTrailWorld();''')
    edit('CampaignHud', 'if (world.Departing) return;', '''if (world.Departing || world.FerryAway) return;
                if (world.FerryMenu) { DrawFerryMenu(); return; }''')
    edit('M4Game', 'void OnDestroy()\n        {', '''void OnDestroy()
        {
            world?.Ferries.Close();''')
    for source in sorted((HERE/'Runtime').glob('Ferry*.cs')):
        target = root/source.name
        meta = target.with_suffix('.cs.meta')
        if target.exists() or meta.exists():
            raise FileExistsError(target)
        guid = hashlib.sha256(('dnf_pixel:P56:' + target.name).encode()).hexdigest()[:32]
        updates[target] = source.read_bytes()
        updates[meta] = f'fileFormatVersion: 2\nguid: {guid}\n'.encode()
    for path in updates:
        if path.resolve() != path or path.is_symlink() or (path.exists() and path.stat().st_nlink != 1):
            raise ValueError(f'Not a private copy: {path}')
    for path, data in updates.items():
        path.write_bytes(data)
    return list(updates)


if __name__ == '__main__':
    print('P56 files:', len(apply(sys.argv[1])))
