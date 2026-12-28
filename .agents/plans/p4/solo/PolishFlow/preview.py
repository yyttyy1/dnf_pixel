"""Fast, sparse input rehearsal only. Never used as footage or as acceptance for a build."""
from flow import *
import os, hashlib

def rehearse(test):
    check(test.parent==qa.TMP/'polish-join03' and test.name.startswith('preview-') and test.resolve(strict=True)==test,test)
    inputs=load_manifest(test/'runtime.sha256')
    run=Path(tempfile.mkdtemp(prefix='preview-',dir=OUT))
    print(run,flush=True)
    compile_driver,play=setup(True,True)
    compile_driver(test/'Project',run,True)
    check(all(inputs[k]==v for k,v in json.loads((run/'sources.json').read_bytes()).items()),'preview modified')
    folder=OUT/'take-iaxeet3g'
    check(folder.resolve(strict=True)==folder and json.loads((folder/'inputs.json').read_bytes())['source']=='run-polish01',folder)
    player=run/'Player'
    player.mkdir()
    for p in (folder/'Player').rglob('*'):
        check(p.resolve()==p,p)
        dst=player/p.relative_to(folder/'Player')
        if p.is_dir(): dst.mkdir(parents=True,exist_ok=True)
        elif p.name=='DnfPixel.Campaign.dll': shutil.copyfile(run/p.name,dst)
        elif p.name=='resources.assets.resS': os.link(p,dst) # Read-only textures of our own previous disposable QA copy.
        else: shutil.copyfile(p,dst)
    data=player/'Campaign_Data'
    _,old=(data/'app.info').read_bytes().splitlines()
    new=('QA'+hashlib.sha256(run.name.encode()).hexdigest()).encode()[:len(old)]
    for p in [data/'app.info',data/'globalgamemanagers']:
        p.write_bytes(replace(p.read_bytes(),old,new))
    (run/'Local').mkdir()
    play(player/'Campaign.exe',run/'game.log',dict(P4_SOLO_TEST='flow',P4_FLOW_PREVIEW='sparse',P4_SOLO_NAME='初行剑士',P4_SOLO_DIR=str(run/'User/CampaignProfile'),LOCALAPPDATA=str(run/'Local')))
    print('Sparse preview',run,flush=True)

if __name__=='__main__': rehearse(Path(sys.argv[1]).absolute())
