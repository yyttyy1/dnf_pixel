"""Private J30 overlays. Do not invoke older installers outside their own allow-lists."""
from pathlib import Path
from hashlib import sha256
import argparse
import importlib.util
import re
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parent
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-prep-p88'
RT = Path('Assets/Campaign/Runtime')
ADV = RT / 'Adventure'
GAME = ADV / 'M4Game.cs'


def module(path):
    source = PREP / path
    spec = importlib.util.spec_from_file_location(source.parent.name + '_' + source.stem, source)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def private(project):
    project = Path(project).absolute()
    if project.name != 'Project' or project.resolve(strict=True) != project or not project.is_relative_to(TMP):
        raise ValueError('Expected a private .agents/tmp/.../Project')
    if not re.fullmatch(r'p4-prep-p(?:8[3-9]|90)|p4-v1[345]-join', project.relative_to(TMP).parts[0]):
        raise ValueError('Not a private join workspace')
    if any((p / 'candidate.sha256').exists() for p in [project, *project.parents] if p.is_relative_to(TMP)):
        raise ValueError('Frozen copy')
    if not (project / ADV / 'QuayWorld.cs').is_file():
        raise ValueError('Expected J30/J44')
    return project


class Changes:
    def __init__(self, project):
        self.project = private(project)
        self.before, self.out = {}, {}

    def original(self, key):
        p = self.project / key
        if p not in self.before:
            if p.resolve() != p or p.is_symlink() or p.exists() and (not p.is_file() or p.stat().st_nlink != 1):
                raise ValueError(p)
            self.before[p] = p.read_bytes() if p.exists() else None
        return self.before[p]

    def replace(self, key, old, new):
        p = self.project / key
        raw = self.out.get(p, self.original(key))
        sep = b'\r\n' if b'\r\n' in raw else b'\n'
        token = old.encode().replace(b'\n', sep)
        if raw.count(token) != 1:
            raise ValueError(f'{key}: expected one anchor: {old}')
        self.out[p] = raw.replace(token, new.encode().replace(b'\n', sep))

    def new(self, key, data):
        if self.original(key) is not None or self.project / key in self.out:
            raise FileExistsError(key)
        self.out[self.project / key] = data

    def asset(self, key, data=None, source='P88', meta=None):
        if data is None:
            folder = self.project / key
            if folder.exists() or folder.resolve() != folder:
                raise FileExistsError(folder)
        else:
            self.new(key, data)
        guid = sha256(f'dnf_pixel:{source}:{key.as_posix()}'.encode()).hexdigest()[:32]
        props = 'folderAsset: yes\n' if data is None else ''
        self.new(Path(str(key) + '.meta'), meta or f'fileFormatVersion: 2\nguid: {guid}\n{props}'.encode())

    def commit(self):
        for p, original in self.before.items():
            if p.resolve() != p or (p.read_bytes() if p.exists() else None) != original:
                raise ValueError(f'Changed during preflight: {p}')
        for p, data in self.out.items():
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open('xb' if self.before[p] is None else 'wb') as f:
                f.write(data)
        return list(self.out)


def ferry(c):
    # P56 is allowed on this isolated owner copy. Stage edits before validating the other anchors.
    files = ['QuayWalk', 'WorldDriver', 'QuayTravel', 'QuayCanvas', 'QuayHud', 'CampaignHud', 'M4Game', 'QuayWorld']
    with tempfile.TemporaryDirectory(dir=c.project.parent, prefix='ferry-') as staging:
        root = Path(staging) / 'Project'
        (root / ADV).mkdir(parents=True)
        for file in files:
            key = ADV / (file + '.cs')
            (root / key).write_bytes(c.original(key))
        for path in module('P56/apply.py').apply(root):
            key = path.relative_to(root)
            if key.stem in files:
                c.out[c.project / key] = path.read_bytes()
            else:
                c.new(key, path.read_bytes())


def profiles(c):
    folder = ADV / 'CampaignDataFolder.cs'
    src = PREP / 'P30/Runtime/CampaignDataFolder.cs'
    if c.original(folder) is None:
        c.asset(folder, src.read_bytes(), meta=src.with_suffix('.cs.meta').read_bytes())
        c.replace(GAME, '''internal static string DataFolder => Path.GetFullPath(Path.Combine(Application.dataPath,
            Application.isEditor ? "../.agents/tmp/campaign-editor-save" : "../CampaignProfile"));''',
            'string DataFolder { get; set; }')
        c.replace(GAME, 'string savePath = RosterSavePath();', '''DataFolder = CampaignDataFolder.Open(Application.dataPath,
                    Application.isEditor ? null : Application.persistentDataPath, Application.isEditor, out string folderNotice);
                string savePath = RosterSavePath();''')
        c.replace(GAME, 'InitWardrobe();', 'InitWardrobe();\n                if (folderNotice != null) game.Message += "  " + folderNotice;')
    elif c.original(GAME).count(b'CampaignDataFolder.Open(') != 1:
        raise ValueError('P30 absent, already extended, or incompatible')
    # Consume both context-checked P74 hunks. Partial migration support would lose J29 receipts.
    patch = (PREP/'P74/Expedition.patch').read_text('utf-8-sig').split('--- a/')[1:]
    if len(patch) != 2:
        raise ValueError('P74 patch layout changed')
    if b'var roster = new CharacterRoster(working);' not in c.out.get(c.project/folder, c.original(folder)):
        patch.insert(0, (PREP/'P36/Integration.patch').read_text('utf-8-sig').split('--- a/')[-1])
    for key, hunk in zip(([folder] if len(patch) == 3 else []) + [folder, ADV/'ExpeditionLedger.cs'], patch):
        lines = hunk.splitlines(keepends=True)
        if lines[0].strip() != key.as_posix() or not lines[2].startswith('@@ ') or hunk.count('@@ ') != 1:
            raise ValueError('P74 context drift')
        old = ''.join(line[1:] for line in lines[3:] if line.startswith((' ', '-')))
        new = ''.join(line[1:] for line in lines[3:] if line.startswith((' ', '+')))
        current = c.out.get(c.project/key, c.original(key)).decode('utf8').replace('\r\n','\n')
        if current.count(new) == 1:
            continue
        c.replace(key, old, new)
    c.replace(folder, 'internal static class CampaignDataFolder', 'internal static partial class CampaignDataFolder')


def markers(v):
    return (f'CampaignDataFolder.UpgradeAdventures(DataFolder, config, {v});',
            f'CampaignDataFolder.MarkFirstCampaign(DataFolder, {v});',
            f'game.Sides = new DnfPixel.SideAdventures.SideStore(game.Service, RosterId, {v});')


def sides(c, version):
    upgrade, first, store = markers(version)
    c.replace(GAME, 'string savePath = RosterSavePath();', 'string savePath = RosterSavePath();\n                ' + upgrade)
    c.replace(GAME, 'game.ShowSummit = OpenSummit;', f'''{first}
                {store}
                if (game.Sides.Pending) game.Message = "支线纪念仍待领取，请确认重试。";
                game.ShowSummit = OpenSummit;''')
    c.replace(RT/'Features/roster/CharacterRoster.cs', 'string text = Encode(next, selected);',
              '''if (selected != Selected && File.Exists(SavePath(Selected) + ".side.pending"))
                    throw new InvalidOperationException("请先领取当前角色的支线纪念。");
                string text = Encode(next, selected);''')
    campaign = ADV / 'Campaign.cs'
    pending = 'HuntPending || EndingRetry' if b'Pending => HuntPending || EndingRetry' in c.original(campaign) else 'EndingRetry'
    c.replace(campaign, 'internal bool Pending => ' + pending, '''internal DnfPixel.SideAdventures.SideStore Sides;
        internal bool Pending => Sides?.Pending == true || ''' + pending)
    c.replace(campaign, 'if (EchoPending) { PayEcho(); return; }', '''if (EchoPending) { PayEcho(); return; }
            if (Sides?.Pending == true)
            {
                Sides.Retry();
                Message = Sides.PairPending ? "请重新连接原演武房主，核对双影凭据。" :
                    Sides.Pending ? "纪念尚未保存，确认重试。" : "纪念已收录。";
                return;
            }''')
    base = RT / 'Features/side_adventures'
    c.asset(base)
    for src in [*sorted((PREP/'P57/Runtime').glob('*.cs')), PREP/'P57/Integration/AdventureUpgrade.cs']:
        c.asset(base / src.name, src.read_bytes())


def keepsakes(c):
    c.replace(GAME, 'canvas = new TownCanvas();', '''canvas = new TownCanvas();
                canvas.ReadKeepsakes = CurrentKeepsakes;''')
    c.replace(ADV/'TownCanvas.cs', 'if (chapterDecor) UnityEngine.Object.Destroy(chapterDecor);',
              'ReleaseKeepsakes();\n            if (chapterDecor) UnityEngine.Object.Destroy(chapterDecor);')
    c.replace(RT/'Features/j09/LandmarkHud.cs', 'Layer(88, 510, LandmarkLayer(r, 3));',
              'Layer(88, 510, LandmarkLayer(r, 3));\n            DrawVoyageLamp(left, top, scale);')
    c.replace(RT/'Features/roster/RosterHud.cs', 'Label(412, 14, 458, roster.Get(rosterTarget).Name, rosterHeading);',
              'DrawKeepsakeName();')
    story = RT/'Features/story/StoryHud.cs'
    c.replace(story, 'if (storyIndex == index) return;', 'insert.Close();\n            if (storyIndex == index) return;')
    c.replace(story, 'Label(21, 11, 180, "暮铃镇志", title, 44);',
              '''var keepsakes = CurrentKeepsakes();
            DrawInsertButton(keepsakes);
            bool inserted = insert.Reading(keepsakes);''')
    c.replace(story, 'book.Pages[storyIndex].chapter == i', '!inserted && book.Pages[storyIndex].chapter == i')
    c.replace(story, 'int last = book.Pages.Count - 1;',
              'if (insert.Reading(keepsakes)) { DrawMistStory(); return; }\n            int last = book.Pages.Count - 1;')
    folder = RT/'Features/keepsake_display'
    c.asset(folder, source='P72')
    for src in sorted((PREP/'P72/Runtime').glob('*.cs')):
        c.asset(folder / src.name, src.read_bytes(), 'P72')
    c.asset(Path('Assets/Resources/TownV02/side_keepsakes.bytes'), (PREP/'P72/Art/keepsakes.png').read_bytes(), 'P72')


def common(project, version=15):
    if version not in (13, 14, 15):
        raise ValueError('Expected version 13, 14, 15')
    c = Changes(project)
    ferry(c)
    profiles(c)
    sides(c, version)
    keepsakes(c)
    return c.commit()


def bump(project, before, after):
    if (before, after) not in ((13, 14), (14, 15)):
        raise ValueError('Only sequential upgrades are supported')
    c = Changes(project)
    for old, new in zip(markers(before), markers(after)):
        c.replace(GAME, old, new)
    return c.commit()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('version', type=int, choices=[13,14,15])
    args = parser.parse_args()
    print('P88 public files:', len(common(args.project, args.version)))
