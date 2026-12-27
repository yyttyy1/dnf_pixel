"""WalkJoin admission compatibility. Every build and synthetic roster lives under p4-game-echowire."""
from pathlib import Path
import hashlib, json, os, sys, tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
GAME = HERE.parent
P4 = GAME.parent
TMP = HERE.parents[3]/'tmp'
SOURCE = TMP/'p4-game-walkjoin/merge-6uaqzqcb/Walk/Project'
WORK = TMP/'p4-game-echowire'
PIN = '7a0430658ed83edd2faee68b3c67015d103378004f3298741388b78ca8acf0b7'
FIX = P4/'solo/TwinSummon'
sys.path[:0] = [str(FIX),str(GAME/'Join15')]
import admission, verify15

v = verify15.load(GAME/'V15','check.py')
read, write, need, manifest, once = [v[k] for k in ('read','write','need','manifest','once')]
sha = lambda b: hashlib.sha256(b).hexdigest()
PROFILES = P4/'prep/P16/Checks/RaidProfiles.cs'
SEED = '''
            if (Environment.GetEnvironmentVariable("ECHO_CASE") == "rounds") {
                p.echo.Wins = p.echo.Rewarded = presetId == "A" ? 3 : 6;
                p.encounterCounter = 7;
                p.market = MarketBook.Start(p);
                p.market.Revision = 73;
                p.market.Stock.Add("shop:private", 1);
            }
'''


def snapshot(p):
    return {f.relative_to(p).as_posix():sha(read(f)) for f in p.rglob('*') if f.is_file()}


def prepare(root):
    base = manifest(GAME/'WalkJoin/candidate.sha256',PIN)
    need(len(base)==2065 and snapshot(SOURCE)==base,'WalkJoin drift')
    raw = read(SOURCE/admission.KEY,admission.SOURCE)
    patched = admission.adapt(raw)
    need(admission.patch(raw)==read(FIX/'admission.patch') and
         manifest(FIX/'delta.sha256')=={admission.KEY:sha(patched)},'unexpected patch')
    # Keep a single private project. The original reader is compiled separately for the control.
    p = root/'Project'
    for key, pin in base.items():
        write(p/key,patched if key==admission.KEY else read(SOURCE/key,pin))
    after = base | {admission.KEY:sha(patched)}
    need(snapshot(p)==after,'private copy mismatch')
    write(root/'control/RaidBuildWire.cs',raw)
    return p, base, after


def loopback_fixture(p, case, sources):
    # Join15's two independent endpoints use 127.0.0.1 and ephemeral ports only.
    kind = case.name
    v[kind](p,case,sources)
    key = '            ProfileCodec.Validate(p);'
    profiles = once(read(PROFILES).decode(),key,SEED+key)
    write(case/PROFILES.name,profiles.encode())
    sources[sources.index(PROFILES)] = case/PROFILES.name
    if kind=='raid':
        file = case/'Driver.cs'
        marker = '        Check(room.Local.RepairBridge(H)'
        guard = '''        VerifyPeer(H,1); VerifyPeer(G,0);
        void VerifyPeer(ExpeditionLink link, int peer)
        {
            var remote = RaidBuildWire.Read(link.PeerBuild);
            var local = services[peer].Profile;
            Check(remote.echo.Wins == local.echo.Wins && remote.market.Round == local.echo.Wins / 3 &&
                remote.market.Stock.Count == 0 && remote.market.Revision == 0 && remote.encounterCounter == 0 &&
                RaidBuildLock.Pack(remote) == loadouts[peer], "peer projection");
        }
'''
    else:
        file = case/'PairProbe.cs'
        marker = '                    Check(m.pairLooks[1].Look.Tone'
        guard = '''                    var remote = RaidBuildWire.Read(m.PairDesk.Pair.Link.PeerBuild);
                    var peer = p[1-m.PairDesk.Pair.LocalSeat].P;
                    Check(remote.echo.Wins == peer.echo.Wins && remote.market.Round == peer.echo.Wins / 3 &&
                        remote.market.Stock.Count == 0 && remote.market.Revision == 0 && remote.encounterCounter == 0 &&
                        RaidBuildLock.Pack(remote) == RaidBuildLock.Pack(peer), "mirror peer projection");
'''
    file.write_bytes(once(read(file).decode(),marker,guard+marker).encode())


def loopbacks(p, root):
    outputs = {}
    for kind in ('raid','lobby'):
        for tag in ('default','rounds'):
            os.environ['ECHO_CASE'] = tag
            case = root/tag/kind
            v['compile_project'](p,case,loopback_fixture)
            args = [] if kind=='lobby' else (['smoke','drop'] if tag=='default' else ['matrix','drop'])
            log = v['run'](case,'run','Game.dll',*args)
            outputs[tag+'-'+kind+'.txt'] = log
            if kind=='lobby':
                need(sha(log)=='160fa538548d3b056a44e9fd549a45cbdafb788c54383eb978140a20ef5973f1', 'lobby drift')
            else:
                if tag=='default':
                    need(sha(log)=='31199ba3b745717ccd878759dc01f3b0ee2c1547daefaf892cf22a8145b153f0','raid drift')
                else:
                    need(b'P19 passed=6/6' in log,'raid seats')
                outputs[tag+'-raid.csv'] = read(case/'matrix.csv').replace(b'\r',b'')
    os.environ.pop('ECHO_CASE')
    p81 = verify15.load(P4/'prep/P81','check.py')
    case = root/'orders'
    v['copy'](p/v['DATA'],case/'Project'/v['DATA'])
    p81['replay'](case,p)
    orders = read(case/'results.txt')
    need(orders==read(GAME/'Party/orders.txt')==read(GAME/'Extend15/Summit/orders.txt'),'orders drift')
    outputs['orders.txt'] = orders
    return outputs


def probes(p,root):
    def fixture(p,case,sources):
        sources.extend([PROFILES,HERE/'Probe.cs'])
        if case.name=='original':
            src = root/'control/RaidBuildWire.cs'
            read(src,admission.SOURCE)
            sources[sources.index(p/admission.KEY)] = src

    out = {}
    first = None
    for label in ('original','fixed'):
        case = root/label
        v['compile_project'](p,case,fixture)
        result = v['run'](case,'run','Game.dll',label)
        out[label+'.csv'] = result
        lines = result.splitlines()[1:]
        packets = [row.rsplit(b',',2)[0] for row in lines]
        need(len(set(packets))==len(lines)==20,'round count')
        if first is None:
            first = packets
            need(result.count(b'market-rejected')==14,'unexpected baseline')
        else:
            need(packets==first and result.count(b'accepted')==20,'projection changed wire or refused build')
            out['denied.csv'] = read(case/'denied.csv').replace(b'\r',b'')
            need(len(out['denied.csv'].splitlines())==20,'missing rejection')
    return out


def saved(root):
    rows = []
    for kind,n in [('raid',12),('lobby',22)]:
        case = root/'rounds'/kind
        counts = {3:0,6:0}
        for file in case.rglob('save.json'):
            data = json.loads(json.loads(read(file))['payload'])
            wins = data['echo']['wins']
            book = data['market']
            need(wins in counts and data['echo']['rewarded']==wins and data['encounterCounter']==7 and
                 book['round']==(wins+7)//3 and book['revision']==73 and
                 book['stock']==[{'key':'shop:private','count':1}],file)
            counts[wins] += 1
        need(set(counts.values())=={n//2},'rosters: '+kind)
        for wins,count in counts.items():
            rows.append(f'{kind},{wins},7,{(wins+7)//3},{wins//3},73,1,{count}\n')
    return ('fixture,wins,encounters,savedRound,peerRound,revision,stock,profiles\n'+''.join(rows)).encode()


def isolate(root):
    need(root.resolve(strict=True)==root and root.parent==WORK,root)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',ECHO_CASE='default',
                      **{k:str(root) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})


def main():
    need(WORK.resolve()==WORK,WORK)
    WORK.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='qa-',dir=WORK))
    print(root,flush=True)
    isolate(root)
    p, base, after = prepare(root)
    print('PASS WalkJoin',len(base),PIN,flush=True)
    outputs = probes(p,root) | loopbacks(p,root)
    outputs['saved.csv'] = saved(root)
    need(snapshot(p)==after and snapshot(SOURCE)==base,'changed project')
    for key, raw in outputs.items(): write(root/'evidence'/key,raw)
    print('PASS',root,flush=True)


if __name__=='__main__': main()
