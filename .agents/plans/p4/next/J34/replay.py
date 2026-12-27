"""Exercise J34 sources with offline adapters; keep every synthetic profile under p4-j34."""
import runpy
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from build import WORK, SOURCE, P74, p74, iso, tree, need, digest, json_bytes, base, CANDIDATE

FIXTURE = '47e37a27b23444d5d875a228ab4485ce53e12c11a087322dbf193d2666647047'


def pair(run, project, files):
    sys.path.insert(0, str(P74))
    loop = runpy.run_path(str(P74/'loopback.py'))
    # Use signed Fix fixture keys and J34 sources, including the already integrated Join.patch.
    stage = loop['stage']
    stage.__globals__.update(J30=SOURCE, PROBE=FIXTURE)
    dest = run/'pair'
    stage(dest, project, files)
    loop['exercise'](dest, False)
    need(all(files[k] == v for k,v in tree(dest/'Project').items() if k.endswith('.cs')), 'Pair source drift')
    return digest(dest/'run.log')


def main():
    p74['verify'](P74,P74/'evidence.sha256')
    project = iso.local(WORK/'Project')
    files = p74['index'](WORK/'candidate.sha256', CANDIDATE)
    need(tree(project) == files and len(files) == 1488, 'J34 drift')
    checks = runpy.run_path(str(P74/'verify.py'))
    run = Path(tempfile.mkdtemp(prefix='v-', dir=iso.local(WORK)))
    print('J34 replay:', run, flush=True)
    result = {'input':CANDIDATE, 'fixture':FIXTURE}
    for key in ['events','migration','journal','pair']:
        result[key] = (pair if key == 'pair' else checks[key])(run, project, files)
        print('PASS',key,result[key],flush=True)
    need(tree(project) == files and digest(WORK/'candidate.sha256') == CANDIDATE, 'Source drift')
    p74['inputs']()
    base.pins()
    (run/'results.json').write_bytes(json_bytes(result))
    print('PASS J34 replay:',run,flush=True)


if __name__ == '__main__':
    main()
