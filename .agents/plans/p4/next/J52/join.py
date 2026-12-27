"""J26 option: layer the tested J25 assembly onto J50 or J50+J51, before applying J52."""
import argparse
import difflib
from pathlib import Path
from stage import SOURCE, TEMP, HERE, RT, J23, files, read, store, digest, require, reference
from apply import guard, edit

ASSEMBLED='5ed7cac7584c4a96ae7a7a9f9fa83895bceb886dd75ae915c6c7a3b018102a7d'
RESOLVE={
    'CampaignHud.cs':'!game.FirstChapterOnly && tab == 1',
    'M4Game.cs':'if (!game.FirstChapterOnly) InitWardrobe();',
    'TownAtlas.cs':'bool TestSeatLocked',
    'FinaleStage.cs':'*',
    'SummonArt.cs':None,'RosterHud.cs':None}


def finale(file):
    edit(file,('        LayeredHeroSprites finalLayers;',
               '        LayeredHeroSprites finalLayers;\n        SummonArt finalCaster;'),
         ('            finalSwordsman.DrawTrial(t,finalLayers,worn);','''            if (t.Caster != null)
            {
                if (finalCaster == null) finalCaster = new SummonArt(trial.transform);
                finalCaster.Draw(t.Caster, hero, finalHero, finalHeroShade, finalLayers, worn);
            }
            else
            {
                finalCaster?.Hide();
                finalSwordsman.DrawTrial(t,finalLayers,worn);
            }'''),
         ('finalLayers?.Dispose();','finalLayers?.Dispose();\n            finalCaster?.Dispose();'))


def weave(dst,base,other):
    # Compute changes by line with the original J23 ancestor. Conflicting policy rows are
    # decided explicitly; unique context is required for all other edits, including insertions.
    if dst.name=='FinaleStage.cs':
        finale(dst)
        return
    original=base.read_text('utf8').splitlines(keepends=True)
    theirs=other.read_text('utf8').splitlines(keepends=True)
    changes=[]
    for how,i,j,a,b in difflib.SequenceMatcher(None,original,theirs,autojunk=False).get_opcodes():
        if how=='equal': continue
        old=''.join(original[i:j]); new=''.join(theirs[a:b])
        if RESOLVE[dst.name] and RESOLVE[dst.name] in old:
            if dst.name!='TownAtlas.cs': continue  # J50 admits both professions.
            old=old.replace(' || page == AtlasPage.Wardrobe','')
            new=new.replace(' || page == AtlasPage.Wardrobe','')
        if not old or dst.read_text('utf8').count(old)!=1:
            old=''.join(original[i-1:i])+old+''.join(original[j:j+1])
            new=''.join(original[i-1:i])+new+''.join(original[j:j+1])
        changes.append((old,new))
    edit(dst,*changes)


def join(project):
    project=guard(project)
    upstream=TEMP/'p4-j25'
    require(digest(upstream/'source.sha256')==J23 and digest(upstream/'candidate.sha256')==ASSEMBLED,'Reverify J25')
    mode='development' if (project/'Assets/Resources/P4/j56/lab').exists() else 'release'
    ref=reference(mode)
    base,other=read(upstream/'source.sha256'),read(upstream/'candidate.sha256')
    before=files(project)
    require(base.keys()<=other.keys(),'unexpected removal')
    delta={k:v for k,v in other.items() if base.get(k)!=v}
    touched={Path(k).name for k in delta if base.get(k)!=ref.get(k)}
    require(touched==set(RESOLVE),touched)
    for k,h in delta.items():
        require(digest(upstream/'Project'/k)==h and ref.get(k)==before.get(k),k)
    for k in sorted(delta):
        dst,src=project/k,upstream/'Project'/k
        if base.get(k)==ref.get(k):
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(src.read_bytes())
        else:
            old=TEMP/'p4-j23/Project'/k
            require(digest(old)==base[k],old)
            weave(dst,old,src)
    final=files(project)
    delta={k:v for k,v in final.items() if before.get(k)!=v}
    require(delta==read(HERE/'j25-on-j50.sha256'),'Unexpected J25-on-J50 join; discard the private copy')
    store(project.parent/'j25-on-j50.sha256',delta)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    join(cli.parse_args().project)
