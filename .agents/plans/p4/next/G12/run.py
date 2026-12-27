"""G12. Source-only replay on an explicitly locked local candidate, never a player directory."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
P4 = HERE.parents[1]
AGENTS = HERE.parents[3]
WORK = AGENTS/'tmp/p4-g12'
P21, P37, P75 = (P4/'prep'/x for x in ('P21','P37','P75'))
G09 = P4/'next/G09'
PILOT = P4/'prep/P13/Checks/RaidPilot.cs'
FIX = P4/'next/J30/Fix/evidence'
BASE = '69fc6c32fd3571b65af2757da863d50ec5c81a394a1071e14ac10d1339116389'
LOCKS = {
    'fix': ('p4-j30-fix/Project', BASE),
    'j34': ('p4-j34/Project', 'a75543b2ca96680fcb31cfddafee7d9d270bd90a6c668a200768d3dbfc1acc78'),
}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    need(path.resolve(strict=True) == path and path.is_file(), path)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(rows):
    return ''.join(f'{v}  {k}\n' for k,v in sorted(rows.items())).encode()


def parse(data):
    return {k:v for v,k in (s.split('  ',1) for s in data.decode().splitlines())}


def pins():
    files = {
        FIX/'candidate.sha256': BASE,
        FIX/'changes.sha256': '49a93903c2520299b7de4638676c9ba61e6bdb34e2420dc33d08729442d98e7d',
        PILOT:'c6c33d4e65600a5f77dfd3493cce7cd7155c39b1a9d330343e9470ba0ad543c8',
        P75/'Runtime/Audit.cs':'1546310da6128b56a105402c96983f4787ff4a58fd19b8346bbcb8a43564c15b',
        P75/'Runtime/Transfer.cs':'716375a844511e01e9e88eed4247ffc271a55a6c6971ca7d7e24cc49c37a140d',
    }
    for folder,digest in [(P37,'bd6bef5f2342616e6c0856cf4a5d2ec7f4e15392051a72df6001b5ff4c7b64e6'),
                          (P21,'85ebed7684d5c0348a00e70f5e7ded89162e4eae5c06502381fd7064ca7ebd2c'),
                          (G09,'27a78959b54165840398d663b5cfa0814b9a12ec7d5d0257cecfb6b4b239d279')]:
        index = folder/'evidence.sha256'
        need(sha(index) == digest, index)
        files[index] = digest
        files.update({folder/k:v for k,v in parse(index.read_bytes()).items()})
    for path,digest in files.items():
        need(sha(path)==digest, path)
    return files


pins()
sys.path.insert(0, str(P21))
import run as old
journey = runpy.run_path(str(P37/'run.py'))


def inputs():
    old.check_inputs()
    refs = {**pins(), **journey['pins'](), **old.INPUTS}
    refs[HERE/'run.py'] = sha(HERE/'run.py')
    return {path.relative_to(AGENTS).as_posix(): digest for path,digest in refs.items()}


def project(tag, dest=None):
    name,pin = LOCKS[tag]
    source = AGENTS/'tmp'/name
    need(source.resolve(strict=True)==source and sha(source.parent/'candidate.sha256')==pin,'unexpected source')
    raw = old.tools.fingerprint(source,pin,dest)
    need(raw==(source.parent/'candidate.sha256').read_bytes(), 'source drift')
    live = parse(raw)
    need(all(live.get(k)==v for k,v in parse((FIX/'changes.sha256').read_bytes()).items()), 'J30/Fix missing')
    if tag=='fix':
        need(len(live)==2235 and raw==(FIX/'candidate.sha256').read_bytes(), 'wrong development package')
    else:
        quay = source/'Assets/Campaign/Runtime/Adventure/QuayWorld.cs'
        need(len(live)==1488 and quay.read_text('utf8').count('(settingsOpen && !connectedLobby)')==1,'missing F1 join fix')
        original = parse((FIX/'candidate.sha256').read_bytes())
        delta = {k:v for k,v in live.items() if original.get(k)!=v}
        removed = {k:v for k,v in original.items() if k not in live}
        for part,expected in [('delta',delta),('removed',removed)]:
            need(expected==parse((source.parent/(part+'.sha256')).read_bytes()),'unexpected J34 '+part)
        need(not any(k.startswith('Config/Campaign/') or k=='Assets/Data/Campaign.json'
                     for k in set(delta)|set(removed)), 'data drift')
    return raw


def replace(text, start, end):
    need(text.count(start)==1, 'fixture mismatch: '+start)
    return text.replace(start,end)


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def transfer(four):
    # The old P75 required *both* save files to remain byte-identical across confirmation.
    # J30/Fix must now refresh a stale backup before the first successful ACK.
    text = (P75/'Runtime/Transfer.cs').read_text('utf8')
    text = replace(text, '        Need(outcome==ExpeditionClaim.AlreadyCompleted', '''        string main=Hash(path);
        if(!paid)
        {
            Need(main!=Hash(path+".bak"),"expected pre-ACK backup");
            using(Block(path))
                Need(!TryConfirm(again.Service,owner.PlayerId,run,ticket,outcome,out _) &&
                    journal.Pending(run,owner)==ticket && Disk(path)==disk,"locked backup retired ticket");
        }
        Need(outcome==ExpeditionClaim.AlreadyCompleted''')
    text = replace(text, 'Disk(path)==disk,"duplicate or stale ACK");', '''Hash(path)==main && Hash(path+".bak")==main,"stale backup after ACK");
        disk=Disk(path);
        Need(TryConfirm(again.Service,owner.PlayerId,run,ticket,outcome,out first) && first && Disk(path)==disk,
            "repeat confirmation changed profile");
        string scratch=Combine("work","recovery",run,again.P.classId);
        Clone(root,scratch);
        string copy=Combine(scratch,GetRelativePath(root,path));
        File.WriteAllText(copy,"damaged");
        var recovery=new ProfileStorage(copy).WithCatalog(again.Service.Catalog).Load();
        Need(recovery.Status==ProfileLoadStatus.RecoveredBackup && ProfileCodec.Encode(recovery.Profile)==State(again) &&
            recovery.Profile.world.claimedWorldRewards.Count(x=>x==ExpeditionReceipt.Read(ticket).ClaimKey)==1 &&
            recovery.Profile.world.worldFlags.Count(x=>x==TrialGate.CompletionFlag)==1 &&
            !Journal(scratch).Undelivered(owner).Any(),"lost ACK after main damage");
        var reopened=Seat(scratch,owner.CharacterId);
        Need(reopened.Ended && State(reopened)==State(again) && reopened.Service.SaveNow(out _) &&
            Disk(copy)==disk && Disk(path)==disk,"restore changed rights");
        Console.WriteLine("RECOVERED "+run+","+again.P.classId+","+(paid?"paid":"blocked"));''')
    (four/'Transfer.cs').write_bytes(text.encode())


def replay(root, tag):
    base = root/'source'
    one = shutil.copytree(base,root/'p21')
    for name in old.FILES:
        shutil.copyfile(P21/name,one/name)
    cases = old.fixtures(one)
    old.tools.compile_run(one,'p21')
    ledger = old.audit(one,cases)
    for name in ('cases.csv','ledger.csv'):
        need(sha(one/name)==sha(P21/name),'P21 drift: '+name)

    two = shutil.copytree(base,root/'p37')
    for file in (P37/'Runtime').glob('*.cs'):
        shutil.copyfile(file,two/file.name)
    target = two/'Journey.cs'
    text = replace(target.read_text('utf8'), 'dir.Parent.Name=="p4-prep-p37" && dir.Name.StartsWith("j26-")',
                   'dir.Parent.Parent.Name=="p4-g12" && dir.Parent.Name.StartsWith("audit-") && dir.Name=="p37"')
    target.write_bytes(text.encode())
    tape = journey['REPLAY']/'evidence/full'
    for file in (journey['PILOT'],tape/'frames.rle.csv',tape/'journey.csv'):
        shutil.copyfile(file,two/file.name)
    if tag=='fix':
        # Development has no installer. This is a fixture for P37 only, never part of the audited candidate.
        shutil.copyfile(journey['IMPORT'],two/'CampaignDataFolder.cs')
    adapter = two/'Assets/Campaign/Runtime/Input/UnityKeyboardAdapter.cs'
    parts = journey['KEYS'].read_bytes().split(b'internal sealed partial class Replay')
    need(len(parts)==2,'keyboard adapter drift')
    adapter.write_bytes(parts[0])
    old.tools.compile_run(two,'p37')
    story = journey['analyze'](two)
    for name in ('cases.csv','samples.zip'):
        need(sha(two/name)==sha(P37/name),'P37 drift: '+name)

    three = shutil.copytree(base,root/'g09')
    for file in (G09/'Accounts.cs',G09/'Partners.cs',journey['PILOT']):
        shutil.copyfile(file,three/file.name)
    old.tools.compile_run(three,'full')
    old.tools.audit(three,'full',LOCKS[tag][1])
    need(sha(three/'expected.csv')==sha(G09/'expected.csv'),'economy drift')
    economy = json.loads((three/'summary.json').read_text('utf8'))
    need(economy['matchedRows']==economy['expectedRows']==1650 and economy['echoBattles']==270,'incomplete economy')

    four = shutil.copytree(base,root/'p75')
    shutil.copyfile(PILOT,four/PILOT.name)
    text = replace((P75/'Runtime/Audit.cs').read_text('utf8'),'"p4-prep-p75"','"p4-g12"')
    if tag=='fix':
        start = text.index('        using(var csv=new StreamWriter("migration.csv")')
        text = text[:start]+text[text.index('    }\n\n    static string Story',start):]
    else:
        transfer(four)
    (four/'Audit.cs').write_bytes(text.encode())
    old.tools.compile_run(four,'p75')
    endings = rows(four/'endings.csv')
    need(len(endings)==24 and len({(e['input'],e['lane'],e['preset'],e['class']) for e in endings})==24,
         'missing or repeated solo run')
    results = dict(endings=len(endings), rematches=len(endings),
                   soloTicks=sum(int(r['firstTicks'])+int(r['replayTicks']) for r in endings))
    if tag!='fix':
        moves = rows(four/'migration.csv')
        need(len(moves)==16 and {m['case'] for m in moves}=={c for c in cases if c.startswith('v5-')},'bad matrix')
        counts = {k:sum(int(r[k]) for r in moves) for k in ('preAck','pendingEcho','ack')}
        need(counts=={'preAck':4,'pendingEcho':8,'ack':32},counts)
        results.update(transfers=len(moves),**counts,rejectedImports=3)
    return {'P21':{k:ledger[k] for k in ('cases','comparisons','lockFreeReplay')},'P37':story,'G09':economy,'P75':results}


def fixtures(root):
    # Archive actual input/output envelopes plus the exact payload at each intermediate checkpoint.
    # The P21 rollback directory is later reused for a lock-free replay; it no longer holds step 0.
    one = root/'p21'
    events = [json.loads(x) for x in (one/'actual.jsonl').read_text('utf8').splitlines()]
    parts = {}
    for case in rows(one/'cases.csv'):
        key = case['case']
        run = one/'隔离核账'/key
        group = [x for x in events if x['name']==key]
        before = one/'fixtures'/(key+'.json')
        need(sha(before)==case['sourceSha256']==sha(run/f"save.json.v{case['oldVersion']}.original"),key)
        parts[key+'/before/save.json'] = before.read_bytes()
        for action,col in [('migration','first'),('rollback','rollback'),('final','final')]:
            payload, = [x['payload'].encode() for x in group if x['action']==action]
            need(hashlib.sha256(payload).hexdigest()==case[col],key+' '+action)
            parts[key+'/'+action+'/payload.json'] = payload
        need(case['first']==case['rollback'],key+' rights changed')
        for stage,path in [('final',run/'save.json'),('replayed',run/'回退/save.json')]:
            env = json.loads(path.read_bytes())
            need(env['version']==6 and env['checksum'].lower()==case['final'] and
                 env['payload'].encode()==parts[key+'/final/payload.json'],key+' '+stage)
            parts[key+'/'+stage+'/save.json'] = path.read_bytes()
    for row in rows(root/'p75/endings.csv'):
        key = '-'.join(row[k] for k in ('input','lane','preset','class'))
        solo = root/'p75/work/solo'/key
        for stage,filename in [('before','save.json.bak'),('after','save.json')]:
            parts['solo/'+key+'/'+stage+'/save.json'] = (solo/filename).read_bytes()
    need(len(parts)==246, 'missing snapshots')
    with ZipFile(root/'fixtures.zip','x') as archive:
        for name,data in sorted(parts.items()):
            info = ZipInfo(name,(2026,12,27,0,0,0))
            info.create_system = 0
            archive.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(root/'fixtures.zip') as archive:
        need(archive.namelist()==sorted(parts) and all(archive.read(k)==v for k,v in parts.items()),'zip mismatch')
    (root/'fixtures.sha256').write_bytes(manifest({k:hashlib.sha256(v).hexdigest() for k,v in parts.items()}))
