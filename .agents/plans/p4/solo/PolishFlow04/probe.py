"""Exercise lossless output with a disposable rehearsal. No release player needed."""
import inspect
from record import flow, movie, SOLO
import preview

pilot = flow.qa.TMP/'polish-flow04'
pilot.mkdir(exist_ok=True)
source = inspect.getsource(preview.rehearse)
source = flow.replace(source,"dir=OUT)","dir=pilot)")
source = flow.replace(source,'setup(True,True)','setup(True,True,pipe)')
source = flow.replace(source,"P4_FLOW_PREVIEW='sparse'","P4_FLOW_PREVIEW='probe',P4_FLOW_ENCODER=movie.get_ffmpeg_exe()")
source = flow.replace(source,"print('Sparse preview',run,flush=True)","return run")
scope = dict(vars(preview), pilot=pilot, movie=movie, pipe=SOLO/'PolishFlow04/Pipe.cs')
exec(source,scope)
take = scope['rehearse'](flow.qa.TMP/'polish-join03/preview-rzhzoypb')
print('Lossless probe', take, flush=True)
