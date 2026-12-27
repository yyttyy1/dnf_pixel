"""Rebuild J26 from both J51 inputs without touching either signed candidate."""
from pathlib import Path
import tempfile
from compose import WORK, assemble, chapters, require, digest
from freeze import freeze
from effects import replay
from proof import LOCKS, prove


if __name__ == '__main__':
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve() == WORK, WORK)
    root = Path(tempfile.mkdtemp(prefix='rebuild-', dir=WORK))
    print('Rebuild:', root, flush=True)
    for mode, pin in LOCKS.items():
        dev = mode == 'development'
        home = root if dev else root/'release'
        assemble(home, mode)
        chapters(home)
        freeze(home, dev)
        require(digest(home/'candidate.sha256') == pin, mode+' fingerprint')
    replay(root, LOCKS['development'])
    prove(root)
