"""Read-only verification of the J30 candidate, J26 rollback and signed evidence."""
from build import *
import csv

EXPECTED='ca5f03dd2bc3c24476f7600bb44b04a037c178d8f7c473904c961db042fa765c'
RECORD=HERE/'evidence'
def verify():
    for root,listing in ((HERE,HERE/'evidence.sha256'),(HERE.parents[3],RECORD/'inputs.sha256'),
                         (WORK,RECORD/'compiled.sha256'),(WORK,RECORD/'originals.sha256')):
        entries=index(listing.read_bytes())
        for key,value in entries.items(): require(sha(root/key)==value,key)
        print(listing.name,len(entries),'verified')
    require(digest(fingerprint(SOURCE))==PIN,'upstream changed')
    data=fingerprint(WORK/'Project')
    require(digest(data)==EXPECTED and data==(WORK/'candidate.sha256').read_bytes(),'J30 drift')
    base=index((WORK/'source.sha256').read_bytes())
    delta=index((RECORD/'changes.sha256').read_bytes())
    require(len(delta)==87 and {**base,**delta}==index(data),'wrong delta')
    with zipfile.ZipFile(WORK/'rollback.zip') as archive:
        require(len(archive.namelist())==len(base) and all(digest(archive.read(k))==h for k,h in base.items()),'rollback changed')
    rows=list(csv.DictReader(text(RECORD/'trace.csv').splitlines()))
    require(len(rows)==74 and len(set(r['room'] for r in rows))==7,'wrong trace')
    for team in ('SS','SM','MM'):
        roster=[r for r in rows if r['team']==team]
        wins=[r for r in roster if r['event']=='won']
        require(len(wins)==4 and len(set(r['run'] for r in wins))==2 and set(r['hostSeat'] for r in wins)=={'0','1'},team)
        require(len(set((r['id'],r['seat']) for r in roster))==2,team+' changed seats')
        require(all(r['claims']=='1' and r['locks']=='0' and r['map']=='dusk_town' for r in roster if r['event']=='saved'),team+' return')
    print('PASS 2235 J30, 2165 rollback, 74 map observations, 6 wins, 7 rooms',EXPECTED)

if __name__=='__main__': verify()
