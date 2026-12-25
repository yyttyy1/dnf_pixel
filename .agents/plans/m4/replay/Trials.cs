using System;
using System.Collections.Generic;
using System.Linq;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace M4.Replay
{
    public sealed class Tape
    {
        public required long seed { get; init; }
        public required Room[] rooms { get; init; }
    }

    public sealed class Room
    {
        public required int layer { get; init; }
        public required string preset { get; init; }
        public string craftWeapon { get; init; }
        public required string expect { get; init; }
        public required InputRun[] inputs { get; init; }

        public IEnumerable<CombatCommand> Commands()
        {
            foreach (var run in inputs)
            {
                if (run.ticks < 1 || run.ticks > 36000 || run.x < -1 || run.x > 1 || run.y < -1 || run.y > 1)
                    throw new ArgumentException($"layer={layer}: invalid duration/direction");
                if (run.press is not (null or "BasicAttack" or "Chase" or "Break" or "Guard" or "Jump"))
                    throw new ArgumentException($"layer={layer}: unknown action {run.press}");
                // A button edge lasts one tick; holding a direction spans the entire run.
                yield return new CombatCommand(run.x, run.y, run.press == "BasicAttack", run.press == "Chase",
                    run.press == "Break", run.press == "Guard", run.press == "Jump");
                for (int i = 1; i < run.ticks; i++) yield return new CombatCommand(run.x, run.y);
            }
        }
    }

    public sealed class InputRun
    {
        public required int ticks { get; init; }
        public int x { get; init; }
        public int y { get; init; }
        public string press { get; init; }
    }

    // No path, ProfileStorage or player profile, even if a save transaction is requested.
    sealed class MemoryStore : IProfileStore
    {
        GameProfile current;
        public string Description => "in-memory replay";
        public ProfileLoad Load() => new ProfileLoad {
            Status = current == null ? ProfileLoadStatus.New : ProfileLoadStatus.Current,
            Profile = current?.Clone()
        };
        public void Save(GameProfile profile)
        {
            ProfileCodec.Validate(profile);
            current = profile.Clone();
        }
        public void MoveToTrash() => throw new NotSupportedException();
    }

    // Future content can bind its own route, equipment schema and success checks here.
    public interface IReplayRoute
    {
        AdventureSession Enter(ProgressionService service, Room room);
        object Loadout(ProgressionService service);
        void CheckResult(AdventureSession session, ProgressionService service, Room room);
    }

    public sealed class Trials : IReplayRoute
    {
        static void Require(ProgressionResult result)
        {
            if (!result.Ok) throw new InvalidOperationException($"{result.Code}: {result.Message}");
        }

        public AdventureSession Enter(ProgressionService service, Room room)
        {
            Require(service.SwitchPreset(room.preset));
            if (room.craftWeapon != null)
            {
                var crafted = service.Craft(room.craftWeapon, $"craft:{room.layer}");
                Require(crafted);
                var id = crafted.Item.instanceId;
                var enhanced = service.Enhance(id, service.Profile.seed, $"enhance:{room.layer}");
                Require(enhanced);
                if (!enhanced.EnhancementSucceeded) throw new InvalidOperationException(enhanced.Message);
                Require(service.Equip(id, "weapon"));
            }
            var session = new AdventureSession(service.Catalog.Config, service, enableEnemyAi: true);
            if (!session.Enter(room.layer, out string reason)) throw new InvalidOperationException(reason);
            return session;
        }

        public object Loadout(ProgressionService service)
        {
            var profile = service.Profile;
            var preset = CombatBuildFactory.ActivePreset(profile);
            return new[] { "weapon", "top", "boots", "accessory" }
                .Where(slot => preset.Get(slot) != null).ToDictionary(slot => slot, slot => {
                    var item = CombatBuildFactory.Find(profile, preset.Get(slot));
                    if (item == null || service.Catalog.Item(item.itemId).slot != slot)
                        throw new InvalidOperationException($"Invalid reference in {preset.id}/{slot}");
                    return $"{item.itemId}+{item.enhancement}";
                });
        }

        public void CheckResult(AdventureSession session, ProgressionService service, Room room)
        {
            if (room.expect is not ("RoomCleared" or "Completed") || session.Battle.Phase.ToString() != room.expect ||
                session.RewardBlocked || session.LastReward == null || !service.Profile.claimedRewards.Contains("floor:" + room.layer))
                throw new InvalidOperationException($"layer={room.layer} expected {room.expect} + settled reward, " +
                    $"got {session.Battle.Phase}: {session.LastMessage}");
        }
    }
}
