"""Dry-run the clock input sequence. Uses old QA resources, never acceptance footage."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from fifth import qa, ROOT, check, digest, snapshot, fingerprint, destination, replace, CLOCK


def rehearse(driver, branch):
    check(driver.parent==ROOT and driver.name.startswith('compile-') and driver.resolve(strict=True)==driver,driver)
    check(CLOCK.read_text(encoding='utf8') in (driver/'BattleProbe.cs').read_text(encoding='utf8'), 'stale driver')
    old=qa.TMP/'polish-qa/trial-n410d443'
    seed=old/'profile-reopen'
    info=json.loads((old/'inputs.json').read_bytes())
    check(info['raw']=='6d0429339bcb8b3e51347d6621a5b6ed3de2ac6a7297891e4674c81cfaea4007','wrong QA reference')
    check(fingerprint(snapshot(seed))=='62cae948a57373d37ea5c7a02784afe137a6855d7cdaea353db9b462f2ef163a',seed)
    run=destination('rehearse-'+branch)
    shutil.copytree(seed,run/'User/CampaignProfile')
    files={}
    for p in (old/'Player').rglob('*'):
        check(p.resolve()==p,p)
        if not p.is_file(): continue
        relative=p.relative_to(old/'Player')
        dst=run/'Player'/relative
        dst.parent.mkdir(parents=True,exist_ok=True)
        if p.name=='resources.assets.resS': os.link(p,dst)
        else: shutil.copyfile(p,dst)
        files[relative.as_posix()]=digest(dst)
    check(fingerprint(files)==info['copy'],'stale player resources')
    data=run/'Player/Campaign_Data'
    shutil.copyfile(driver/'DnfPixel.Campaign.dll',data/'Managed/DnfPixel.Campaign.dll')
    oldid=info['qaIdentity'].encode('ascii')
    newid=('QA'+hashlib.sha256(run.name.encode()).hexdigest()).encode()[:len(oldid)]
    check(newid!=oldid, 'identity overlap')
    for path in [data/'app.info',data/'globalgamemanagers']:
        path.write_bytes(replace(path.read_bytes(),oldid,newid))
    os.environ['C1_CLOCK']='1' if branch=='clock' else '0'
    qa.play(run,run/'Player/Campaign.exe','extend',gui=True)
    print('PASS rehearsal',branch,run,flush=True)


if __name__=='__main__':
    rehearse(Path(sys.argv[1]).absolute(),sys.argv[2])
