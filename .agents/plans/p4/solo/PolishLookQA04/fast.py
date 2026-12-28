"""Fan out a verified disposable player without touching any original build files."""
from pathlib import Path
import hashlib, json, os, shutil, sys

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/'BattleFilm'))
from capture import qa, check, digest, replace, load_manifest, fingerprint

ROOT=qa.TMP/'polish-lookqa04'
TEXTURES='Campaign_Data/resources.assets.resS'
DLL='Campaign_Data/Managed/DnfPixel.Campaign.dll'
SETTINGS=['Campaign_Data/app.info','Campaign_Data/globalgamemanagers']

def from_trial(trial,run,info):
    check(trial.resolve(strict=True)==trial and trial.parent==ROOT,trial)
    check(run.resolve(strict=True)==run and run.is_relative_to(ROOT) and not (run/'Player').exists(),run)
    base=json.loads((trial/'inputs.json').read_bytes())
    build=qa.TMP/'polish-build'/base['source']
    check(build.resolve(strict=True)==build and build.parent==qa.TMP/'polish-build',build)
    check(base['raw']==digest(build/'raw.sha256'),'trial differs from player')
    expected=load_manifest(build/'raw.sha256')
    check(fingerprint(expected)==base['package'],'wrong source fingerprint')
    check(digest(run/'DnfPixel.Campaign.dll')==base['driver'],'expected trial driver')
    parent=trial/'Player'
    original={f.relative_to(parent).as_posix():f for f in parent.rglob('*') if f.is_file()}
    check(set(original)=={k for k in expected if 'DoNotShip' not in k},'private file set mismatch')
    # The large texture stream is only ever shared among our QA copies. The first
    # full manifest check has already run; each caller verifies its copy at exit.
    copied={}
    for key,path in original.items():
        check(path.resolve(strict=True)==path and not path.is_symlink(),path)
        target=run/'Player'/key
        target.parent.mkdir(parents=True,exist_ok=True)
        if key==TEXTURES:
            os.link(path,target)
            copied[key]=expected[key]
        else:
            shutil.copyfile(path,target)
            copied[key]=digest(target)
    check(fingerprint(copied)==base['copy'] and copied[DLL]==base['driver'],'different QA player')
    old=base['qaIdentity'].encode('ascii')
    tag=('QA'+hashlib.sha256(run.name.encode()).hexdigest()).encode('ascii')[:len(old)]
    check(old!=tag and old.startswith(b'QA'),'need a different player identity')
    for key in SETTINGS:
        f=run/'Player'/key
        f.write_bytes(replace(f.read_bytes(),old,tag))
        copied[key]=digest(f)
    info.update(raw=base['raw'],campaign=base['campaign'],exe=base['exe'],qaIdentity=tag.decode(),
                package=base['package'],copy=fingerprint(copied),texture_parent=trial.name,
                texture_source=expected[TEXTURES],fanout=digest(Path(__file__)))
    return run/'Player/Campaign.exe'
