"""Rebuild the V13 party branch into a fresh private Project. Never edit an input tree."""
from pathlib import Path
import argparse, difflib, runpy, sys, tempfile, zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
v = runpy.run_path(str(HERE.parent/'V13/join.py'))
AG, TMP, PREP, RT, V13 = (v[k] for k in ('AG','TMP','PREP','RT','V13'))
read, need, write, manifest, listing, files, sha, once = (v[k] for k in
    ('read','need','write','manifest','listing','files','sha','once'))
WORK = TMP/'p4-game-party'
BASE = TMP/'p4-game-v13'
FORMS = RT+'Adventure/ExpeditionForms.cs'
VERSION = '1.3-party-1'
PIN = '32071e6de68dbda4d1e0a368cca98afc69379005d91590c3208eafe87663291c'


def layers(before):
    # The two installers were authored for J30 + P78/P80. Use only the validated output
    # blobs (P81 supersedes P79 for ExpeditionForms), never the cumulative campaign.
    source = TMP/'p4-prep-p88/close'
    old = manifest(TMP/'p4-prep-p78/candidate.sha256',
        'f02288c778998db459ef26817222d55db5c3fd0e20996dec6c132a270fea8e50')
    mode = manifest(source/'V12-Modes.sha256','128530d25826ee34851883fe023acdbe205520bc1b7b3054c94f935c6606a807')
    p79, p81 = manifest(PREP/'P79/delta.sha256'), manifest(PREP/'P81/changes.sha256')
    need(p79.keys() & p81.keys() == {FORMS}, 'unexpected overlap')
    out = {}
    with zipfile.ZipFile(source/'objects.zip') as z:
        for k,h in (p79 | p81).items():
            need(old.get(k) == before.get(k) and mode[k] == h, k)
            out[k] = z.read(h)
            need(sha(out[k]) == h, k)
    out[FORMS] = once(out[FORMS].decode(), '"1.2-orders-1"', '"'+VERSION+'"').encode()
    need(before[RT+'Adventure/CampaignTables.cs'].encode() in out[RT+'Features/j28/ExpeditionSeat.cs'], 'tables')
    return out


def export(delta,before,out):
    lines = []
    with zipfile.ZipFile(out/'overlay.zip','x') as z:
        for k,raw in sorted(delta.items()):
            z.writestr(zipfile.ZipInfo(k),raw,compress_type=zipfile.ZIP_DEFLATED)
            old = read(BASE/'Project'/k,before[k]) if k in before else b''
            lines.extend(difflib.unified_diff(old.decode().splitlines(True),raw.decode().splitlines(True),
                'a/'+k if k in before else '/dev/null','b/'+k))
    write(out/'changes.patch',''.join(lines).encode())


def build(out,prep=False):
    need(out.is_relative_to(WORK) and out.resolve()==out and not (out/'Project').exists(), out)
    before = manifest(BASE/'candidate.sha256',V13)
    need(len(before)==1769 and files(BASE/'Project')==before, 'V13 drift')
    if prep:
        for k,h in manifest(HERE/'inputs.sha256').items(): read(AG/k,h)
        delta = layers(before)
    else:
        with zipfile.ZipFile(HERE/'overlay.zip') as z:
            changed = manifest(HERE/'delta.sha256')
            need(sorted(changed)==sorted(z.namelist()), 'overlay entries')
            delta = {k:z.read(k) for k in changed}
            need({k:sha(raw) for k,raw in delta.items()}==changed,'overlay drift')
    changed = {k:sha(raw) for k,raw in delta.items()}
    after = before | changed
    need(len(changed)==16 and len(after)==1773 and all(before.get(k)!=h for k,h in changed.items()),'delta')
    need(after==manifest(HERE/'candidate.sha256',PIN),'candidate drift')
    project = out/'Project'
    project.mkdir()
    for k,h in after.items():
        write(project/k,delta[k] if k in changed else read(BASE/'Project'/k,h))
    need(files(project)==after, 'copy mismatch')
    write(out/'delta.sha256',listing(changed))
    write(out/'candidate.sha256',listing(after))
    if prep: export(delta,before,out)
    print(project, len(after), sha(listing(after)), flush=True)
    return project


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--from-prep',action='store_true')
    WORK.mkdir(exist_ok=True)
    build(Path(tempfile.mkdtemp(prefix='build-',dir=WORK)), args.parse_args().from_prep)
