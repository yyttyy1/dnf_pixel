"""Apply G02's narrow edits to an extracted campaign candidate. No Unity, no profile paths."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def apply(project):
    project = Path(project).resolve(strict=True)
    if project == HERE.parents[4]:
        raise ValueError('Use a J07 or test copy, not the live project')
    root = project / 'Assets/Campaign/Runtime/Progression'
    pending = {}

    def replace(name, before, after):
        path = root / (name + '.cs')
        text = pending[path] if path in pending else path.read_text(encoding='utf-8')
        if text.count(before) != 1:
            raise ValueError(f'Expected one G02 anchor in {name}: {before!r}')
        pending[path] = text.replace(before, after)

    replace('ProfileModels', '        public WorldState world = new WorldState();', '''        public WorldState world = new WorldState();
        public WeaponForgeState weaponForge = new WeaponForgeState();''')
    replace('ProfileModels', '                skillLoadout = skillLoadout,', '''                skillLoadout = skillLoadout,
                weaponForge = weaponForge.Clone(),''')
    replace('ProfileStorage', 'if (version < SaveEnvelope.CurrentVersion) catalog?.BackfillLegacySlots(profile);',
            'if (version <= 2) catalog?.BackfillLegacySlots(profile);')
    replace('ProfileStorage', '        public ProfileLoadStatus Status;', '''        public ProfileLoadStatus Status;
        internal string V3Payload;''')
    for message in ['version < SaveEnvelope.CurrentVersion', '"正式档不可用，已回退上一份可用备份：" + formalError']:
        line = '                    Message = ' + message
        replace('ProfileStorage', line, '                    V3Payload = version == 3 ? payload : null,\n' + line)
    replace('ProfileStorage', '        private ProfileLoad ReadCurrent()', '''        private V3Original pendingOriginal;

        internal ProfileLoad LoadForPlay()
        {
            var result = Load();
            if (result.V3Payload == null) return result;
            using (AcquireWriter())
            {
                pendingOriginal = new V3Original(SavePath, result.Status == ProfileLoadStatus.RecoveredBackup, result.V3Payload);
                result.Profile = pendingOriginal.WorkingCopy();
            }
            return result;
        }

        private ProfileLoad ReadCurrent()''')
    replace('ProfileStorage', '            using (AcquireWriter()) SaveCurrent(profile);', '''            using (AcquireWriter())
            {
                SaveCurrent(profile);
                pendingOriginal = null;
            }''')
    replace('ProfileStorage', '            if (!File.Exists(SavePath))\n            {', '''            pendingOriginal?.Verify();
            if (!File.Exists(SavePath))
            {''')
    replace('ProgressionService', '            var loaded = this.store.Load();',
            '            var loaded = this.store is ProfileStorage slot ? slot.LoadForPlay() : this.store.Load();')
    replace('LegacyBridge', '                bool Unpaid(string key)', '''                if (p.weaponForge.origin == ForgeOrigin.Pending) return true;
                bool Unpaid(string key)''')
    replace('LegacyBridge', '                return null;', '''                LegacyForge.Register(p, service.Catalog);
                return null;''')
    replace('ProgressionService', '        private void SaveCandidate(GameProfile candidate)\n        {', '''        private void SaveCandidate(GameProfile candidate)
        {
            LegacyForge.Reconcile(candidate, catalog);''')
    replace('ProfileCodec', 'public const int CurrentVersion = 3;', 'public const int CurrentVersion = 4;')
    replace('ProfileCodec', '            Validate(profile);\n            return "{"', '''            Validate(profile);
            if (profile.weaponForge.origin == ForgeOrigin.Pending)
                throw new ArgumentException("请先完成旧炉迁移");
            return "{"''')
    replace('ProfileCodec', r'                + ",\"world\":" + World(profile.world)', r'''                + ",\"weaponForge\":" + Forge(profile.weaponForge)
                + ",\"world\":" + World(profile.world)''')
    replace('ProfileCodec', '            if (version == 0) return DecodeV0(root);', '''            if (version == 0) return DecodeV0(root, LegacyForgeState(payload));''')
    replace('ProfileCodec', '            profile.unlockedFeatures = RequiredStrings(root, "features");', '''            profile.weaponForge = version < 4 ? LegacyForgeState(payload) : RequiredForge(root);
            profile.unlockedFeatures = RequiredStrings(root, "features");''')
    replace('ProfileCodec', '        private static GameProfile DecodeV0(Dictionary<string, object> root)\n        {\n            var profile = new GameProfile {', '''        private static GameProfile DecodeV0(Dictionary<string, object> root, WeaponForgeState forge)
        {
            var profile = new GameProfile {
                weaponForge = forge,''')
    replace('ProfileCodec', '            ValidateWorld(profile.world);', '''            ValidateWorld(profile.world);
            if (profile.weaponForge == null) throw new ArgumentException("Missing weapon forge");
            profile.weaponForge.Validate(profile);
            Unique(profile.weaponForge.requests, "forge request");''')
    anchor = '        private static string World(WorldState world)'
    replace('ProfileCodec', anchor, FORGE_CODEC + anchor)
    for name in ['LegacyForge.cs', 'V3Original.cs']:
        runtime = root / name
        if runtime.exists():
            raise ValueError('G02 runtime already installed')
        pending[runtime] = (HERE / 'Runtime/Progression' / name).read_text(encoding='utf-8')
    for path, text in pending.items():
        newline = '\r\n' if path.exists() and b'\r\n' in path.read_bytes() else '\n'
        path.write_bytes(text.replace('\n', newline).encode('utf-8'))


FORGE_CODEC = r'''        private static string Forge(WeaponForgeState f) =>
            "{\"level\":" + SaveJson.Number(f.level)
            + ",\"guaranteed\":" + (f.guaranteed ? "true" : "false")
            + ",\"salt\":" + SaveJson.Number(f.salt)
            + ",\"requests\":" + Strings(f.requests)
            + ",\"origin\":" + SaveJson.Number((int)f.origin)
            + ",\"ore\":" + SaveJson.Number(f.ore)
            + ",\"wood\":" + SaveJson.Number(f.wood)
            + ",\"shard\":" + SaveJson.Number(f.shard) + "}";

        private static WeaponForgeState LegacyForgeState(string payload)
        {
            // Reopening the same source (including failed migration retries) cannot reroll a forge.
            using (var sha = SHA256.Create())
                return new WeaponForgeState { origin = ForgeOrigin.Pending,
                    salt = BitConverter.ToInt64(sha.ComputeHash(Encoding.UTF8.GetBytes(payload)), 0) };
        }

        private static WeaponForgeState RequiredForge(Dictionary<string, object> root)
        {
            var row = Object(Required(root, "weaponForge"), "weaponForge");
            var origin = (ForgeOrigin)RequiredInt(row, "origin");
            if (origin == ForgeOrigin.Pending || !(Required(row, "guaranteed") is bool guaranteed))
                throw new ArgumentException("Invalid forge state");
            return new WeaponForgeState {
                level = RequiredInt(row, "level"), guaranteed = guaranteed,
                salt = RequiredLong(row, "salt"), requests = RequiredStrings(row, "requests"),
                origin = origin, ore = RequiredInt(row, "ore"), wood = RequiredInt(row, "wood"),
                shard = RequiredInt(row, "shard")
            };
        }

'''


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('python apply.py <extracted-project>')
    apply(sys.argv[1])
