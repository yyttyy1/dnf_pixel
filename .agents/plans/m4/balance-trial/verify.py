"""Replay M4 journeys, then probe TrialGate on the resulting test profiles in a private tree."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
JOURNEY = HERE.parent / 'journey'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def check(ok, message):
    if not ok:
        raise ValueError(message)


def assemble(tree):
    base = runpy.run_path(str(JOURNEY / 'verify.py'))['assemble'](tree)
    # Only the test launcher in our private tree changes. Keep every combat and journey input intact.
    launcher = tree / 'Run.ps1'
    script = launcher.read_text(encoding='utf-8-sig')
    for prior, next_ in [("-ne 'journey'", "-ne 'balance-trial'"), ('Expected journey/', 'Expected balance-trial/'),
                         ('"$PSScriptRoot/Trace.cs"', '"$PSScriptRoot/Trace.cs", "$PSScriptRoot/Balance.cs"')]:
        check(script.count(prior) == 1, 'Review journey runner: ' + prior)
        script = script.replace(prior, next_)
    script += '''
$variants = Import-Csv -LiteralPath "$PSScriptRoot/Variants.csv"
[M4.Balance.Probe]::Run($PSScriptRoot, [M4.ClaimPrototype.RewardRow[]]$ledger,
    [DnfPixel.World.RegionLink[]]$regions, [DnfPixel.World.NodeLink[]]$nodes,
    [M4.SoloTrial.TrialRules]$rules, [M4.SoloTrial.Cue[]]$cues, [M4.Balance.Variant[]]$variants)
'''
    launcher.write_text(script, encoding='utf-8', newline='\n')
    for name in ('Balance.cs', 'Variants.csv'):
        (tree / name).write_bytes((HERE / name).read_bytes())
    return base


def table(rows):
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-report', action='store_true', help='refresh balance-trial outputs only')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='run-', dir=HERE) as temp:
        tree = Path(temp).resolve()
        check(tree.parent == HERE, 'Expected private run tree')
        stamp = assemble(tree)
        env = dict(os.environ, TEMP=temp, TMP=temp, TMPDIR=temp)
        subprocess.run(['pwsh', '-NoProfile', '-File', 'Run.ps1'], cwd=tree, env=env, check=True)
        result = read(tree / 'result.json')
        result['inputsSha256'] = stamp
        check(result['ok'] and result == read(JOURNEY / 'report.json'), 'Journey baseline drift: review upstream')
        metrics = read(tree / 'metrics.json')
    outputs = {file + '.csv': table(metrics.pop(name)) for file, name in
               [('stages', 'stages'), ('ranges', 'ranges'), ('mistakes', 'mistakes'),
                ('variant-results', 'variants'), ('retries', 'retries')]}
    metrics['journeyFingerprint'] = stamp
    outputs['report.json'] = json.dumps(metrics, ensure_ascii=False, indent=2) + '\n'
    for name, data in outputs.items():
        path = HERE / name
        if args.write_report:
            path.write_text(data, encoding='utf-8', newline='\n')
        else:
            check(path.is_file() and path.read_text(encoding='utf-8') == data, 'Review drift before --write-report: ' + name)
    print('PASS journey baseline, TrialGate', metrics['attempts'], 'attempts,', metrics['retryCount'], 'clean retries')


if __name__ == '__main__':
    main()
