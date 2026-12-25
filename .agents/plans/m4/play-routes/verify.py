"""Stage today's real assembly with the upstream joiner, compile offline, then drive the controls."""
from pathlib import Path
from uuid import uuid4
import hashlib
import json
import os
import runpy
import subprocess
import sys

sys.dont_write_bytecode = True
from apply import HERE, M4, TMP, install


def main():
    original = M4 / 'unity-join'
    work = TMP / 'm4-play-routes' / ('run-' + uuid4().hex)
    if work.resolve() != work:
        raise ValueError('Linked output directory')
    templates = work / 'templates'
    templates.mkdir(parents=True)
    print(work, flush=True)
    os.environ.update(TMP=str(work), TEMP=str(work), TMPDIR=str(work))
    for src in original.glob('*.cs.in'):
        (templates / src.name).write_bytes(src.read_bytes())
    install(templates)

    # journey's installer requires the transient run-* tree inside the caller's plan directory.
    # Stage the same data/rules there and then put the copied templates in the new private project.
    project = work / 'Project'
    runner = runpy.run_path(str(original / 'run.py'))
    runner['stage'].__globals__.update(WORK=work, PROJECT=project, HERE=HERE)
    runner['stage']()
    manifest = json.loads((work / 'inputs.json').read_text(encoding='utf-8'))

    def stage_source(src, target):
        out = project / target
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(src.read_bytes())
        manifest['files'][target.as_posix()] = hashlib.sha256(src.read_bytes()).hexdigest()

    for src in templates.glob('*.cs.in'):
        folder = 'Editor' if src.name.startswith('Build') else 'Scripts/Adventure'
        target = Path('Assets') / folder / src.stem
        stage_source(src, target)
        # Preserve the same Unity metadata as the ordinary stage() pass over *.cs.in.
        while target != Path('Assets'):
            meta = target.with_name(target.name + '.meta')
            source = runner['ROOT'] / meta
            if source.is_file() and meta.as_posix() not in manifest['files']:
                stage_source(source, meta)
            target = target.parent
    (work / 'inputs.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    runner['compile_offline']()
    if '--compile-only' not in sys.argv[1:]:
        subprocess.run(['pwsh', '-NoProfile', '-File', HERE / 'verify.ps1', '-Assets', project / 'Assets'], check=True)


if __name__ == '__main__':
    main()
