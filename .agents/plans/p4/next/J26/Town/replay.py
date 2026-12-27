"""Run the J43 dual gate suite with additional HUD and save probes in an isolated case."""
from pathlib import Path
import importlib.util
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
J43 = HERE.parents[1]/'J43'
sys.path.insert(0,str(J43))
import merge
from merge import require, sha, replace, text, put

source = merge.TMP/'p4-j26/Project'
work = merge.TMP/'p4-j26-town'
import overlay

def probe(case,dual):
    require(dual and case.parent==work, 'isolated dual only')
    suite.HERE = case
    cases = replace(text(J43/'Cases.cs.in'), 'LateRumors();', 'LateRumors(); ExtraTrip();')
    cases = replace(cases, 'bool quay=world.AtQuay;', '''if(key.StartsWith("prompt-")) CheckChallenge(world.Prompt);
            bool quay=world.AtQuay;''')
    put(case/'Cases.cs.in',text(HERE/'TownExtra.cs.in')+'\n'+cases)
    dual_cases = replace(text(J43/'Dual.cs.in'),'Record("staff-west");', 'Record("staff-west"); ExtraTrip();')
    dual_cases = replace(dual_cases,'for(int attempt=0;', 'byte[] firstReceipt=null;\n            for(int attempt=0;')
    dual_cases = replace(dual_cases,'Record("staff-handoff");', 'Record("staff-handoff"); firstReceipt=File.ReadAllBytes(path);')
    dual_cases = replace(dual_cases,'world.ChooseExit(1); Landing(4);','world.ChooseExit(1); Landing(4); Must(firstReceipt.SequenceEqual(File.ReadAllBytes(path)),"staff repeat paid again");')
    put(case/'Dual.cs.in',dual_cases)
    recorder = replace(text(J43/'Recorder.cs.in'),'void Panel(float x,float y,float w,float h){}',
                       'void Panel(float x,float y,float w,float h)=>boxes.Add(new Rect(x,y,w,h));')
    recorder = replace(recorder,'=>captions.Add(s);','{ boxes.Add(new Rect(x,y,w,height)); captions.Add(s); }')
    recorder = replace(recorder,'{captions.Add(s); return false;}','{boxes.Add(new Rect(x,y,w,50)); captions.Add(s); return false;}')
    put(case/'Recorder.cs.in',recorder)
    original(case,dual)
    overlay.check(case/'Project',case/'images')

if __name__=='__main__':
    require(sha(J43/'run.py')=='caf92fccd3e71e1fb571679812dc30bd3e8e2934a1a93fe2854bb076e5ce2658','J43 drift')
    require(work.resolve()==work and source.resolve(strict=True)==source, 'redirected')
    pin=sha(source.parent/'candidate.sha256')
    work.mkdir(exist_ok=True)
    merge.WORK = work
    # The J43 probe predates J52's combat observer. Include it and the jump clock it reads.
    runner = Path(tempfile.mkdtemp(prefix='entry-',dir=work))/'run.py'
    put(runner,replace(text(J43/'run.py'),'forge/ForgeBook', 'forge/ForgeBook j52/SummonPose j52/SignalTable hero/BattleHeroPose'))
    spec=importlib.util.spec_from_file_location('j26_run',runner)
    suite=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(suite)
    original=suite.probe
    sys.argv=[str(J43/'run.py'),'--project',str(source),'--pin',pin,'--dual']
    suite.probe=probe
    suite.main()
