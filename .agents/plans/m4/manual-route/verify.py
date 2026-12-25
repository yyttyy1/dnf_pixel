"""Short end-to-end checks through stdin, using only the process-private probe slot."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

from play import HERE, assemble, start


def check(ok, detail):
    if not ok:
        raise AssertionError(detail)


def smoke(tree):
    file = tree / 'probe.json'

    def visit(*lines):
        completed = start(tree, 'probe', input='\n'.join((*lines, 'Q', '')), capture_output=True,
                          encoding='utf-8', text=True, timeout=35)
        envelope = json.loads(file.read_text(encoding='utf-8'))
        check(envelope['version'] == 3, 'Expected v3')
        return completed.stdout, json.loads(envelope['payload'])

    _, initial = visit()
    before = file.read_bytes()
    output, after = visit('1', 'LIVE', 'X 121', *(['. 120'] * 18), 'R', 'B')
    check('时间未推进' in output and '2087 步' in output and '已重新挑战' in output and
          '0 步  我 (280,500) >  HP 100/100' in output.split('战败')[-1], 'Defeat/retry did not restore room')
    check(before == file.read_bytes() and initial == after, 'Loss or exit wrote a profile')
    print('PASS C1-01: invalid input, redirected LIVE fallback, defeat, retry, no writes')

    output, cleared = visit('1', '6 120', '6 14', 'S 110', *(['X 72'] * 4), '1', 'N')
    check('531 步' in output and cleared['level'] == 2 and cleared['claimedRewards'] == ['c1_c01_clear'],
          'Cancelling the report did not preserve the clear alone')
    output, prepared = visit('1', 'Y', 'W', '1', 'Y', 'E', '3', '2', 'N')
    check(prepared['level'] == 3 and prepared['world']['landmarkChoice'] == 'unselected' and
          prepared['inventory'][2]['itemId'] == 'tempered_blade' and
          prepared['presets'][0]['weapon'] == prepared['inventory'][2]['instanceId'], 'Workshop or cancelled repair')
    check({m['itemId']: m['quantity'] for m in prepared['materials']} ==
          {'iron_ore': 4, 'ash_wood': 4, 'bell_cord': 1}, 'Wrong resource spend')
    print('PASS fresh process: report confirmation, crafted and equipped sword, bridge cancelled')

    output, shortcut = visit('3', 'Y', '1', 'Y', '1', 'Y')
    check(shortcut['level'] == 8 and shortcut['encounterCounter'] == 1 and '经验 +690' in output and
          shortcut['world']['landmarkChoice'] == 'clock' and 'clear:C1-02' not in shortcut['world']['worldFlags'],
          'Shortcut credited an unplayed room')
    output, boss = visit('1', '6 120', '6 40', 'Z 1', *(['X 72'] * 7), '1', 'Y')
    check('打断' in output and '664 步' in output and 'C2-01' in output and boss['level'] == 10 and
          len(boss['claimedRewards']) == 9 and boss['encounterCounter'] == 2, 'Clock or chapter handoff')
    print('PASS C1-04: clock shortcut, bell, chapter close to Lv10, two real clears')

    output, mine = visit('1', '6 60', 'S 110', 'X 72', '6 61', '4X 72', '4 120', 'X 39', 'A 72')
    check('587 步' in output and mine['level'] == 13 and 'clear:C2-01' in mine['world']['worldFlags'] and
          'c2_q01_signal' not in mine['claimedRewards'], 'Missing post-battle delivery')
    output, final = visit('1', 'Y', 'K', 'F', '1', 'P', '3', 'P', '1', '1', 'B')
    check('矿灯架升起行车旗' in output and '尚未学会该技能' in output and '已切换 预设 C' in output and
          'C2-02' in output and final['level'] == 15 and final['encounterCounter'] == 3 and
          'c2_q01_signal' in final['claimedRewards'] and len(final['claimedRewards']) == 11, 'Delivery or presets')
    print('PASS C2-01: real clear, reopen and deliver to Lv15, locked skill, presets, enter/leave C2-02')


def handoff(tree):
    """Use the existing Journey runner to supply a real, finished profile to a fresh player process."""
    check(tree.parent == HERE and tree.name.startswith('run-'), 'Expected a private test tree')
    runpy.run_path(str(HERE.parent / 'journey/verify.py'))['assemble'](tree)
    # Restrict the copied test runner to this private directory; do not edit Journey.cs or its plan.
    runner = tree / 'Run.ps1'
    guard = "$run.Parent.Name -ne 'journey'"
    script = runner.read_text(encoding='utf-8-sig')
    check(script.count(guard) == 1, 'Review Journey runner confinement')
    runner.write_text(script.replace(guard, "$run.Parent.FullName -ne '" + str(HERE).replace("'", "''") + "'"),
                      encoding='utf-8')
    env = dict(os.environ, TMP=str(tree), TEMP=str(tree), TMPDIR=str(tree))
    subprocess.run(['pwsh', '-NoProfile', '-File', runner], cwd=tree, env=env, check=True, timeout=120)
    check(json.loads((tree / 'result.json').read_text(encoding='utf8'))['ok'], 'Upstream Journey failed')
    # Run.ps1 only compiles the game modules and four manual UI sources. No test pilot in this process.
    file = tree / 'probe.json'
    before = (tree / 'chase-record.json').read_bytes()
    file.write_bytes(before)
    result = start(tree, 'probe', input='E\n\nK\n\n1\n. 120\n. 120\n. 120\nR\nX\nB\nQ\n',
                   capture_output=True, text=True, encoding='utf-8', timeout=35)
    check('Lv.90' in result.stdout and 'Expired:Beat' in result.stdout and '已重新挑战' in result.stdout and
          '24/360' in result.stdout and file.read_bytes() == before, 'Trial handoff, retry or leave changed the profile')
    print('PASS Journey Lv90 -> manual TrialGate -> expire, retry, attack, leave with identical bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--handoff', action='store_true', help='Check the Lv90 Journey -> manual trial handoff instead')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE, prefix='run-') as tmp:
        private = Path(tmp).resolve()
        if args.handoff:
            handoff(private)
        else:
            assemble(private)
            smoke(private)
