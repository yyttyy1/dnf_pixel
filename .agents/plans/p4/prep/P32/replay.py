"""Isolated P23 replay with J51's original C# selector and renderer doubles."""
import runpy, shutil, tempfile, subprocess
from build import HERE, WORK, P4, TEMP, ART, RT, J51, sha, require, manifest, Path, load
from install_forms import apply
from base import stage

P23=P4/'prep/P23'
J23=TEMP/'p4-j23/Project'
SOURCE=P4/'next/J51'


def stage_project(project,mode):
    # In this fixture only, J51 owns the original view files (incl. the old finale).
    # J25 + P23 own the simulation. Three-way merge the changed P23 view call sites.
    p=runpy.run_path(str(P23/'check.py'))
    project.mkdir(parents=True)
    p['stage'](project)
    p['configure'](project)
    p['apply_patch'](project,P23/'SoloCore.patch')
    before=manifest(mode)
    base=p['manifest']('p4-j23',p['BASE'])
    for name,h in before.items():
        code=name.endswith('.cs') and name.startswith('Assets/Campaign/Runtime/') and h!=base.get(name)
        if not code and not name.startswith(tuple('Assets/Resources/P4/'+folder+'/' for folder in
                                                   ('j50','j51','j56','hero','j14','mobility'))): continue
        src=J51/mode/'Project'/name
        dst=project/name
        require(sha(src)==h,src)
        dst.parent.mkdir(exist_ok=True,parents=True)
        if dst.name in ('CampaignHud.cs','CombatSliceView.cs','TownAtlas.cs','RosterHud.cs','FinalePose.cs'):
            # Both HUD variants touch the same wardrobe button; use J51's enabled control.
            prefer='--ours' if dst.name=='TownAtlas.cs' else '--theirs'
            result=subprocess.run(['git','merge-file',prefer,'--stdout',dst,J23/name,src],
                                  cwd=project,stdout=subprocess.PIPE,check=True)
            dst.write_bytes(result.stdout)
            if dst.name not in ('TownAtlas.cs','RosterHud.cs'):
                require(b'SwordForms' in result.stdout or b'LiftHeight' in result.stdout,dst)
        else: shutil.copyfile(src,dst)
    apply(project)


def probe(project,mode):
    fixture=stage.module(SOURCE/'check.py')
    run=fixture.run
    rewrite=fixture.rewrite
    def augment(case):
        folder=case/'Assets/Probe'
        text=(project/RT/'p32/SwordFormView.cs').read_text('utf8')
        text=text.replace('UnityEngine','ProbeUnity').replace('namespace DnfPixel.Adventure','namespace Probe')
        (folder/'SwordFormView.cs').write_text('using DnfPixel.Adventure;\n'+text,'utf8')
        # Non-view sampler lives in DnfPixel.Adventure and also needs the probe's local partial.
        for file in ('SwordFormPose.cs','SwordFormKeys.cs'):
            text=(project/RT/'p32'/file).read_text('utf8')
            (folder/file).write_text(text.replace('namespace DnfPixel.Adventure','namespace Probe'),'utf8')
        shutil.copyfile(HERE/'Verify.cs',folder/'Verify.cs')
        # Keep the actual trial code. Only the rendering partial uses Unity doubles.
        final=(project/RT/'finale/FinalePose.cs').read_text('utf8')
        final='using M4.SoloTrial; namespace Probe {\n'+final[final.index('    internal sealed partial class BattleHeroArt'):]
        (folder/'FinaleView.cs').write_text(final.replace('namespace Probe','using DnfPixel.Adventure; namespace Probe'),'utf8')
        m4=P4.parent/'m4'
        inp=(m4/'solo-trial/TrialChecks.cs').read_text('utf-8-sig')
        cmds=inp[inp.index('        static CombatCommand X()'):inp.index('        static string Replay(')]
        pilot=(m4/'trial-gate/TrialInputs.cs.in').read_text('utf-8-sig').replace('// INPUTS',cmds)
        (folder/'TrialInputs.cs').write_text(pilot,'utf8')
        solo=(P23/'SoloCheck.cs').read_text('utf8').split('    static void Main()')[0]+'}\n'
        solo=solo.replace('static void Play(CombatConfig cfg,string id)',
                          'internal static void Play(CombatConfig cfg,string id,Action<TrialGate,bool> draw)')
        solo=solo.replace('                    hit=k-cast+1;','                    draw(t,true); hit=k-cast+1;')
        solo=solo.replace('            seen|=1<<t.Step;','            draw(t,false); seen|=1<<t.Step;')
        (folder/'Solo.cs').write_text(solo,'utf8')
        rewrite(case/'Check.cs','m.Battles(); m.RosterId="staff";', 'm.Forms(); m.RosterId="staff";')
        rewrite(folder/'Actions.cs','foreach(var p in new[]{("combatIdle",6)',
                'foreach(var p in new[]{(SwordForms.Lift,22),(SwordForms.Arc,25),("combatIdle",6)')
        if mode=='development':
            rewrite(folder/'MirrorReplay.cs','IsSwordLook ? 22 : 14','IsSwordLook ? 24 : 14')
            rewrite(folder/'MirrorReplay.cs','IsSwordLook ? 573 : 96','IsSwordLook ? 620 : 96')
        run(case)
    # J51 augments J50's probe after all source files have been staged.
    fixture.run=augment
    fixture.j50.probe(project,mode=='development')


def main():
    WORK.mkdir(exist_ok=True)
    require(WORK.resolve()==WORK,WORK)
    job=Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))
    print(job,flush=True)
    for mode in ('release','development'):
        project=job/mode/'Project'
        stage_project(project,mode)
        probe(project,mode)
    return job

if __name__=='__main__': main()
