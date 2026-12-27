"""Apply to a private P23 + J51 rehearsal only. The target is disposable."""
from build import HERE, WORK, ART, RT, LAB, BASE, PINS, Path, j56, sha, require, manifest, load, save
import argparse, shutil


def splice(project, file, old, new):
    path=project/RT/file
    text=path.read_text('utf8')
    require(text.count(old)==1,file+' changed: '+old)
    path.write_bytes(text.replace(old,new).encode())


def apply(project):
    require(project.absolute()==project.resolve(strict=True) and project.name=='Project' and
            project.is_relative_to(WORK),'Expected isolated P32 rehearsal')
    mode='development' if (project/LAB).is_file() else 'release'
    pinned=manifest(mode)
    spec=load(HERE/'index.json')
    lab=load(project/LAB) if mode=='development' else None
    for item in spec['clips']:
        dest=project/ART/item['group']
        idx=dest/'index.json'
        require(sha(idx)==pinned[idx.relative_to(project).as_posix()],idx)
        book=load(idx)
        require(spec['weapons']==book['weapons'] and spec['tones']==book['tones'],idx)
        original={c['id']:c['frames'] for c in book['clips']}
        pages=len(book['pages']); offset=len(book['cells'])
        for n,page in enumerate(item['pages']):
            src=HERE/'fx'/item['kind']/f'page{n}.png'
            dst=dest/f'page{pages+n}.png'
            for ext in ('','.meta'):
                target=Path(str(dst)+ext)
                require(not target.exists(),target)
                shutil.copyfile(str(src)+ext,target)
            book['pages'].append(page)
        book['cells'].extend(dict(c,page=c['page']+pages) for c in item['cells'])
        poses=[]; debug=[]
        for k,v in enumerate(item['frames']):
            base=original[v['action']][v['slot']]
            # Never copy the base action's F1, crossing wind, ghosts or glints.
            pose={a:base[a] for a in ('body','back','weapon','front','hands','behind')}
            pose['ms']=v['ms']
            require(pose['behind']==v['behind'],v)
            for fx,ids in v['fx'].items():
                pose[fx]=[x+offset if x>0 else -1 for x in ids]
            poses.append(pose)
            debug.append(dict(key=f"swordsman/forms/{item['id']}/{v['ms']}",ms=v['ms'],route=item['id'],
                              slot=k,grip=v['grip'],off=v['off'],behind=v['behind'],inspect=v['ms']==item['hit']))
        book['clips'].append(dict(id=item['id'],duration=item['duration'],frames=poses))
        save(idx,book)
        if lab: lab['clips'].append(dict(id=item['label'],duration=item['duration'],frames=debug))
    if lab:
        save(project/LAB,lab)
        splice(project,'wardrobe/WardrobeLab.cs','if (f.route == "j14") rect.x',
               'if (f.route == "j14" || f.route == DnfPixel.Combat.SwordForms.Arc) rect.x')
    dest=project/RT/'p32'
    dest.mkdir()
    j56.metadata(dest,project)
    for f in (HERE/'Runtime').glob('*.cs'):
        shutil.copyfile(f,dest/f.name)
        j56.metadata(dest/f.name,project)
    splice(project,'j51/WornActions.cs','if (actorId == "swordsman" && clip != "X")',
           'if (actorId == "swordsman" && clip != "X" && clip != DnfPixel.Combat.SwordForms.Arc)')
    splice(project,'hero/BattleHeroArt.cs','            int unlocked = UnlockedFrame(battle);',
           '''            if (SwordFormPose.TryBattle(battle, out int form))
            {
                view.Draw(worn,battle.EquippedSkillId,form,battle.Facing);
                return;
            }
            int unlocked = UnlockedFrame(battle);''')
    splice(project,'finale/FinalePose.cs','            pose.SampleTrial(t);',
           '''            if (t.State == TrialState.Fighting && t.Hp > 0 &&
                SwordFormPose.TryFrame(t.FormId,t.VisualSegment,t.VisualProgress,out int form))
            {
                view.Draw(worn,t.FormId,form,t.Facing);
                return;
            }
            pose.SampleTrial(t);''')
    page='sword/SwordPage.cs'
    splice(project,page,'        void DrawSwordArena(SwordYard room, bool practice = false)',
           '''        readonly SwordDrillArt drillArt = new SwordDrillArt();
        void DrawSwordArena(SwordYard room, bool practice = false)''')
    # The drill's spacing is in simulation pixels. Render 1:1 at the original y=213 ground.
    splice(project,page,'            Cell(swordKnight,8,8,pose,room.Facing,room.Player,150-rise,192,144);',
           '''            if (practice)
                drillArt.Draw(new Rect(Mathf.Round(room.Player)-128,33,256,192),drill.Room,Appearance);
            else Cell(swordKnight,8,8,pose,room.Facing,room.Player,150-rise,192,144);''')
    for condition in ('room.Active >= 0 && room.Active != 8','room.FxLife > 0','room.Wave > 0'):
        splice(project,page,'if ('+condition+')','if (!practice && '+condition+')')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    apply(cli.parse_args().project.absolute())
