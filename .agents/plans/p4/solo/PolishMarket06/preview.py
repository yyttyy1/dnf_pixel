"""Run the 06 store and auction against a disposable copy of the validated 04 player."""
import csv, hashlib, json, os, shutil, sys, tempfile
from pathlib import Path

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'PolishMarketVideo'))
import flow, movie
from flow import qa, check, digest, load_manifest, replace, BUILD

check(digest(Path(flow.__file__))=='cd59054ec6b70e8e5ac2a80a98d3e056f12dcf1f08e6ee068c9777fd66e68b2d','capture driver changed')
check(digest(Path(movie.__file__))=='430a7f172bef9c012db187ed5085c300e7f8b58e110dcb498cf6cff8aca46f0d','encoder changed')
flow.HERE=HERE
OUT=flow.OUT=qa.TMP/'polish-market06'

def preview(branch, full=False):
    check(branch.resolve(strict=True)==branch and branch.parent==qa.TMP/'polish-join06' and branch.name.startswith(('preview-','freeze-')),branch)
    files=load_manifest(branch/'runtime.sha256')
    run=Path(tempfile.mkdtemp(prefix='preview-',dir=OUT))
    print(run,flush=True)
    compile_driver, play=flow.setup(True,flow.PIPE if full else None)
    hashes=compile_driver(branch/'Project',run,True)
    sources=json.loads((run/'sources.json').read_bytes())
    check({k:v for k,v in files.items() if k.endswith('.cs')}==sources,'preview source drift')
    trial=OUT/'qa04'
    info=json.loads((trial/'inputs.json').read_bytes())
    build=BUILD/'run-polish04'
    check(info['raw']==digest(build/'raw.sha256')==json.loads((build/'validated.json').read_bytes())['raw.sha256'],'unapproved 04 copy')
    hashes.update(branch=branch.name,runtime=digest(branch/'runtime.sha256'),raw=info['raw'],source=build.name)
    old=info['qaIdentity'].encode('ascii')
    new=('QA'+hashlib.sha256(run.name.encode()).hexdigest()).encode()[:len(old)]
    player=run/'Player'
    player.mkdir()
    for src in (trial/'Player').rglob('*'):
        check(src.resolve()==src,src)
        dst=player/src.relative_to(trial/'Player')
        if src.is_dir(): dst.mkdir(parents=True,exist_ok=True)
        elif src.name=='DnfPixel.Campaign.dll': shutil.copyfile(run/src.name,dst)
        elif src.name=='resources.assets.resS': os.link(src,dst)
        elif src.name in ('app.info','globalgamemanagers'): dst.write_bytes(replace(src.read_bytes(),old,new))
        else: shutil.copyfile(src,dst)
    (run/'inputs.json').write_text(json.dumps(hashes,indent=2),encoding='utf8')
    flow.seed(run)
    (run/'Local').mkdir()
    play(player/'Campaign.exe',run/'game.log',dict(P4_FLOW_ENCODER=str(flow.ENCODER),P4_SOLO_TEST='flow',P4_FLOW_PREVIEW='full' if full else 'sparse',P4_SOLO_NAME='独行实测',P4_SOLO_DIR=str(run/'User/CampaignProfile'),LOCALAPPDATA=str(run/'Local')))
    text=(run/'game.log').read_text(encoding='utf-8-sig',errors='replace')
    check(' PASS saved ' in text and ' END_RECORD ' in text and 'SOLO FAIL' not in text,run)
    check(not (run/'Local/DnfPixel').exists() and (run/'User/CampaignProfile').is_dir(),'profile isolation')
    check(flow.fingerprint(flow.snapshot(flow.base.SEED))==flow.base.SEED_HASH,'seed modified')
    check(digest(branch/'runtime.sha256')==hashes['runtime'],'source changed')
    print('Preview complete',run,flush=True)
    return run

if __name__=='__main__':
    preview(Path(sys.argv[1]).absolute())
