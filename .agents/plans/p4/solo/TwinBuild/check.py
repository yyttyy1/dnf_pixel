"""Offline rejection checks. No Unity, Player, real profiles or package generation."""
import argparse
import json
from pathlib import Path
import re
import sys
import tempfile
sys.dont_write_bytecode=True
import ship
import twin as t


def check(run,qa):
    t.need(re.fullmatch('run-[a-z0-9_]+',run) and re.fullmatch('qa-[a-z0-9_]+',qa),'run/qa identifiers')
    case=t.OUT/run
    t.need(case.resolve(strict=True)==case and (case/qa).resolve(strict=True)==case/qa,'private run')
    current=case/qa
    report=json.loads(t.read(current/'preflight.json'))
    pin=report['candidate']
    inputs,changes=t.verify_inputs(case,pin)
    t.need(report['project']==t.sha(t.listing(inputs)) and report['rollback']==pin,'wrong project')
    for name,h in report['results'].items(): t.need(ship.digest(current/name)==h,name)
    assets=json.loads(t.read(current/'resources.json'))
    t.need(assets==t.resource_list(case/'Project',inputs),'resource map')
    rejected={}
    def reject(key,call):
        try: call()
        except ValueError as e: rejected[key]=str(e)[:144]
        else: raise ValueError('incorrectly accepted '+key)
    if pin==t.PIN:
        reject('unmerged',lambda:ship.preflight(case,pin,qa,ship.digest(current/'preflight.json')))
    source=t.manifest(case/'candidate.sha256',pin)
    for key,k in [('network',t.FEATURES+'lan/LanPeer.cs'),('profile','ProjectSettings/ProjectSettings.asset'),
                  ('admission',t.ADV+'RaidBuildWire.cs'),('editor','Assets/Editor/BuildCampaign.cs')]:
        changed=source|{k:'0'*64}
        reject(key,lambda:t.check_delta(changed,t.sha(t.listing(changed))))
    missing=source.copy()
    del missing[next(k for k in source if k.endswith('.png'))]
    reject('missing_image',lambda:t.check_delta(missing,t.sha(t.listing(missing))))
    lines=[f"M4 imported: {Path(v['path']).stem} {v['channels']} {v['frames']} {v['rate']}" for v in assets.values() if v['kind']==83]
    def simulate(rows): ship.imports('\r\n'.join(rows)+'\r\n',assets)
    simulate(lines)
    for key,wrong in [('missing_audio',lines[:-1]),('single_class_limit',lines[:47]),('duplicated_audio',lines[:-1]+lines[:1]),
                       ('bad_rate',lines[:-1]+[lines[-1].replace('48000','44100')]),('wrong_frames',lines[:-1]+[re.sub(' \\d+ 48000$',' 1 48000',lines[-1])])]:
        reject(key,lambda:simulate(wrong))
    scratch=Path(tempfile.mkdtemp(prefix='audit-',dir=case))
    docs=ship.handout(scratch)
    files,errors=ship.release.collect(scratch)
    t.need(not errors and docs==files.keys() and len(docs)==3 and
           b'TwinJourney15' in t.read(scratch/'开始游戏.txt'),'guide files')
    result=dict(preflight=ship.digest(current/'preflight.json'),ui_delta=len(changes),
                rejected=rejected,synthetic_audio_rows=len(lines),documents=files,
                script_hashes={f:ship.digest(t.HERE/f) for f in ('twin.py','ship.py','check.py')})
    t.save(scratch/'gates.json',result)
    print('PASS',len(rejected),'rejected;',len(lines),'simulated import rows;',scratch)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('run')
    cli.add_argument('qa')
    args=cli.parse_args()
    check(args.run,args.qa)
