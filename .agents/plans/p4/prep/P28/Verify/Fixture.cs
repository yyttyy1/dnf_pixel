using System.IO;
using System.Text.Json;
using DnfPixel.Combat;

namespace DnfPixel.SideHunts
{
    public sealed partial class HuntBattle
    {
        internal static readonly CombatConfig Fixture = JsonSerializer.Deserialize<CombatConfig>(
            File.ReadAllText("Assets/Data/Campaign.json"), new JsonSerializerOptions { IncludeFields = true });

        public HuntBattle(IElite elite, bool summoner) : this(elite, summoner, Fixture) { }
    }
}
