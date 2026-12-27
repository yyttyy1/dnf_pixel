"""Rehearse a no-op C1 release. Optional change labels select regressions, never alter the game."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
import impact
import rehearse as r
import rollback


def dump(path, data):
    with path.open('xb') as out:
        out.write((json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)+'\n').encode())


def unique(items):
    r.need(len(items)==len(dict(items)), 'duplicate JSON key')
    return dict(items)


def controls(doc, changes):
    rejected = []
    for key in ('source','rules','save','wire','build','lobby'):
        bad = deepcopy(doc)
        bad['baseline'][key] = 'wrong'
        rollback.reject('plan mismatch: baseline',lambda:impact.validate(bad, changes))
        rejected.append(key)
    for key in (*doc['cases'],'pending','required'):
        bad = deepcopy(doc)
        field = 'cases' if key in doc['cases'] else key
        items = bad[field][key] if field=='cases' else bad[field]
        items.pop()
        rollback.reject('plan mismatch: '+field,lambda:impact.validate(bad, changes))
        rejected.append('missing:'+key)
    return rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, help='P74 prepared/Project with adjacent candidate.sha256')
    parser.add_argument('--changes', nargs='+', choices=impact.ORDER, default=[])
    parser.add_argument('--check-plan', type=Path, help='require an exact independently regenerated case selection')
    parser.add_argument('--select-only', action='store_true', help='write only a test plan, without execution')
    args = parser.parse_args()
    doc = impact.plan(args.changes)
    if args.check_plan:
        impact.validate(json.loads(args.check_plan.read_bytes(), object_pairs_hook=unique), args.changes)
    r.need(r.WORK.resolve()==r.WORK, 'redirected work root')
    r.WORK.mkdir(exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=r.WORK,prefix='run-'))
    print(run, flush=True)
    dump(run/'selection.json', doc)
    if args.select_only:
        print('PLAN ONLY', {key:len(ids) for key,ids in doc['cases'].items()}, doc['pending'])
        return
    if args.project:
        src = args.project.absolute()
    else:
        prep = r.PREP/'P74/prepare.py'
        r.need(r.sha(prep)=='726425ae336bc7f29827832a7a03be2ffd24a614ec6808b3e3b7b5b1e4c38e9f', 'P74 builder changed')
        subprocess.run([sys.executable,'-B','-X','utf8',prep,'--out',run/'source'], check=True)
        src = run/'source/prepared/Project'
    source = r.inspect(src)
    r.need(source['rules_sha256']==impact.RULES, 'wrong rules')
    print('P20: verified', source['input_files'],source['source_sha256'],flush=True)
    report = dict(scope='offline-no-op', official=False, launchDefects=[], delta=[],
                  before=impact.BASE, after=impact.BASE, source=source, selection=r.sha(run/'selection.json'),
                  examples=impact.examples(), refused=controls(doc,args.changes), pending=doc['pending'])
    for name, job in [('C1-S',r.saves), ('C1-N',r.network), ('C1-U',r.cues)]:
        report[name] = job(src, run)
        print(name, report[name],flush=True)
    report['rollback'] = rollback.verify(run)
    report['coverage'] = impact.coverage(doc, run)
    r.need(report['coverage'].keys()==doc['cases'].keys(), 'missing required replay')
    report['compile'] = {name:r.sha(run/name/'compile.sha256') for name in ('p4-prep-p37/j26-controls','P58','P59')}
    r.need(r.inspect(src)==source and r.inputs()==r.DRIVERS, 'upstream changed')
    dump(run/'result.json',report)
    print('PASS offline rehearsal',r.sha(run/'result.json'),flush=True)


if __name__ == '__main__':
    main()
