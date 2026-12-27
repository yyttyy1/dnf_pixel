using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;

namespace DnfPixel.Expedition
{
    public sealed class RaidBuildSeat
    {
        readonly CombatBuild build;
        readonly string[] skills;
        readonly GameProfile equipment;
        public readonly string PlayerId, ClassId, PresetId, Fingerprint;
        public CombatBuild Build => build.Clone();
        public string[] Skills => (string[])skills.Clone();
        public EquipmentPreset Preset => CombatBuildFactory.ActivePreset(equipment).Clone();
        public ItemInstance Equipped(string slot) => CombatBuildFactory.Find(equipment, Preset.Get(slot))?.Clone();
        public bool Reversed(string item) => equipment.echo.Reversed(PresetId, item);

        internal RaidBuildSeat(string playerId, string fingerprint, GameProfile snapshot, CombatBuild normalized)
        {
            PlayerId = playerId;
            Fingerprint = fingerprint;
            ClassId = snapshot.classId;
            PresetId = snapshot.activePresetId;
            equipment = snapshot;
            build = normalized;
            skills = snapshot.skillLoadout.Snapshot(normalized);
        }
    }

    // One instance per RunId, driven by the host's admission callback. The lock contains
    // immutable initial builds. Reconnect uses the live encounter, never a new combat object.
    public sealed partial class RaidBuildLock : IDisposable
    {
        readonly ProgressionCatalog shared, summoner;
        readonly string version, run;
        readonly RaidBuildSeat[] seats = new RaidBuildSeat[2];
        readonly ProgressionService[] services = new ProgressionService[2];
        readonly object gate = new object();
        bool closed, started;

        public RaidBuildLock(ProgressionCatalog catalog, string rulesVersion, string runId)
        {
            if (catalog == null || string.IsNullOrWhiteSpace(rulesVersion) || string.IsNullOrWhiteSpace(runId))
                throw new ArgumentException("房间缺少规则或局号");
            SummonGrowth.Project(catalog.Config, CharacterClassCatalog.Swordsman); // reject a seat-local staff catalog
            shared = catalog;
            summoner = new ProgressionCatalog(SummonGrowth.Project(catalog.Config, CharacterClassCatalog.Summoner));
            version = rulesVersion;
            run = runId;
        }

        public static string Pack(GameProfile profile) => RaidBuildWire.Pack(profile);

        static string Digest(string wire)
        {
            using var hash = SHA256.Create();
            return BitConverter.ToString(hash.ComputeHash(Encoding.ASCII.GetBytes(wire))).Replace("-", "").ToLowerInvariant();
        }

        RaidBuildSeat Project(string player, string digest, GameProfile p)
        {
            var rule = CampaignTables.Rules[0];
            if (p.level != rule.RequiredLevel) throw new ArgumentException($"远征需要 {rule.RequiredLevel} 级");
            if (!p.world.worldFlags.Contains("clear:" + rule.Clear)) throw new ArgumentException("请先击败第四章首领");
            if (!p.claimedRewards.Contains(rule.ClearReward)) throw new ArgumentException("第四章首胜尚未结算");
            if (!p.claimedRewards.Contains(rule.CloseReward)) throw new ArgumentException("请先完成第四章收尾");
            var catalog = p.classId == CharacterClassCatalog.Summoner ? summoner : shared;
            catalog.ValidateProgress(p);
            foreach (var item in p.inventory)
            {
                var def = catalog.Item(item.itemId);
                if (def.kind != "equipment" || (def.slot != "weapon" && item.enhancement != 0))
                    throw new ArgumentException("装备或强化部位不符");
            }
            var b = new CombatBuildFactory(catalog).Create(p);
            // Factory ignores unknown/overlevel unlocks for old saves. Admission must reject them.
            foreach (var id in p.unlockedSkills)
                if (!b.HasUnlockedSkill(id)) throw new ArgumentException("技能与本职等级不符");
            foreach (var token in catalog.Level(1).unlocks)
                if (token.StartsWith("skill.", StringComparison.Ordinal) && !b.HasUnlockedSkill(token.Substring(6)))
                    throw new ArgumentException("缺少本职基础动作");
            // Match TrialRoom.Enter exactly. In particular, the boot HP loss and defense are
            // normalized; the damage-taken penalty and every conditional trigger survive.
            b.maxHp = rule.MaxHp;
            b.maxMp = rule.MaxMp;
            b.attackScale = rule.AttackScale;
            b.damageReductionPercent = rule.Defense;
            return new RaidBuildSeat(player, digest, p, b);
        }

        static bool Invalid(Exception ex) => ex is ArgumentException || ex is FormatException ||
            ex is OverflowException || ex is IOException;

        public bool TryEnter(int seat, string playerId, string rulesVersion, GameProfile profile,
            out RaidBuildSeat entry, out string reason)
        {
            try { return TryEnterWire(seat, playerId, rulesVersion, Pack(profile), out entry, out reason); }
            catch (Exception e) when (Invalid(e)) { entry = null; reason = e.Message; return false; }
        }

        public bool TryEnterWire(int seat, string playerId, string rulesVersion, string wire,
            out RaidBuildSeat entry, out string reason)
        {
            lock (gate)
            {
                entry = null;
                if (closed || seat < 0 || seat >= seats.Length || string.IsNullOrWhiteSpace(playerId) ||
                    Encoding.UTF8.GetByteCount(playerId) > 128) { reason = "房间或席位无效"; return false; }
                if (version != rulesVersion) { reason = "远征规则版本不一致"; return false; }
                if (string.IsNullOrEmpty(wire) || wire.Length > RaidBuildWire.Limit || wire.Any(c => c > 127))
                { reason = "构筑格式无效"; return false; }
                var digest = Digest(wire);
                var original = seats[seat];
                if (original != null && original.PlayerId == playerId && original.Fingerprint == digest)
                { entry = original; reason = ""; return true; }
                if (started || original != null || seats[1 - seat]?.PlayerId == playerId)
                { reason = "席位或构筑已锁定"; return false; }
                try { entry = Project(playerId, digest, RaidBuildWire.Read(wire)); }
                catch (Exception e) when (Invalid(e))
                { reason = e is ArgumentException ? e.Message : "构筑无法读取"; return false; }
                wires[seat] = wire;
                seats[seat] = entry;
                reason = "";
                return true;
            }
        }

        // Optional owner-side hook: bind the local service before starting, on its game thread.
        // Using the existing adventure guard blocks saved equipment, seals, face and skill edits.
        public bool BindLocal(int seat, ProgressionService service)
        {
            lock (gate)
            {
                if (closed || started || seat < 0 || seat >= seats.Length || seats[seat] == null ||
                    service == null || services[seat] != null || service.ActiveAdventures != 0) return false;
                try { if (Digest(Pack(service.Profile)) != seats[seat].Fingerprint) return false; }
                catch (Exception e) when (Invalid(e)) { return false; }
                service.SetBattleActive(true);
                services[seat] = service;
                return true;
            }
        }

        public bool Seal(int count)
        {
            lock (gate)
            {
                if (closed || count < 1 || count > 2 || seats[0] == null || (seats[1] != null) != (count == 2)) return false;
                started = true;
                return true;
            }
        }

        public bool TryResume(int seat, string playerId, string runId, string fingerprint, out RaidBuildSeat entry)
        {
            lock (gate)
            {
                entry = null;
                if (closed || seat < 0 || seat >= seats.Length || runId != run || seats[seat] == null ||
                    seats[seat].PlayerId != playerId || seats[seat].Fingerprint != fingerprint) return false;
                entry = seats[seat];
                return true;
            }
        }

        public void Dispose()
        {
            lock (gate)
            {
                if (closed) return;
                closed = true;
                foreach (var service in services) service?.SetBattleActive(false);
                Array.Clear(services, 0, services.Length);
                Array.Clear(wires, 0, wires.Length);
                Array.Clear(seats, 0, seats.Length);
            }
        }
    }
}
