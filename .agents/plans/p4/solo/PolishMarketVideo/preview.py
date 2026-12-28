"""Isolated preview; full-rate test footage is marked as such and never published as a build take."""
from flow import *
import os, hashlib

def rehearse(test,full=False):
    check(test.parent==qa.TMP/'polish-join04' and test.name.startswith('preview-') and test.resolve(strict=True)==test,test)
    inputs=load_manifest(test/'runtime.sha256')
    run=Path(tempfile.mkdtemp(prefix='preview-',dir=OUT))
    print(run,flush=True)
    if full:
        freeze=HERE.parent/'PolishJoin04/SHA256SUMS'
        check(digest(freeze)=='08056f034dd792e160fe93874753a74fac0dda55332b0f855010743ad91ff916',freeze)
        check(all(inputs.get(k.removeprefix('overlay/'))==v for k,v in load_manifest(freeze).items() if k.endswith('.cs')),'preview source drift')
    compile_driver,play=setup(True,PIPE if full else None)
    compile_driver(test/'Project',run,True)
    check(all(inputs[k]==v for k,v in json.loads((run/'sources.json').read_bytes()).items()),'preview modified')
    folder=qa.TMP/'polish-flow/take-iaxeet3g'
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
    seed(run)
    (run/'Local').mkdir()
    play(player/'Campaign.exe',run/'game.log',dict(P4_FLOW_ENCODER=str(ENCODER),P4_SOLO_TEST='flow',P4_FLOW_PREVIEW='full' if full else 'sparse',P4_SOLO_NAME='独行实测',P4_SOLO_DIR=str(run/'User/CampaignProfile'),LOCALAPPDATA=str(run/'Local')))
    if full: encode_preview(run)
    print('Test preview',run,flush=True)

def encode_preview(run):
    import movie
    check(run.resolve(strict=True)==run and run.parent==OUT and run.name.startswith('preview-'),run)
    text=(run/'game.log').read_text(encoding='utf-8-sig',errors='replace')
    check(' PASS saved ' in text and ' END_RECORD ' in text and 'SOLO FAIL' not in text,run)
    with (run/'frames.tsv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f,delimiter='\t'))
    report={}
    validate_content(run,report,rows,Counter(r['phase'] for r in rows))
    changes=[dict(index=i,phase=k) for k,i in report['marks'].items()]
    takes=[dict(source='run-polish01',raw=digest(BUILD/'run-polish01/raw.sha256'),runtime='PolishJoin04',
         index=0,first=int(rows[0]['frame']),count=len(rows),offset=0,lossless=True,
         take=run.relative_to(qa.TMP).as_posix(),changes=changes)]
    folder=Path(tempfile.mkdtemp(prefix='test-',dir=OUT))
    print(folder,flush=True)
    target=movie.encode(folder,takes,movie.audio(folder,takes))
    report.update(movie.verify(target,takes))
    (folder/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    out=folder/'暮铃镇-商城与拍卖-预演.mp4'
    target.rename(out)
    print(out,report['movie'],flush=True)

if __name__=='__main__': rehearse(Path(sys.argv[1]).absolute(),'--full' in sys.argv)
