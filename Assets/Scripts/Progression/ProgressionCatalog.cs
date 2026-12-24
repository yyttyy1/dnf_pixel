using System;
using DnfPixel.Combat;

namespace DnfPixel.Progression
{
    public sealed class ProgressionCatalog
    {
        public readonly CombatConfig Config;

        public ProgressionCatalog(CombatConfig config)
        {
            Config = config ?? throw new ArgumentNullException(nameof(config));
            if (config.progression == null || config.progression.Length == 0)
                throw new ArgumentException("M2 progression table is missing", nameof(config));
        }

        public CharacterLevelData Level(int level)
        {
            foreach (var row in Config.progression) if (row.level == level) return row;
            throw new ArgumentException($"Unknown character level: {level}");
        }

        public ItemDefinition Item(string id)
        {
            foreach (var item in Config.items ?? Array.Empty<ItemDefinition>())
                if (item.id == id) return item;
            throw new ArgumentException($"Unknown item: {id}");
        }

        public RecipeDefinition Recipe(string id)
        {
            foreach (var row in Config.recipes ?? Array.Empty<RecipeDefinition>())
                if (row.id == id) return row;
            throw new ArgumentException($"Unknown recipe: {id}");
        }

        public ModifierDefinition Modifier(string id)
        {
            foreach (var row in Config.modifiers ?? Array.Empty<ModifierDefinition>())
                if (row.id == id) return row;
            throw new ArgumentException($"Unknown modifier: {id}");
        }

        public DungeonRoomDefinition Dungeon(int layer)
        {
            foreach (var row in Config.dungeons ?? Array.Empty<DungeonRoomDefinition>())
                if (row.layer == layer) return row;
            throw new ArgumentException($"Unknown dungeon layer: {layer}");
        }

        public EnhancementDefinition Enhancement(int fromLevel)
        {
            foreach (var row in Config.enhancements ?? Array.Empty<EnhancementDefinition>())
                if (row.fromLevel == fromLevel) return row;
            throw new ArgumentException($"Unknown enhancement level: {fromLevel}");
        }
    }
}
