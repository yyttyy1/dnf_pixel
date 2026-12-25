"""Stage a fresh M4 world-join source copy; apply only to an isolated GM test tree."""
import argparse
import hashlib
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
TMP = HERE.parents[2] / 'tmp'
BASE = TMP / 'm4-play-world-join/Project'
DEV = '#if DEVELOPMENT_BUILD && !UNITY_EDITOR\n'
TARGETS = ('Adventure/Campaign.cs', 'Adventure/M4Game.cs', 'Adventure/CampaignHud.cs',
           'Progression/ProgressionService.cs', 'Input/InputRouter.cs')


def check(project):
    project = Path(os.path.abspath(project))
    parts = project.relative_to(TMP).parts
    if (len(parts) not in (2, 3) or parts[0] not in ('m4-gm-campaign', 'm4-gm-release-check', 'm4-gm-build') or
            (parts[0] == 'm4-gm-build' and len(parts) != 2) or
            (len(parts) == 3 and not parts[1].startswith('run-')) or parts[-1] != 'Project' or
            project.resolve() != project or (project/'Temp/UnityLockfile').exists()):
        raise ValueError('Use a fresh, private GM Project only: ' + str(project))
    return project


def checked(path):
    if path.resolve() != path or (path.is_file() and path.stat().st_nlink != 1):
        raise ValueError('Linked file or directory: ' + str(path))
    return path


def stage(project):
    project = check(project)
    project.mkdir(parents=True, exist_ok=False)
    copied = 0
    for name in ('Assets', 'Packages', 'ProjectSettings'):
        for src in sorted(checked(BASE/name).rglob('*')):
            if not checked(src).is_file():
                continue
            dest = checked(project/src.relative_to(BASE))
            dest.parent.mkdir(exist_ok=True, parents=True)
            with dest.open('xb') as stream:
                stream.write(src.read_bytes())
            copied += 1
    print('Staged', copied, 'files in', project)


def splice(src, anchor, block, *, replace=False):
    if src.count(anchor) != 1:
        raise ValueError('Expected a single anchor: ' + anchor)
    body = DEV + block + '\n'
    return src.replace(anchor, body + ('#else\n' + anchor + '\n#endif' if replace else '#endif\n' + anchor))


def install(project):
    scripts = check(project)/'Assets/Scripts'
    source = {}
    for name in TARGETS:
        raw = checked(scripts/name).read_bytes()
        if raw != (BASE/'Assets/Scripts'/name).read_bytes():
            raise ValueError('Expected an untouched world-join source: ' + name)
        source[name] = raw.decode('utf-8').replace('\r\n', '\n')

    campaign, game, hud, service, router = TARGETS
    source[service] = splice(source[service], '    public sealed class ProgressionService',
        '    public sealed partial class ProgressionService', replace=True)
    text = splice(source[campaign], '            Service = new ProgressionService(config, new ProfileStorage(path));',
        '            Service = new ProgressionService(config, new GmMemoryStore());', replace=True)
    text = splice(text, '        internal bool Cleared => Practice != null ? Practice.Passed : InTrial ? Trial.State == TrialState.Cleared : First.Active ?',
        '''        internal bool Cleared => GmPractice ? Battle.Phase == BattlePhase.RoomCleared || Battle.Phase == BattlePhase.Completed :
            Practice != null ? Practice.Passed : InTrial ? Trial.State == TrialState.Cleared : First.Active ?''', replace=True)
    text = splice(text, '            else if (First.Active) First.RetryRoom();',
        '            else if (GmPractice) Battle.RetryRoom();')
    text = splice(text, '            if (InTrial) { Trial.Tick(command); DrainTrial(); return; }',
        '            if (GmPractice) { TickGm(command); return; }')
    source[campaign] = splice(text, '            else route.ReturnToTown();', '''            else if (GmPractice)
            {
                GmPractice = false;
                Service.SetBattleActive(false);
                Message = "GM 练习结束 · 未结算";
            }''')

    text = splice(source[router], '            store = settingsStore ?? new InputSettingsStore();', '''            if (settingsStore == null)
            {
                Profile = InputProfile.CreateDefault();
                StatusMessage = "GM 临时键位 · 退出即清空";
                return;
            }''')
    text = splice(text, '        public string FilePath => store.FilePath;',
        '        public string FilePath => store?.FilePath ?? "";', replace=True)
    source[router] = splice(text, '            bool saved = store.Save(Profile);', '''            if (store == null)
            {
                Changed?.Invoke();
                return true;
            }''')

    text = splice(source[game], '''                game = new Campaign(config, Path.Combine(DataFolder, "save.json"));
                keys = new InputRouter(new InputSettingsStore(Path.Combine(DataFolder, "input.json")));''', '''                gm = new CampaignGm(config);
                game = gm.Game;
                keys = new InputRouter();''', replace=True)
    text = splice(text, '            world.Frame(Time.unscaledDeltaTime * 1000f, bindings.IsOpen || !focused);',
        '            if (GmFrame()) return;')
    source[game] = splice(text, '            if (game.Running) controls.SetPaused(true);',
        '            CancelGmAction();')

    text = splice(source[hud], '                if (controls.Paused) { PauseMenu(); return; }',
        '                if (DrawGm()) return;')
    text = splice(text, '                Label(38,28,312,game.Ended ? "旅程已完成" : "暮铃镇   /   铃庭环街",title);',
        '                if (Button(30,25,310,"GM 窗口  ·  临时角色",true)) { OpenGm(); return; }',replace=True)
    text = splice(text, '            else if (!game.InRoom && !game.Pending && Button(454,413,374,"保存并退出"))',
        '            else if (!game.InRoom && !game.Pending && Button(454,413,374,"丢弃临时角色并退出"))',replace=True)
    text = splice(text, '            Label(454,482,378,"战斗中退出仅保留已结算进度",small);',
        '            Label(454,482,378,"GM 测试角色 · 退出即清空",small);',replace=True)
    source[hud] = splice(text, '            Label(335,192,597,titleText,title);',
        '            if (game.GmPractice) titleText = game.Defeated ? "GM 练习失败" : "GM 练习完成";')

    for name in ('CampaignGm.cs', 'GmPreview.cs', 'GmHud.cs'):
        dest = 'Adventure/' + name
        if os.path.lexists(checked(scripts/dest)):
            raise ValueError('Existing GM file: ' + dest)
        source[dest] = (HERE/name).read_text(encoding='utf-8')
        if not source[dest].startswith(DEV) or not source[dest].rstrip().endswith('#endif'):
            raise ValueError('Missing build guard: ' + name)
    for name, text in source.items():
        data = text.encode('utf-8')
        checked(scripts/name).write_bytes(data)
        print(hashlib.sha256(data).hexdigest(), name)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--project', type=Path, required=True)
    cli.add_argument('--stage', action='store_true', help='Copy only Assets, Packages and ProjectSettings to a new project first')
    args = cli.parse_args()
    if args.stage:
        stage(args.project)
    install(args.project)
