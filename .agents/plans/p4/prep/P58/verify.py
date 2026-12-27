"""Check archived evidence and exercise first-divergence localization with synthetic faults."""
import csv
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import sys
import tempfile

sys.dont_write_bytecode = True
from run import compare, HERE, rows, WORK


def require(ok, label):
    if not ok:
        raise ValueError(label)


def verify():
    manifest = HERE / 'evidence.sha256'
    for line in manifest.read_text(encoding='utf8').splitlines():
        pin, name = line.split('  ', 1)
        require(sha256((HERE / name).read_bytes()).hexdigest() == pin, name)
    path = HERE / 'evidence/trace.tsv'
    events = rows(path)
    require(len(events) == 306 and len({(r['case'], r['host']) for r in events}) == 24, 'case count')
    require(all(r['expected'] == r['actual'] and r['outcome'] == 'PASS' for r in events), 'unexpected result')
    require(WORK.resolve() == WORK, 'private path')
    WORK.mkdir(exist_ok=True)
    base = WORK / tempfile.mkdtemp(dir=WORK, prefix='diff-')
    for case, host, step, changed, target in [
        ('old-client', '0', '2', 'accepted', 'E2:ExpeditionWire.Hello'),
        ('after-save', '0', '10', 'FirstWin', 'J29:ExpeditionSettlement.Resume'),
        ('late', '1', '16', 'False', 'E2:ExpeditionWire.Apply')]:
        subset = [r.copy() for r in events if r['case'] == case and r['host'] == host]
        fixture = base / (case + '.tsv')
        def save():
            with fixture.open('w', encoding='utf8', newline='') as dst:
                writer = csv.DictWriter(dst, fieldnames=events[0].keys(), delimiter='\t')
                writer.writeheader()
                writer.writerows(subset)
        save()
        require(compare(fixture, case, host) == 0, case)
        subset[int(step)-1].update(actual=changed, outcome='FAIL')
        subset.pop()  # A later missing row must not mask the first divergence.
        save()
        result = StringIO()
        with redirect_stdout(result):
            status = compare(fixture, case, host)
        output = result.getvalue()
        require(status == 1 and output.startswith('FIRST ' + target + ' ') and
                f"'step': '{step}'" in output and output.rstrip().endswith(f'--case {case} --host {host}'), case)
        print('PASS injected', case, host, step, changed, '->', target)
    print('PASS archive, 24 cases / 306 observations; synthetic traces:', base)


if __name__ == '__main__':
    verify()
