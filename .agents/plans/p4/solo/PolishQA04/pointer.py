"""Check mouse navigation or the eight visible rewards on a fourth-build checkpoint."""
import argparse
import json
from pathlib import Path
import sys
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PolishQA04.verify import CASE, OUT, HERE, check, digest
from PolishQA import pointer as base
from PolishLookQA import fast

check(digest(Path(base.__file__)) == '73dbe1fbd8d4e0faf7740abd0b7824e2f9ffbcf32943d3cdaff518732078097b', 'navigation probe changed')
original = base.check_rewards
check(digest(Path(fast.__file__))=='4cd923ea5a17241c4665954458483ea054e45f9b9b23966a95995c748061f952', 'copy helper changed')


def branch(trial, run, info):
    # Only the QA copy's read-only texture stream is shared, never game data
    # from the original package. Each branch gets a fresh application identity.
    fast.ROOT = trial.parent
    return fast.from_trial(trial, run, info)


def slots(path):
    # On the 1280 x 720 first-boss panel, require visible ink in all three
    # disjoint regions per card. The item itself can vary with the loot roll.
    with Image.open(path) as shot:
        check(shot.size == (1280, 720), path)
        image = shot.convert('RGB')
    rows = []
    for i in range(8):
        x, y = 402 + (i % 4) * 166, 250 + (i // 4) * 73
        counts = {}
        for name, left, top, right, bottom in [('icon', 6, 16, 42, 52), ('tag', 47, 5, 157, 30), ('caption', 47, 30, 157, 63)]:
            crop = image.crop((x + left, y + top, x + right, y + bottom))
            bright = sum(max(px) >= 168 and min(px) >= 88 for px in crop.get_flattened_data())
            check(bright >= (40 if name == 'icon' else 80), ('missing reward', i, name, bright))
            counts[name] = bright
        rows.append(counts)
    return rows


def rewards(case, run, trial, info):
    original(case, run, trial, info)
    rows = slots(run/'extend-C1-04-clear.png')
    (run/'slots.json').write_text(json.dumps(rows, indent=2), encoding='utf8')
    manifest = run/'evidence.sha256'
    with manifest.open('a', encoding='utf8') as out:
        out.write(f"{digest(run/'slots.json')}  slots.json\n")
    print('PASS eight icons/tags/captions', digest(manifest), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', type=Path)
    parser.add_argument('raw')
    parser.add_argument('--rewards', action='store_true')
    args = parser.parse_args()
    trial = args.trial.absolute()
    check(trial.resolve(strict=True) == trial and trial.parent == OUT and trial.name.startswith('trial-'), trial)
    inputs = json.loads((trial/'inputs.json').read_bytes())
    check(inputs['runner'] == digest(HERE/'verify.py') and inputs['inputs'] == digest(CASE/'inputs.sha256'), 'wrong run')
    check(base.qa.TMP/inputs['case'] == CASE and inputs['raw'] == args.raw, 'wrong player')
    check((trial/'evidence.sha256').is_file(), 'first battle unfinished')
    base.check_rewards = rewards
    base.qa.prepare_player = lambda package,run,info: branch(trial,run,info)
    base.main()
