"""Regenerate, pin, compile and replay J51 off-line. Uses only isolated synthetic saves."""
import json
from base import HERE, NEXT, PIN, RT, TEMP, WORK, Path, digest, files, fresh, manifest, read, require, stage
from install import apply, CODE, ART, HOME_ART, LAB

j50=stage.module(NEXT/'J50/check.py')
run=j50.g08.compile_and_run

def rewrite(path,old,new):
    s=path.read_text('utf8')
    require(s.count(old)==1,old)
    path.write_bytes(s.replace(old,new).encode())


def augment(case):
    # J50 already assembles actual core and a second copy of GUI + sprites with draw doubles.
    # Route the real battle chooser to the same doubles, retaining simulation and skill clocks.
    root=case/'Assets/Probe'; project=case/'Project'
    rows=[json.loads(line) for line in (NEXT/'J46/anchors.jsonl').read_bytes().splitlines() if b'swordsman/town/' in line]
    require(len(rows)==296,'town')
    (case/'town.tsv').write_bytes(''.join(f"{r['key'].split('/')[-1]}\t{r['slot']}\n" for r in rows).encode())
    for k in [CODE/'WornActions.cs',*(RT/'Features'/p for p in ('hero/BattleHeroArt.cs',
                'hero/HeroMobilityArt.cs','j14/UnlockedActions.cs'))]:
        s=(project/k).read_text('utf8').replace('UnityEngine','ProbeUnity').replace('namespace DnfPixel.Adventure','namespace Probe')
        s=s.replace('DnfPixel.Adventure.WardrobeMirror','Probe.WardrobeMirror')
        (root/k.name).write_bytes(('using DnfPixel.Adventure;\n'+s).encode())
    mock=root/'Unity.cs'
    rewrite(mock,'public Vector3 localPosition;', 'public Vector3 localPosition,localScale,position; public Quaternion localRotation;')
    rewrite(mock,'struct Vector2 {','struct Quaternion { public static Quaternion identity; } struct Vector2 { public Vector2(float x,float y) { }')
    rewrite(mock,'struct Vector3\n    {','struct Vector3\n    {\n        public static Vector3 one;')
    rewrite(mock,'public struct Color {','public struct Color { public Color(float a,float b,float c) { }')
    rewrite(mock,'ppu != 32','(ppu != 32 && ppu != 16)')
    rewrite(root/'MirrorReplay.cs','static class BattleHeroArt { public static int Outfit; }','')
    rewrite(root/'MirrorReplay.cs','if (mirror.Layered) {','Require(mirror.Layered,"baked frame"); if (mirror.Layered) {')
    rewrite(root/'LayeredHeroSprites.cs','if (disposed || !group) return false;',
            'if (disposed || !group) return false; M4Game.rendered=(clip,slot);')
    check=case/'Check.cs'
    rewrite(check,'for(int k=0;k<35;k++) Show("X",k,face,worn);','''for(int k=0;k<35;k++) Show("X",k,face,worn);
                                foreach(var p in Sweep()) Show(p.Item1,p.Item2,face,worn);''')
    rewrite(check,'if (clip!="X") Require(!layers[0].enabled && !layers[6].enabled,"interrupted FX");','''
                    if (clip=="idle" || clip=="combatIdle" || clip=="hurt" || clip=="town" || clip=="jump")
                        Require(new[]{0,6,7,8,9}.All(k=>!layers[k].enabled),"stale FX");
                    if (sword) CheckLayers(layers,worn,clip,frame,b);
                    ''')
    rewrite(check,'m.RosterId="staff";', 'm.Battles(); m.RosterId="staff";')
    (root/'Actions.cs').write_bytes((HERE/'Actions.cs').read_bytes())
    run(case)


j50.g08.compile_and_run=augment

def validate(project,lab):
    before=files(project)
    require(before==read(project.parent/'j51-output.sha256'),'drift')
    guids=set()
    for p in (project/'Assets').rglob('*'):
        if p.suffix=='.meta': continue
        guid=Path(str(p)+'.meta').read_text('utf8').split('guid: ')[1][:32]
        require(len(guid)==32 and guid not in guids,p)
        guids.add(guid)
    require((project/LAB).is_file()==lab and (project/ART/'j56/lab').is_dir()==lab,'lab leak')
    for folder in [ART/'j56', ART/'j50', HOME_ART]:
        for i in (project/folder).rglob('index.json'):
            if not lab: require(all(s not in i.read_bytes() for s in (b'"grip"',b'"off"',b'"route"',b'"key"',b'"sheet"')),i)
    j50.checks.compile_campaign(project,lab)
    j50.probe(project,lab)
    require(before==files(project),'mutated project')
    print('PASS',len(guids),'GUIDs; checks left input unchanged',flush=True)


def main():
    root=fresh()
    for mode in PIN:
        project=root/mode/'Project'
        apply(project)
        validate(project,mode=='development')
    from proof import verify
    verify(root)

if __name__=='__main__': main()
