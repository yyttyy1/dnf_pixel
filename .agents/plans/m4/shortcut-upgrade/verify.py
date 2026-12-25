"""Run isolated, paired bridge and clock journeys through the C3 close and real workshop."""
from pathlib import Path
import runpy, os, subprocess, json, tempfile, sys

HERE = Path(__file__).resolve().parent
M4 = HERE.parent
R = runpy.run_path(str(M4/'balance-review/verify.py'))
read, rows, check, replace = [R[k] for k in ('read','rows','check','replace')]


def prepare(tree):
    stamp = R['J']['assemble'](tree)
    check(stamp == read(M4/'journey/report.json')['inputsSha256'], 'Journey sources changed')
    check(rows(M4/'balance-economy/FirstClear.recommended.delta.csv')[0]['Grants']=='tide_core:1|ash_wood:1','Wood delta')
    R['variants'](tree)
    replace(tree/'Run.ps1',"-ne 'journey'", "-ne 'shortcut-upgrade'")
    f = tree/'Journey.cs'
    replace(f, '            void MainStory()', (HERE/'Shortcut.cs.in').read_text(encoding='utf-8-sig')+'\n            void MainStory()')
    replace(f, 'chapter.EnterChapter("standard", id', 'chapter.EnterChapter(id=="C1-01"?"standard":shortcut, id')
    replace(f, 'if (node == "C1-02" && route.template', 'if (node == "C1-04" && route.template')
    replace(f, 'if (node == "C1-03") Wear', 'if (node == "C1-04") Wear')
    replace(f, '                        chapter.Tick(input);', '''                        if(chapter.BellAvailable && battle.Enemies[0].IsWarning && !rang)
                        { rang=chapter.UseBell(); Check(rang && !chapter.UseBell(),"clock counter"); }
                        chapter.Tick(input);''')
    driver = f.read_text(encoding='utf-8')
    f.write_text(driver[:driver.index('            var config = JsonSerializer.Deserialize<CombatConfig>')]+'''
            var results = new List<object>();
            foreach(var tag in new[]{"000","001"}) {
                var config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllText(Path.Combine(root,"variant-"+tag+".json")),
                    new JsonSerializerOptions {IncludeFields=true});
                var data=new Data(root,config,plan,ledger,routes,regions,nodes,rules,cues);
                foreach(var way in new[]{"bridge","clock"}) foreach(var route in plan.runs)
                foreach(long seed in new long[]{20261224,20261225,20261226,20261244}) {
                    var suffix=$"-{tag}-{way}-{seed}";
                    var session=new Campaign(data,route,suffix){shortcut=way, seed=seed};
                    try {results.Add(new{tag,run=session.Shortcut()});}
                    catch(Exception e) { throw new Exception(route.template+suffix+" "+e.ToString()); }
                }
            }
            File.WriteAllText(Path.Combine(root,"shortcuts.json"),Tape.Encode(results));
        }
    }
}
''',encoding='utf-8')
    return stamp


def run():
    with tempfile.TemporaryDirectory(prefix='run-',dir=HERE) as tmp:
        tree=Path(tmp).resolve()
        check(tree.parent==HERE, 'Expected private path')
        stamp=prepare(tree)
        subprocess.run(['pwsh','-NoProfile','-File','Run.ps1'],cwd=tree,env=dict(os.environ,TMP=tmp,TEMP=tmp,TMPDIR=tmp),check=True)
        data=read(tree/'shortcuts.json')
    return {'journeySha256':stamp,'runs':data}

if __name__=='__main__':
    from compare import compare
    report,paired=HERE/'report.json',HERE/'pairs.csv'
    data=read(report) if '--saved' in sys.argv else run()
    text=compare(data)
    if '--write' in sys.argv:
        report.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
        paired.write_text(text,encoding='utf8',newline='\n')
    check(read(report)==data and paired.read_text(encoding='utf8')==text,'Observed data changed')
    print('PASS', 'saved evidence' if '--saved' in sys.argv else '48 journeys to C3, 480 fights', '24 pairs')
