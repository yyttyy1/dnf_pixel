"""Install the chapter room candidate in an isolated M4 rehearsal tree only."""
from pathlib import Path
import argparse

HERE = Path(__file__).resolve().parent
CHAPTER = HERE.parent / 'chapter-encounters'


def install(tree):
    tree = Path(tree).resolve(strict=True)
    if not tree.is_relative_to(HERE.parent) or len(tree.relative_to(HERE.parent).parts) < 2:
        raise ValueError('Expected a private .agents/plans/m4/<task>/<run> directory')

    def edit(name, replacements):
        path = tree / name
        text = path.read_text(encoding='utf-8')
        for before, after in replacements:
            if text.count(before) != 1:
                raise ValueError(f'{name}: review patch anchor {before!r}')
            text = text.replace(before, after)
        return text

    build = (HERE / 'rooms.mjs').read_text(encoding='utf-8')
    combat = 'Assets/Scripts/Combat/'
    output = {
        'Tools/export-config.mjs': edit('Tools/export-config.mjs', [
            ('function buildConfig() {', build + '\nfunction buildConfig() {'),
            ('const worldRoutes = buildWorldRoutes(worldAreas, worldInteractables);',
             'const worldRoutes = buildWorldRoutes(worldAreas, worldInteractables);\n'
             '  const chapterRooms = buildChapterRooms(enemies, dungeons, worldAreas, worldRoutes);'),
            ('    worldAreas, worldInteractables, worldRoutes,', '    worldAreas, worldInteractables, worldRoutes, chapterRooms,'),
            ('    worldRoutes: config.worldRoutes,', '    worldRoutes: config.worldRoutes,\n    chapterRooms: config.chapterRooms,'),
        ]),
        combat + 'CombatConfig.cs': edit(combat + 'CombatConfig.cs', [
            ('public DungeonRoomDefinition[] dungeons;', 'public DungeonRoomDefinition[] dungeons;\n'
             '        public ChapterRoomDefinition[] chapterRooms;'),
        ]),
        combat + 'BattleSimulation.cs': edit(combat + 'BattleSimulation.cs', [
            ('public sealed class BattleSimulation', 'public sealed partial class BattleSimulation'),
            ('CurrentRoomName => Room == 0', 'CurrentRoomName => encounter != null ? encounter.name : Room == 0'),
            ('            Room = 0;', '            encounter = null;\n            Room = 0;'),
            ('            Room = room;', '            encounter = null;\n            Room = room;'),
            ('public void RetryRoom()\n        {', 'public void RetryRoom()\n        {\n            if (encounter != null) ElapsedMs = 0;'),
            ('if (Room + 1 >= RoomCount)', 'if (encounter != null || Room + 1 >= RoomCount)'),
            ('            if (Room == 0)', '            if (encounter != null) enemies = SpawnEncounter();\n            else if (Room == 0)'),
            ('0, X, Y, Room.ToString());', '0, X, Y, encounter?.nodeId ?? Room.ToString());'),
        ]),
    }
    for src, name in [
        (HERE / 'ChapterRoom.cs', combat + 'ChapterRoom.cs'),
        (HERE / 'ChapterGate.cs', 'Assets/Scripts/World/ChapterGate.cs'),
        (HERE / 'ChapterRoom.csv', 'Config/ChapterRoom.csv'),
        (CHAPTER / 'chapter1-encounters.csv', 'Config/ChapterEncounter.csv'),
        (CHAPTER / 'chapter1-route-rewards.csv', 'Config/ChapterRouteStep.csv'),
    ]:
        if (tree / name).exists():
            raise FileExistsError(name)
        output[name] = src.read_text(encoding='utf-8-sig')
    for name in output:
        path = tree / name
        if path.resolve() != path or (path.exists() and path.stat().st_nlink > 1):
            raise ValueError(f'Expected private regular file: {name}')
    for name, text in output.items():
        (tree / name).write_text(text, encoding='utf-8', newline='\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tree', type=Path)
    install(parser.parse_args().tree)
