"""Isolated Win64 digits preview. Use the original polish pipeline, never run the Player."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import re
import shutil
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / 'PolishBuild'))
import polish
from polish import check, digest, output, rows


RUN = 'run-polish03'
CASE = polish.OUT / RUN
polish.HERE = HERE
polish.JOIN = HERE.parent / 'PolishJoin03'
polish.LABEL = '数字外观'
STYLES = ('晷刻', '霜棱', '星裂', '炽锋', '珠露', '街机')
RUNTIME = 'Assets/Campaign/Runtime/'
FORMS = RUNTIME + 'Features/report/ArtDigitForms.cs'
FEATURES = (FORMS, RUNTIME + 'Progression/DigitStyles.cs', RUNTIME + 'Progression/ProfileCodec.cs',
            RUNTIME + 'Features/report/ReportHud.cs', RUNTIME + 'Features/Market/DigitShopHud.cs',
            RUNTIME + 'Features/Market/CharacterView.cs', RUNTIME + 'Features/Market/ShopHud.cs')
CALLS = ('ArtDigits::Draw', 'ArtDigits::Dispose', 'ArtDigits::Preview', 'ArtDigits::Paint',
         'DigitStyles::Current', 'DigitStyles::Equip', 'DigitStyles::Buy', 'DigitStyles::Validate',
         'M4Game::OpenDigitShop', 'M4Game::DrawDigitShop',
         'M4Game::ReviewDigitGift', 'M4Game::BuyDigitGift')
original_handout = polish.handout
original_inspect = polish.inspect


def inspect(approved):
    changes = original_inspect(approved)
    check(set(FEATURES) <= changes.keys(), ('Missing feature files', set(FEATURES) - changes.keys()))
    glyphs(polish.JOIN / 'overlay')
    return changes


def glyphs(root):
    masks = re.findall(r'"([01]{54})"', (root / polish.DIGITS).read_text(encoding='utf-8-sig'))
    forms = re.findall(r'"([.#*+]{216})"', (root / FORMS).read_text(encoding='utf-8-sig'))
    check(len(masks) == 12 and len(forms) == 12 * (len(STYLES) - 1), 'Missing digit glyphs')
    masks.extend(forms)
    rows = [tuple(masks[i:i+12]) for i in range(0, len(masks), 12)]
    check(len(set(rows)) == len(STYLES) and all(len(set(row)) == 12 for row in rows),
          'Duplicate glyph or style')
    return masks


def handout(folder, label):
    original_handout(folder, label)
    first = folder / '开始游戏.txt'
    text = first.read_text(encoding='utf-8-sig')
    marker = '切换战斗界面\n'
    check(text.count(marker) == 1, first)
    digits = '''切换伤害数字
  在暮铃镇按 P 打开角色页，再按 X。也可以按 B 打开商店，再按三次 X 到「随机道具」。
  用方向键预览，按 Z 启用已拥有的外观。「晷刻」和「霜棱」免费，换装只改变数字的样子。
  想收集其他外观，按 C 查看伤害数字随机礼包。按 Z 确认，或按 Esc 取消。
  每份 20 金币，从尚未拥有的外观中等概率开出一款，不重复。开出后再按 Z 即可启用。

'''
    first.write_text(text.replace(marker, digits + marker), encoding='utf-8-sig')
    with (folder / '玩法说明.txt').open('a', encoding='utf8') as f:
        f.write('在城镇按 P，再按 X 预览伤害数字，按 Z 启用。伤害数字随机礼包在商店「随机道具」页。\n')


def digit_report(dll, project):
    code = dll.read_bytes()
    for label in (*STYLES, '随机道具', '数字随机礼包'):
        check(label.encode('utf-16le') in code, 'Missing ' + label)
    masks = glyphs(project)
    for i, mask in enumerate(masks):
        check(mask.encode('utf-16le') in code, ('Missing compiled glyph', STYLES[i // 12], i % 12))
    il = polish.walk.il(dll)[0]
    calls = {name: il.count(name.encode() + b'(') for name in CALLS}
    check(all(calls.values()), ('Compiled feature disconnected', calls))
    return dict(dll=digest(dll), styles=STYLES, glyphs=len(masks), calls=calls)


def validate(case, approved):
    # The parent and overlay validators inspect the same read-only DLL multiple times.
    polish.walk.il = lru_cache(maxsize=8)(polish.walk.il)
    report = digit_report(output(case) / polish.DLL, case / 'Project')
    report['raw'] = digest(case / 'raw.sha256')
    check(report['dll'] == rows(case / 'raw.sha256')[polish.DLL], 'Player assembly drift')
    (case / 'digits.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf8')
    print('Compiled digits verified:', report, flush=True)
    polish.validate(case, approved)
    evidence = case / 'validated.json'
    locked = json.loads(evidence.read_bytes())
    locked['digits.json'] = digest(case / 'digits.json')
    evidence.write_text(json.dumps(locked, indent=2), encoding='utf8')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('prepare', 'inspect', 'build', 'verify', 'restore', 'publish'))
    cli.add_argument('run', choices=(RUN,))
    cli.add_argument('--approved', help='SHA-256 of PolishJoin03/SHA256SUMS')
    cli.add_argument('--qa', type=Path, help='Accepted real capture directory')
    args = cli.parse_args()
    check(CASE.resolve() == CASE, CASE)
    if args.action not in ('prepare', 'restore'):
        check(re.fullmatch('[0-9a-f]{64}', args.approved or ''), 'Missing approved SHA-256')
    polish.inspect = inspect
    if args.action == 'prepare':
        polish.prepare(CASE)
    elif args.action == 'inspect':
        inspect(args.approved)
    elif args.action == 'build':
        polish.assemble(CASE, args.approved)
        polish.walk.compile_player(CASE)
        print('raw.sha256', digest(CASE / 'raw.sha256'), flush=True)
        validate(CASE, args.approved)
    elif args.action == 'verify':
        validate(CASE, args.approved)
    elif args.action == 'restore':
        polish.OUT = CASE
        polish.restore(CASE)
    elif args.action == 'publish':
        check(args.qa and 'digits.json' in json.loads((CASE / 'validated.json').read_bytes()),
              'Accepted capture directory and digit verification required')
        polish.handout = handout
        polish.publish(CASE, args.approved, args.qa)
        shutil.copyfile(CASE / 'digits.json', HERE / 'proof' / RUN / 'digits.json')


if __name__ == '__main__':
    main()
