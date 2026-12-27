"""C1 regression selection; a change label only picks tests, never declares a bug or a fix."""
import itertools

from rehearse import PIN, TOOLS, n, need, read, s, sha, u


ORDER = ('migration', 'protocol', 'prompts')
RULES = '0fea326d7b4bb6f22ee4fe811f0652d3bb97a90c109b460a36f911b607f9f096'
BASE = dict(source=PIN, rules=RULES, save=6, lobby='DuskHall1', build='0.9-J30', wire='E2')
EXTERNAL = {
    'migration': {'G12', 'J31', 'J45', 'user:upgrade-resume'},
    'protocol': {'G12', 'J31', 'J45', 'user:host-swap-rejoin'},
    'prompts': {'J31', 'J45', 'user:controls-telegraph'},
}


def catalog(saves, network, cues):
    ids = {
        'C1-S': {f"{r['route']}/{r['id']}": r['kind'] for r in read(saves)},
        'C1-N': {f"{r['case']}/host-{r['host']}": r['case'] for r in n.rows(network)},
        'C1-U': {f"{r['case']}/{r['mode']}": r['case'] for r in read(cues)},
    }
    need([len(v) for v in ids.values()] == [102, 24, 110], 'case catalog incomplete')
    return ids


REFERENCES = {'C1-S':s.HERE/'cases.csv', 'C1-N':n.HERE/'evidence/trace.tsv', 'C1-U':u.HERE/'Evidence/cases.csv'}
need(sha(REFERENCES['C1-U']) == (u.HERE/'Evidence/trace.sha256').read_text('utf8').split()[0], 'P59 cases drift')
CASES = catalog(*REFERENCES.values())


def plan(changes):
    need(len(set(changes))==len(changes) and set(changes)<=set(ORDER), 'invalid change set')
    # Empty delta exercises everything. Focused plans still include neighbouring paths.
    active = set(changes) or set(ORDER)
    migration, protocol, prompts = (label in active for label in ORDER)
    def affected(suite, kind):
        if suite == 'C1-S':
            return migration or (protocol and kind in ('echo', 'delivery')) or (prompts and kind in ('delivery', 'gap'))
        if suite == 'C1-N':
            return protocol or (migration and kind not in ('old-client','old-host','table','late')) or (
                prompts and kind in ('live','old-client','old-host','table','seat'))
        return prompts or (protocol and kind in ('tap', 'interrupt', 'perfect')) or (migration and kind=='road')
    chosen = {k: sorted(i for i,kind in cases.items() if affected(k,kind)) for k,cases in CASES.items()}
    return dict(format='P77-1', scope='offline-selection-only', baseline=BASE, drivers=TOOLS,
                changes=[k for k in ORDER if k in active and changes], cases=chosen,
                required=['P20:inventory','P20:rollback','P37:preserve-new'],
                pending=sorted(set.union(*(EXTERNAL[k] for k in active)) | {'J35', 'C1:actual-user-path'}))


def validate(doc, changes):
    expected = plan(changes)
    need(isinstance(doc, dict) and doc.keys()==expected.keys(), 'unexpected plan fields')
    for key in expected:
        need(doc[key]==expected[key], 'plan mismatch: '+key)


def coverage(doc, run):
    files = [run/'p4-prep-p37/j26-controls/cases.csv',run/'P58/trace.tsv',run/'P59/replay/cases.csv']
    actual = catalog(*files)
    for suite, path in zip(REFERENCES, files):
        need(sha(path)==sha(REFERENCES[suite]), 'wrong replay: '+suite)
    return {k:len(rows) for k,rows in actual.items() if set(doc['cases'][k])<=rows.keys()}


def examples():
    examples = {}
    for count in range(len(ORDER)+1):
        for group in itertools.combinations(ORDER,count):
            doc = plan(group)
            validate(doc, group)
            examples['+'.join(group) or 'empty'] = {k:len(v) for k,v in doc['cases'].items()}
    return examples
