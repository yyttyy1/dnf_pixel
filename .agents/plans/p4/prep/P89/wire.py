"""Save-only delta after P30/P74 and, from v13, P57. Use a fresh private Project."""
import argparse
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
PREP = HERE.parent
RT = Path('Assets/Campaign/Runtime')
ADV = RT/'Adventure'
GAME = ADV/'M4Game.cs'
ROSTER = RT/'Features/roster/ProfileRecovery.cs'
FOLDER = ADV/'CampaignDataFolder.cs'
UP = RT/'Features/side_adventures/AdventureUpgrade.cs'
SETTLE = ADV/'ExpeditionSettlement.cs'


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError('P89: missing/ambiguous ' + before[:80])
    return text.replace(before, after)


def upgrade(src, early):
    # Share P57's lock, byte-checked whole-tree copy and version publication, without
    # installing the later side game or giving V12 a reference to those classes.
    src = once(src, 'if (previous == "v" + target) return null;', '''if (target != ReaderVersion) throw new InvalidDataException("读取版本不符。");
            if (previous == "v" + target) { CheckHeaders(root, target); return null; }''')
    src = once(src, 'previous == null ? 12 : 99', 'previous == "v12" ? 12 : previous == null ? 11 : 99')
    src = once(src, 'using (Exclusive(name + ".lock"))', 'using (Exclusive(root + ".upgrade.lock"))')
    src = once(src, 'if (File.Exists(marker)) return;', '''if (target != ReaderVersion) throw new InvalidDataException("读取版本不符。");
            if (File.Exists(marker)) { CheckGeneration(root, target); return; }''')
    # P89 checks both copies with J20's existing future-header parser, even on reopen.
    a = src.index('            var roster = new CharacterRoster(root);')
    b = src.index('            var result = new List<string>();', a)
    src = once(src, src[a:b], '''            CheckHeaders(root, Math.Max(12, version));
            var roster = new CharacterRoster(root);
''')
    a = src.index('                foreach (string input in new[]')
    b = src.index('                var profile = roster.Preview', a)
    src = once(src, src[a:b], '')
    if early:
        src = once(src, 'using DnfPixel.SideAdventures;\n', '')
        if src.count('target < 13 || target > 15') != 2:
            raise ValueError('P57 version gate drift')
        src = src.replace('target < 13 || target > 15', 'target != 12')
        src = once(src, '''                SideStore.Read(profile, slot.Id, version);
                SideRequest.Load(file + ".side.pending", slot.Id, profile, version);
''', '')
    return src


def apply(project, version=15):
    if version not in range(11,16):
        raise ValueError('Expected V11–V15')
    # P88 preflights disposable paths, single links, existing contents and all additions.
    common = run_path(str(PREP/'P88/join.py'))
    c = common['Changes'](project)
    def read(key):
        return c.original(key).decode('utf8').replace('\r\n','\n')
    if read(GAME).count('CampaignDataFolder.Open(') != 1 or 'ValidateMigration()' not in read(ADV/'ExpeditionLedger.cs'):
        raise ValueError('Expected P30/P74')
    lines = (HERE/'Receipt.patch').read_text('utf8').splitlines(keepends=True)[3:]
    old = ''.join(row[1:] for row in lines if row[0]!='+')
    new = ''.join(row[1:] for row in lines if row[0]!='-')
    if read(SETTLE).count(new)!=1:
        c.replace(SETTLE,old,new)
    if version >= 13 and not all(read(GAME).count(m) == 1 for m in common['markers'](version)):
        raise ValueError('Expected matching P57 startup')
    if version < 13 and ('UpgradeAdventures(' in read(GAME) or c.original(UP) is not None):
        raise ValueError('Expected V11/12 without P57')
    if 'internal static partial class CampaignDataFolder' not in read(FOLDER):
        c.replace(FOLDER, 'internal static class CampaignDataFolder', 'internal static partial class CampaignDataFolder')
    # Extract the P74 validator, preserving its no-ACK and no-allocation behavior.
    src = read(FOLDER)
    start = src.index('                // Check inactive and archived seats')
    end = src.index('                foreach (string folder in new[] { old, original, working })', start)
    body = src[start:end]
    if 'var identities =' not in body or '.ValidateMigration();' not in body:
        raise ValueError('P74 migration validator drift')
    c.replace(FOLDER,body,'')
    body = body[body.index('                var identities ='):].replace('Path.Combine(working,','Path.Combine(root,')
    validator = '''        static void CheckExpeditionFiles(string root, CharacterRoster roster)
        {
''' + ''.join(line[4:] for line in body.splitlines(keepends=True)) + '        }\n\n'
    c.replace(FOLDER,'        static void Ready(string root)',validator+'        static void Ready(string root)')
    c.replace(FOLDER,'            // J25 may initiate', '            CheckHeaders(root, ReaderVersion);\n            // J25 may initiate')
    c.replace(FOLDER,'                    Inspect(editor);','                    if (Inspect(editor).Length != 0) CheckHeaders(editor, ReaderVersion);')
    c.replace(FOLDER,'                    // After a committed migration', '''                    if (Directory.GetFileSystemEntries(user, Name + ".before-v*").Length != 0)
                        throw new InvalidOperationException("发现版本迁前备份，请先恢复完整存档，暂不新建或重新迁入。");
                    // After a committed migration''')
    c.replace(ROSTER, 'static bool Newer(byte[] data)', 'internal static bool Newer(byte[] data, int supported = SaveEnvelope.CurrentVersion)')
    guard = 'if (catalog != null && observed != CurrentFile())'
    c.replace(RT/'Progression/ProfileStorage.cs',guard,
              'DnfPixel.Adventure.CampaignDataFolder.CheckSaveWriter(SavePath);\n                '+guard)
    for t in ('n','d'):
        c.replace(ROSTER, t+' > SaveEnvelope.CurrentVersion', t+' > supported')
    code = (HERE/'Runtime/ArchiveFence.cs').read_text('utf8')
    c.asset(ADV/'ArchiveFence.cs',once(code,'ReaderVersion = 15;',f'ReaderVersion = {version};').encode(),'P89')
    if version >= 12:
        original = (PREP/'P57/Integration/AdventureUpgrade.cs').read_text('utf8')
        if version == 12:
            c.asset(ADV/'AdventureUpgrade.cs',upgrade(original,True).encode(),'P89')
            c.replace(GAME,'string savePath = RosterSavePath();','string savePath = RosterSavePath();\n                '+common['markers'](12)[0])
            c.replace(GAME,'game.ShowSummit = OpenSummit;',common['markers'](12)[1]+'\n                game.ShowSummit = OpenSummit;')
        else:
            c.replace(UP,original,upgrade(original,False))
    return c.commit()


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project', type=Path)
    cli.add_argument('--version',type=int,default=15)
    args = cli.parse_args()
    print('P89 save delta:',len(apply(args.project,args.version)))
