"""Sparse, non-deliverable rehearsal of the frozen v4 source with a private test player."""
import inspect, sys
from pathlib import Path

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'PolishCapture05'))
import film05
from film05 import check, digest, film, qa, replace

check(digest(Path(film05.__file__))=='78cdcff2a4963f2f70300bfbc7fe33c6f7782e0b85a9f46f7883d11415b7de4d', 'Changed rehearsal tool')
film05.OUT=film.OUT=qa.TMP/'polish-film04'
film05.PICKS=sorted(set(film05.PICKS)|{130,138,141,145,148,156,164,178,790,1346})
folder=qa.TMP/'polish-join04/preview-1j3iopdl'
source=folder/'Project/Assets/Campaign/Runtime/Features/report/ArtDigits.cs'
check(digest(source)=='654df16e3b772cd56e1079b8332da9ece690252bc5c47d6cf5c9dbaed6aaa617',source)
replay=replace(inspect.getsource(film05.preview),"'polish-join05'", "'polish-join04'")
replay=replace(replay,"any(k.endswith('ComboArt.cs') for k in sources)","len(sources)==268 and any(k.endswith('ArtDigits.cs') for k in sources)")
scope=dict(vars(film05))
exec(replay,scope)
scope['preview'](folder)
