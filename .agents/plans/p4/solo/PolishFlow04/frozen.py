"""Preview only. Use a frozen runtime with the old player when all non-runtime inputs match."""
from record import flow, movie, SOLO, argparse, Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('revision',choices=('04','05'))
args=parser.parse_args()
number=args.revision
case=flow.BUILD/('run-polish'+number)
host=flow.BUILD/'run-polish01'
join=SOLO/('PolishJoin'+number)
manifest=case/'inputs.sha256'
flow.check(flow.digest(case/'polish.sha256')==flow.digest(join/'SHA256SUMS'),'different release candidate')
scripts=flow.load_manifest(manifest)
for path,sha in flow.load_manifest(join/'SHA256SUMS').items():
    flow.check(path.startswith('overlay/') and scripts[path[8:]]==sha and flow.digest(join/path)==sha,path)
runtime=next(t/'Project' for t in (flow.qa.TMP/('polish-join'+number)).glob('preview-*')
             if (t/'SHA256SUMS').is_file() and flow.digest(t/'SHA256SUMS')==flow.digest(join/'SHA256SUMS') and (t/'Project').is_dir())
work=flow.qa.TMP/'polish-flow04'
work.mkdir(exist_ok=True)
flow.OUT=work
movie.OUT=work
print('Preview only',runtime,'using',host,'with identical assets',flush=True)
take=flow.record(host,flow.digest(host/'raw.sha256'),True,pipe=SOLO/'PolishFlow04/Pipe.cs',
                 encoder=Path(movie.get_ffmpeg_exe()).resolve(strict=True),preview_runtime=(runtime,manifest))
flow.validate(take)
movie.main(argparse.Namespace(takes=[take],chapter4=None,publish=None))
