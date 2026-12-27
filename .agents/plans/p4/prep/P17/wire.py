"""Wire the J43 map and J22 lobby adapters into an isolated copy, before the P19 session adapter."""
from pathlib import Path
import hashlib

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[3]/'tmp'
RT = Path('Assets/Campaign/Runtime')

def need(value, message):
    if not value:
        raise ValueError(message)

def wire(project):
    need(project.name == 'Project' and project.resolve(strict=True) == project and project.is_relative_to(TMP), project)
    need(project.relative_to(TMP).parts[0] in {'p4-prep-p17','p4-j44','p4-j30'}, 'isolated integration directory only')
    need(not any((project.parent/p).exists() for p in ('candidate.sha256','built-input.sha256')), 'locked input')
    edits = {}
    def put(path, data):
        need(path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1),path)
        edits[path] = data
    def change(name, before, after):
        path = project/RT/name
        src = edits.get(path) or path.read_text('utf-8-sig')
        need(src.count(before)==1, f'anchor drift: {name} {before}')
        put(path,src.replace(before,after))
    change('Features/lobby/LobbyPage.cs','        LobbySession lobbySession;',
           '        LobbySession lobbySession;\n        bool PracticeActive => lobbySession?.Active == true || lobbyDuel != null;')
    change('Adventure/M4Game.cs','void OnDestroy()\n        {\n            CloseLobby();',
           'void OnDestroy()\n        {\n            world?.Party?.Dispose();\n            CloseLobby();')
    change('Adventure/TownAtlas.cs','if (TestSeatLocked(next) || next == atlas ||',
           'if (world.Party != null && next != AtlasPage.Closed || TestSeatLocked(next) || next == atlas ||')
    change('Adventure/QuayWalk.cs','sealed class QuayWalk','sealed partial class QuayWalk')
    change('Adventure/QuayCanvas.cs','Discard(pier); pier = images;',
           'if (staging != null) { staging.Images = images; return walk; }\n            Discard(pier); pier = images;')
    change('Adventure/QuayCanvas.cs','Discard(maps); Array.Copy(images,maps,maps.Length);',
           'if (staging != null) { staging.Images = images; return walk; }\n            Discard(maps); Array.Copy(images,maps,maps.Length);')
    travel='Adventure/QuayTravel.cs'
    change(travel,'int gate = NearDoor();','''int gate = NearDoor();
            if (Party != null && (!Party.MayWalk || gate < QuayMap.Summit))
            {
                game.Message = AtQuay ? "单人回响，退组后可进。" : "集结中。请先前往南街阵，或离开队伍。";
                return;
            }''')
    change(travel,'if (!yes || gate != NearDoor()) return;', '''if (Party != null) { Party.Decide(gate,yes && gate == NearDoor()); return; }
            if (!yes || gate != NearDoor()) return;''')
    change(travel,'if (!CanRescue) return;', 'if (!CanRescue || Party != null) return;')
    change('Adventure/WorldDriver.cs','if (AtQuay || TravelOpen || game.Trail.Active',
           'if (Party != null || AtQuay || TravelOpen || game.Trail.Active')
    change('Adventure/WorldDriver.cs','if (blocked) { Freeze(); return; }',
           'if (blocked || Party != null && !Party.MayWalk) { Freeze(); return; }')
    change('Adventure/WorldDriver.cs','else if (Motion.Frame.State != "idle") Motion.Reset();',
           'else if (Motion.Frame.State != "idle") Motion.Reset();\n            Party?.Track();')
    change('Adventure/QuayHud.cs','Panel(276,194,728,320);','''if (world.Party != null)
                note = south ? "双人远征 · 两席确认后前往候钟埠。" : home ? "两人同意后一起回镇，或退组独自返回。" :
                    "双人远征 · 两席到齐并确认后开战，首胜纪念各自领取。";
            Panel(276,194,728,320);''')
    for src in [*sorted((HERE/'Runtime').glob('*.cs')),*sorted((HERE/'J43').glob('*.cs.in'))]:
        dest = project/RT/'Adventure'/src.name.removesuffix('.in')
        meta = dest.with_name(dest.name+'.meta')
        need(not dest.exists() and not meta.exists(),dest)
        put(dest,src.read_text('utf-8-sig'))
        guid = hashlib.sha256(('dnf_pixel:P17:'+dest.name).encode()).hexdigest()[:32]
        put(meta,'fileFormatVersion: 2\nguid: '+guid+'\n')
    for dest,content in edits.items():
        dest.write_bytes(content.encode())
    return edits.keys()

if __name__ == '__main__':
    import sys
    print('P17 wired',len(wire(Path(sys.argv[1]).absolute())))
