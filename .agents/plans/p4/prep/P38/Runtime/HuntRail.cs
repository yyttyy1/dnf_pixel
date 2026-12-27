namespace DnfPixel.Combat
{
    public sealed partial class BattleSimulation
    {
        // The cart is fixed to its rail even while the core is exposed. Damage has
        // already resolved. Never push the chassis past its stop or lift it off the track.
        static bool OnHuntRail(CombatEnemy enemy) => enemy.Definition.id == "side_hunt_2";
    }
}
