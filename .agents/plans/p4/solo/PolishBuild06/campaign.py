"""Isolated Win64 release of the shop, travel, reward and currency update."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = spec_from_file_location('v05', HERE.parent / 'PolishBuild05/combat.py')
v05 = module_from_spec(spec)
spec.loader.exec_module(v05)
digits, polish = v05.digits, v05.polish
check, digest, rows = polish.check, polish.digest, polish.rows
digits.HERE = polish.HERE = HERE
digits.RUN = 'run-polish06'
digits.CASE = polish.OUT / digits.RUN
polish.JOIN = HERE.parent / 'PolishJoin06'
polish.FILM = polish.build.TMP / 'polish-film06'
polish.LABEL = '暮铃集市'
PREVIOUS = 'da364d6d706520015d35a0de2d2ff1f6b5eb625ea17f59bd14a592c2f4bdfc15'
GUIDE = digits.handout
REQUIRED = {'ShopHud.cs', 'DigitShopHud.cs', 'M4Game.AuctionView.cs', 'BattleResultHud.cs',
            'GoldText.cs', 'MarketEconomy.cs', 'GateAtlas.cs', 'TownPortal.cs', 'TownWalkV02.cs', 'CampaignTown.cs',
            'TownFrames.cs', 'TownLook.cs'}
CALLS = ('GoldText::Format', 'GoldText::Short', 'MarketEconomy::WinGold',
         'M4Game::ShopCard', 'M4Game::ShopReview', 'M4Game::AuctionDialog',
         'M4Game::AuctionStepper', 'TownCanvas::DrawGate', 'M4Game::DrawGateAtlas', 'M4Game::ResultPurse')


def warm():
    # Only the unmodified seed, never a launch of the player. A warm editor
    # stores scripts for framework packages and reimports edits at build time.
    case = digits.CASE
    project = case / 'Project'
    worker = polish.build.worker
    check(case.resolve(strict=True) == case and project.resolve(strict=True) == project and
          digest(case / 'parent.sha256') == polish.PIN and
          not any((case / name).exists() for name in ('warm.log', 'inputs.sha256',
                  'offline.log', 'Project/Builds', 'Project/Temp/UnityLockfile')), 'Expected new seed')
    worker.process(project, worker.UNITY, ['-quit', '-disable-assembly-updater', '-projectPath', project,
        '-disablePackageManagerTraces', '-noanalytics', '-disableManagedDebugger',
        '-disableUnityConnect', '-disableUpdateCheck', '-silent-crashes'], case / 'warm.log', 3600)
    check(polish.inputs(case) == rows(case / 'parent.sha256'), 'Warm-up input drift')
    check((project / 'Library/ScriptAssemblies/DnfPixel.Campaign.dll').exists(), 'Warm-up did not compile')
    print('Parent package cache ready for overlay', flush=True)


def inspect(approved):
    changes = v05.check_digits(approved)
    prior = HERE.parent / 'PolishJoin05/SHA256SUMS'
    check(digest(prior) == PREVIOUS, 'Fifth overlay drift')
    files = {n.removeprefix('overlay/'): h for n, h in rows(prior).items()}
    delta = {n: h for n, h in changes.items() if files.get(n) != h}
    check(files.keys() <= changes.keys() and all(n.startswith(digits.RUNTIME) for n in delta),
          'Previous files removed or non-runtime changes')
    check(rows(polish.JOIN / 'delta.sha256') == delta, 'Mismatch against integrated changes')
    missing = REQUIRED - {Path(n).name for n in delta}
    check(not missing, ('Missing changes', sorted(missing)))
    print('Verified final town and economy files:', len(delta), flush=True)
    return changes


def button_report(il):
    # Follow both the interactive and disabled paths in the shipped assembly.
    paths = {'M4Game::ShopButton': ('M4Game::TownAction',),
             'M4Game::TownAction': ('TownFrames::Button', 'TownFrames::ButtonText'),
             'TownFrames::Button': ('TownFrames::ButtonText',),
             'TownFrames::ButtonText': ('TownFrames::DrawText',),
             'TownFrames::DrawText': ('TownFrames::FitText', 'TownFrames::ButtonTextLift'),
             'TownFrames::FitText': ('TownFrames::Measure', 'TownFrames::WrapPair', 'TownFrames::Ellipsis')}
    for caller, targets in paths.items():
        end = il.index(b'// end of method ' + caller.encode() + b'\n')
        body = il[il.rindex(b'.method', 0, end):end]
        for target in targets:
            check(target.encode() + b'(' in body, ('Button layout disconnected', caller, target))
    return paths


def report(dll, project):
    data = v05.report(dll, project)
    il = polish.walk.il(dll)[0]
    calls = {name: il.count(name.encode() + b'(') for name in CALLS}
    check(all(calls.values()), ('Missing compiled town or economy features', calls))
    data['town_calls'] = calls
    data['button_paths'] = button_report(il.replace(b'\r\n', b'\n'))
    end = il.index(b'// end of method ArtDigits::Advance')
    body = il[il.rindex(b'.method', 0, end):end]
    ratios = [float(v) for v in re.findall(rb'ldc\.r4\s+([0-9.]+)', body)]
    check(ratios == [11, 16] and b'Mathf::RoundToInt(' in body and
          il.count(b'ArtDigits::Advance(') >= 3, 'Incorrect damage spacing')
    data['pitch'] = {size: round(size * ratios[0] / ratios[1]) for size in (16, 19, 22)}
    return data


def handout(folder, label):
    GUIDE(folder, label)
    path = folder / '开始游戏.txt'
    text = path.read_text(encoding='utf-8-sig')
    lines = {
        '方向键移动，Z 互动，Esc 返回或暂停。鼠标可点菜单。':
            '方向键移动，Esc 返回或暂停。需要查看或调整键位时，打开「游戏设置 → 按键」。',
        '按 Z 启用已拥有的外观': '点「启用」换上已拥有的外观',
        '按 Z 确认，或按 Esc 取消。': '点「确认购买」，或按 Esc 取消。',
        '开出后再按 Z 即可启用。': '开出后可以直接启用。',
        '每份 20 金币': '每份 2,000 金币',
        '按 Z 或点「应用城景并返回」': '点「应用城景并返回」',
        '在南门按 Z 看路牌。只有一条推荐路线时直接按 Z；有多条时用 ↑ ↓ 选「山道入口」，按 Z 出发。':
            '向下走进南门的光圈，选「山道入口」出发。',
        '白石旁出现「接战」时按 Z': '在白石旁接战',
        '失败按 R 重试，或按 Z 回镇。': '失败按 R 重试，或选择回镇。',
        '胜利后按 Z 回镇，再按 Z 看南门路牌，选「公告栏 · 交巡山记录」按 Z。':
            '胜利后回镇，再次走进南门光圈，选「交巡山记录」。',
        '跟金点引路，到达后按 Z。': '沿金点前往目标。',
        '打开南门路牌': '走进南门光圈',
        '点「技能装配」或右侧的「技能 · 装配」': '点下方「技能装配」',
        '在南门选「终局试炼」': '走进南门光圈，点下方「山门条件」',
        '沿金点到南街阵，按 Z 后选「确认前往」': '沿金点到南街阵，选「确认前往」',
        '在双钟院按 Z 后选': '在双钟院选',
        '首次获胜后按 Z「确认首胜并回镇」': '首次获胜后选「确认首胜并回镇」',
        'I 背包：上下选物，左右翻阅详情，Z 切换装备和材料。':
            'I 背包：上下选物，左右翻阅详情，可切换装备和材料。',
        'B 商店：向桂婆婆买卖物品。V 分解机：':
            'B 商店：点击商品再选数量。左右增减，↑ 最大，↓ 复位到 1。\n'
            '    核实总价后确认，Esc 取消。按 X 切换货架。\n  V 分解机：',
        'O 拍卖行：购买、寄售或撤单。':
            'O 拍卖行：左右切换买入、寄售和撤单，上下选物，点击商品打开交易窗。\n'
            '    左右调整数量，寄售时按 ↓ 改单价。核实总价后确认，Esc 取消。',
        '左右调量，Z 放入报价': '左右调量后放入报价',
    }
    for old, new in lines.items():
        check(text.count(old) == 1, ('Guide source changed', old))
        text = text.replace(old, new)
    check('路牌' not in text and '每份 20 金币' not in text, 'Stale guide')
    path.write_text(text, encoding='utf-8-sig')
    brief = folder / '玩法说明.txt'
    text = brief.read_text(encoding='utf-8-sig').replace('预览伤害数字，按 Z 启用。', '预览和切换伤害数字。')
    brief.write_text(text, encoding='utf-8-sig')
    for doc in folder.glob('*.txt'):
        check('Z' not in doc.read_text(encoding='utf-8-sig'), ('Key hint outside settings', doc))


polish.prepare = v05.prepare
polish.inspect = digits.inspect = v05.inspect = inspect
digits.digit_report = report
digits.handout = handout


if __name__ == '__main__':
    if sys.argv[1:] == ['warm', digits.RUN]:
        warm()
    elif sys.argv[1:2] in (['stage'], ['compile']):
        v05.staged_build()
    else:
        digits.main()
