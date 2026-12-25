"""Verify every imported/source pixel input and take a provenance snapshot before baking."""
from pathlib import Path
from hashlib import sha256
import json
OUT=Path(__file__).resolve().parents[1]
A=OUT.parent
ROOT=A.parents[4]
H7=A.parent/'H7';BASE=H7/'v02';B=BASE/'B';B1=BASE/'B1';CLEAN=H7/'clean-b';H8=A;V=A.parent/'horizontal-draw-v2/action/v05'
def digest(p):return sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
def verify():
    checks=read(B1/'checks.json')['sha256']
    base=read(B/'checks.json')['files']
    required_b=['.agents/art/swordsman/2026-12-25/H7/v02/source/art.py','.agents/art/swordsman/2026-12-25/H7/v02/palette.csv','.agents/art/swordsman/2026-12-25/H1/palette.csv','Assets/Art/Characters/Swordsman/IdleV2/hero_idle_0.png','.agents/art/swordsman/2026-12-25/H7/v02/B/source/draw.py']
    for key in required_b:
        path=ROOT/Path(key)
        assert digest(path)==base[key],('B-source mismatch',key,digest(path),base[key])
    for label,path,manifest_key in [('Head',B1/'pixel/Head.png','B1/Head.png'),('Expression',B1/'pixel/Expression.png','B1/Expression.png'),('anchors',B1/'poses/anchors.json','B1/anchors.json')]:
        actual=digest(path);assert actual==checks[manifest_key],('B1 frozen mismatch',label,actual,checks[manifest_key])
    rb=read(H8/'readback.json')
    for rel,expected in rb['source'].items():
        path=H8.parent/Path(rel.replace('\\','/'))
        actual=digest(path);assert actual==expected,('H8 rig source mismatch',rel,actual,expected)
    replay=read(H8/'v02/diff.json')['prefix_sha256']
    for t,expected in replay.items():
        path=V/'frames/main'/f'{int(t):03}.png';actual=digest(path)
        assert actual==expected,('H7 prefix mismatch',str(t),actual,expected)
    files=[B/'checks.json',B1/'checks.json',B1/'pixel/Head.png',B1/'pixel/Expression.png',B1/'poses/anchors.json',*[(ROOT/Path(k)) for k in required_b],CLEAN/'source/body.py',CLEAN/'source/poses.py',CLEAN/'poses/anchors.json',CLEAN/'timing.csv',CLEAN/'pixel/300/Full.png',CLEAN/'pixel/300/Body.png',H8/'readback.json',H8/'readback.py',H8/'timing.csv',H8/'v02/diff.json',*(V/'frames/main'/f'{int(t):03}.png' for t in replay)]
    snapshot={str(p.relative_to(ROOT)).replace('\\','/'):digest(p) for p in files}
    out=Path(__file__).resolve().parents[1]/'source-provenance.json';out.write_text(json.dumps({'verified_against':'H7/v02/B/checks.json and H7/v02/B1/checks.json','inputs':snapshot},indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print('verified',len(snapshot),'pixel/source inputs; B1 hashes match frozen manifest; wrote',out)
if __name__=='__main__':verify()
