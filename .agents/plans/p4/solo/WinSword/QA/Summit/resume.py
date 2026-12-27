"""Continue the existing summit GUI test at the v6 archive boundary, without editing the driver."""
import json
from pathlib import Path
import stat
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import replay as qa
from replay import check, digest, fingerprint, snapshot


def main(name):
    run = (qa.OUT / name).resolve()
    check(run.parent == qa.OUT and run.name.startswith('summit-'), run)
    meta = json.loads((run / 'inputs.json').read_bytes())
    package = qa.TMP / 'p4-win-sword/run-uzww46nv/Project/Builds/Campaign'
    check(meta['suite'] == 'summit' and Path(meta['packageRoot']) == package, meta['suite'])
    check(meta['package'] == '3fdf76cc3c0429b6ccf62b69395ff01b6ded52e337b8b86975433a28db3272e0', package)
    exe = run / 'Player/Campaign.exe'
    files = snapshot(exe.parent)
    check(fingerprint({k:v for k,v in files.items() if not k.startswith('CampaignProfile/')}) == meta['copy'], exe)
    check(digest(exe) == meta['exe'] and digest(exe.parent / 'Campaign_Data/Managed/DnfPixel.Campaign.dll') == meta['driver'], exe)
    source = snapshot(qa.SEED)
    check(fingerprint(source) == '2c01cd5648780aac0997d041814904189c2314c953f52ee545c09d52199f1dd9', qa.SEED)
    slot, = [k for k in source if k.startswith('Characters/') and k.endswith('/save.json')]
    original = slot + '.v6.original'
    before = run / 'profile-readfinal'
    user = run / 'User/CampaignProfile'
    expected = {**source, original:source[slot]}

    def verify_backups():
        backup, = (run / 'User').glob('CampaignProfile.backup-*')
        check(snapshot(qa.SEED) == snapshot(backup) == snapshot(exe.parent / 'CampaignProfile') == source, backup)
        for archive in (before / original, user / original):
            check(archive.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY and
                  archive.read_bytes() == (qa.SEED / slot).read_bytes(), archive)

    verify_backups()
    check(snapshot(before) == snapshot(user) == expected, before)
    check('BOOT PASS reopened' in (run / 'readfinal.log').read_text(encoding='utf-8-sig'), before)
    check(json.loads((before / slot).read_bytes())['version'] == 6, slot)
    old = qa.payload(before)
    check('market' not in old and old['echo']['wins'] == 0 and old['encounterCounter'] == 16
          and 'c3_q05_close' in old['claimedRewards'] and old['gold'] == 0, 'unexpected v6 fixture')
    print('v6 originals and backup match; only new file: read-only', original, flush=True)

    # Keep replay.play's strict ending comparison. Account for the v7 schema on the
    # expected side only. MarketBook.Start: chapter 4, (16 + 0) // 3 rounds, empty book.
    payload = qa.payload
    market = dict(revision=0, round=5, chapter=4, seats=-1, exchange='', stock=[], orders=[], mails=[])
    qa.payload = lambda folder: {**payload(folder), 'market': market} if folder == before else payload(folder)
    try:
        qa.play(run, exe, 'finale', gui=True)
    finally:
        qa.payload = payload
    check(json.loads((user / slot).read_bytes())['version'] == 7, slot)
    check(payload(user)['market'] == market, 'unexpected v7 market')
    verify_backups()
    qa.play(run, exe, 'ended', gui=True)
    verify_backups()
    after = snapshot(user)
    check(after == snapshot(run / 'profile-ended') == snapshot(run / 'profile-finale'), user)
    check(set(after) == set(expected) and {k for k in expected if expected[k]!=after[k]} == {slot, slot+'.bak'}, user)
    check(after[slot] == after[slot+'.bak'], 'rotating backup did not catch up after save/quit')
    check(fingerprint(snapshot(package)) == meta['package'], package)
    print('v7 empty market, one first win, six files stable, package unchanged', meta['package'])


if __name__ == '__main__':
    main(sys.argv[1])
