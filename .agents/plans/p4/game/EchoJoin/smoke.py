"""Managed compilation and direct decoding, using the existing J16 and V13 harnesses."""
import json
import re
from pathlib import Path
from ready import P4, need, read, write, sha, tools

HERE = Path(__file__).resolve().parent


def fixture(project,case,sources):
    profiles = P4/'prep/P16/Checks/RaidProfiles.cs'
    read(profiles,'f41fe8c75b1fc256e9fda9c4e3887cb0db00e2a80dadbcdacc75e60fc2bfdc57')
    sources.extend([profiles,HERE/'Read.cs'])


def test(run,qa):
    tables = {}
    for name in ('Walk','Solo'):
        project = run/name/'Project'
        out = qa/name
        out.mkdir(parents=True)
        groups = tools['compile_groups'](out,project)
        need(groups==json.loads(read(P4/'game/WalkJoin/groups.json')), 'different compilation groups')
        warnings = re.findall(rb'CS\d{4}',read(out/'offline/compiler.log'))
        need(warnings==[b'CS0169']*4,warnings)
        write(out/'groups.json',json.dumps(groups,indent=2).encode())
        print(name,'four groups compiled;',len(warnings),'CS0169',flush=True)
        for label,src in [('rollback',run/name/'rollback/Project'),('fixed',project)]:
            case = out/label
            tools['compile_project'](src,case,fixture)
            result = tools['run'](case,'read','Game.dll',label)
            need(result.strip()==f'PASS {label} rows=14'.encode(),result)
            data = read(case/'read.csv')
            need(data.count(b'BAD_ROUND')==(8 if label=='rollback' else 0),label)
            need(tables.setdefault(label,data)==data,'different builds across entries')
            print(name,label,sha(data),flush=True)
    need(tables['rollback'].replace(b'BAD_ROUND',b'OK')==tables['fixed'],'wire fingerprints changed')
    print('PASS 14 matching wire fingerprints across both entries and both rollbacks',flush=True)
