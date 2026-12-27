"""Continue a timed-out private build with the same verified imports. Run after the former editor exited."""
import argparse
import ctypes
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import tempfile

from build import OUT, PLAYER, check, digest, full, load, manifest, output, ready, worker


def resume(run, pin, inputs):
    case = OUT/run
    check(case.resolve(strict=True) == case and case.parent == OUT and run.startswith('run-'),case)
    project = case/'Project'
    log = case/'offline.log'
    check(digest(case/'inputs.sha256') == inputs and digest(case/'hub-candidate.sha256') == pin, 'Input mismatch')
    check(json.loads((case/'input.json').read_bytes())['pin'] == pin, 'Wrong source')
    check((project/'Library').is_dir() and not (case/'raw.sha256').exists(), 'Must be an unfinished import')
    text = log.read_text(encoding='utf8',errors='replace')
    pid = int(re.search(r'IPC stream "Upm-(\d+)"',text)[1])
    kernel = ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.OpenProcess.restype = ctypes.c_void_p
    handle = kernel.OpenProcess(0x100000,False,pid)
    if handle:
        kernel.CloseHandle(ctypes.c_void_p(handle))
        raise RuntimeError(f'Editor PID {pid} still exists')
    check(ctypes.get_last_error() == 87,'Could not verify editor shutdown')
    check('M4 player ready:' not in text and 'Aborting batchmode' not in text and 'error CS' not in text
          and 'Registered 19 packages' in text, 'Only for a timeout while importing or compiling')
    files = {p:s for s,p in (row.split('  ',1) for row in (case/'inputs.sha256').read_text(encoding='utf8').splitlines())}
    seen = set()
    for folder in ('Assets','Config','ProjectSettings','Packages','Tools'):
        for p in (project/folder).rglob('*'):
            check(not p.is_junction() and not p.is_symlink(), p)
            if p.is_file():
                seen.add(p.relative_to(project).as_posix())
    check(files.keys() <= seen, files.keys()-seen)
    for name in seen-files.keys():
        check(name.startswith('ProjectSettings/') and name.endswith('.asset'),name)
    def verify(item):
        name,sha = item
        if digest(project/name) != sha:
            check(name == 'Packages/packages-lock.json' or name.startswith('ProjectSettings/') or
                  name.endswith('.meta'), name)
            return name
    with ThreadPoolExecutor(max_workers=8) as pool:
        auto = list(filter(None,pool.map(verify,files.items())))
    print('Validated',len(files),'inputs; Unity regenerated',len(auto),'metadata/settings',flush=True)
    full.source(project)
    archive = Path(tempfile.mkdtemp(dir=case,prefix='timeout-'))
    check(archive.resolve() == archive and project.resolve() == project,archive)
    (archive/'metadata.json').write_text(json.dumps(auto,indent=2),encoding='utf8')
    for file in (project/'Temp/UnityLockfile',project/'Builds',log):
        if file.exists():
            dest = archive/file.name
            check(file.resolve() == file and file.is_relative_to(case) and dest.resolve() == dest
                  and dest.is_relative_to(archive) and not dest.exists(), file)
            file.rename(dest)
    worker.process(project,worker.UNITY,['-quit','-disable-assembly-updater','-projectPath',project,
        '-executeMethod','BuildCampaign.Build','-disablePackageManagerTraces','-noanalytics',
        '-disableManagedDebugger','-disableUnityConnect','-disableUpdateCheck','-silent-crashes'],log,3600)
    ready(case)
    manifest(output(case),case/'raw.sha256')
    full.player(case,load(PLAYER/'Atlas/scan.py'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--pin',required=True)
    parser.add_argument('--inputs',required=True)
    args = parser.parse_args()
    resume(args.run,args.pin,args.inputs)
