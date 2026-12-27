"""Optional P108 close verification against the separately locked P95/P88 evidence."""
import sys
sys.dont_write_bytecode = True
import argparse
from pathlib import Path
from runpy import run_path
import tempfile
import check
from check import (HERE, WORK, PREP, TMP, P55, P29, P50, RT, V2, G08, digest, manifest,
                   need, replace, stage, audit_base, audit_forms, read_json)

PIN = 'f0be03a6158e6473d55453ebe363b3825ed5eeab1af6d847b5c6b1fc7118045b'
BASE = '4a714dcfa0c438276ec50aa53b4b33f192fb33b2689d8f28ad8063aab6bdba1e'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--p108',type=Path,default=TMP/'p4-prep-p108/close/Project')
    parser.add_argument('--record',action='store_true',help='refresh P105 combined evidence only')
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK,'redirected workspace')
    root = Path(tempfile.mkdtemp(dir=WORK,prefix='mixed-'))
    print(root,flush=True)
    need(digest((HERE/'evidence.sha256').read_bytes())==BASE,'P105 reference drift')
    for line in (HERE/'evidence.sha256').read_text('utf8').splitlines():
        h,name=line.split('  ',1)
        need(digest((HERE/name).read_bytes())==h,name)
    # Stage uses the standard table and source selectors, in this process only.
    check.CASES={'P108': ('p4-prep-p108/close',PIN)}
    folder = stage(root,argparse.Namespace(p108=args.p108,record=True))['P108']
    if not args.record:
        need((root/'inputs.sha256').read_bytes()==(HERE/'combined-inputs.sha256').read_bytes(),'mixed input drift')
    assets=folder/'Assets'
    trace=folder/RT/'Combat/TraceRecorder.cs'
    # P87 made TraceRecorder partial. Require byte parity with P50 except this declaration.
    original=replace(trace.read_text('utf8'),'public sealed partial class TraceRecorder :','public sealed class TraceRecorder :')
    need(original==(P50/'Runtime/TraceRecorder.cs').read_text('utf8'),'P108 recorder changed')
    trace.write_bytes(original.encode())
    run_path(str(HERE/'trace.py'))['apply'](folder)
    for path in (V2/'Probe.cs',P55/'Runtime/SegmentDiff.cs',PREP/'P54/Runtime/Budget.cs',PREP/'P54/Runtime/Conversion.cs',
                 PREP/'P15/Verify/ExpeditionFixture.cs',HERE/'Sides.cs',HERE/'Chorus.cs'):
        (assets/path.name).write_bytes(path.read_bytes())
    for source in (P29,P55,P50):
        text=replace((source/'Check.cs').read_text('utf8'),'static void Main()','public static void Probe()')
        if source==P50: text=replace(text,'static class Check','static class FrameProbe')
        (assets/(source.name+'.cs')).write_bytes(text.encode())
    (folder/'Check.cs').write_bytes(b'static class Replay { static void Main() { Originals.Probe(); FrameProbe.Probe(); Chorus.Run(); Sides.Run(); } }')
    run_path(str(G08))['compile_and_run'](folder)
    sys.path.insert(0,str(P29))
    p29,p55=run_path(str(P29/'check.py')),run_path(str(P55/'compare.py'))
    base,refs,_=audit_base(folder,p29,p55)
    _,_,forms=audit_forms(folder,p55,refs)
    prior=read_json(HERE/'report.json')
    need(base==prior['stages']['P88Close'] and forms==prior['observer'],'mixed replay mismatch')
    evidence={'combined.py':digest(Path(__file__).read_bytes()),'evidence.sha256':BASE,
              'combined-inputs.sha256':digest((root/'inputs.sha256').read_bytes())}
    for name in ['events.csv','origins.csv','results.csv','review.txt','forms.csv','signals.csv','lengths.csv','sides.csv']:
        data=(folder/name).read_bytes()
        reference=HERE/name if (HERE/name).exists() else P50/name
        need(reference.read_bytes()==data,'mixed delta: '+name)
        evidence['P108/'+name]=digest(data)
    data=manifest(evidence)
    (root/'combined.sha256').write_bytes(data)
    if args.record:
        (HERE/'combined-inputs.sha256').write_bytes((root/'inputs.sha256').read_bytes())
        (HERE/'combined.sha256').write_bytes(data)
    else:
        need((HERE/'combined.sha256').read_bytes()==data,'mixed evidence drift')
    print('PASS P108 close: same original, observer, side and pool evidence',digest(data))


if __name__=='__main__':
    main()
