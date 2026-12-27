"""Append the hand-order cells and observers to an unfrozen P39+ Campaign copy."""
from pathlib import Path
from hashlib import sha256
import argparse, json

HERE=Path(__file__).resolve().parent
TMP=HERE.parents[3]/'tmp'
RT=Path('Assets/Campaign/Runtime')
ART=Path('Assets/Resources/P4')
BOOK=ART/'j52/summoner'
LAB=ART/'j56/lab/summoner/index.json'

def encode(data): return json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
def read(p): return json.loads(p.read_bytes())
def array(ns): return 'new[]{'+','.join(map(str,ns))+'}'

def apply(project):
    root=Path(project).absolute()
    if (not root.is_relative_to(TMP) or root.resolve(strict=True)!=root or root.is_relative_to(TMP/'p4-j26')
            or (root.parent/'candidate.sha256').exists() or not (root/RT/'Combat/OrderState.cs').exists()):
        raise ValueError('Need an independent P39+ copy')
    changes={}
    def stage(path,data,new=False):
        f=root/path
        if f.resolve()!=f or (f.exists() if new else not f.exists() or f.stat().st_nlink!=1):
            raise ValueError(f'Unexpected target {path}')
        changes[f]=data
    def change(rel,a,b):
        path=RT/rel
        old=changes[root/path].decode() if root/path in changes else (root/path).read_text('utf8')
        if old.count(a)!=1: raise ValueError(f'Anchor mismatch: {path}: {a}')
        stage(path,old.replace(a,b).encode())
    def meta(path,template=None):
        guid=sha256(('P60/'+path.as_posix()).encode()).hexdigest()
        text=template or 'fileFormatVersion: 2\nguid: '+'0'*32+'\n'
        stage(Path(str(path)+'.meta'),text.replace(text.split('guid: ')[1][:32],guid[:32],1).encode(),True)

    index=read(root/BOOK/'index.json')
    data=read(HERE/'art/index.json')
    actions,steps=[c['frames'] for c in index['clips']]
    if (len(actions),len(steps))!=(376,2048) or any(index[k]!=data[k] for k in ('actor','tones','weapons')):
        raise ValueError('Incompatible J52 slots or palette')
    base=len(actions); firstPage=len(index['pages']); n=len(index['cells'])
    template=(root/BOOK/'page0.png.meta').read_text('utf8')
    for i,page in enumerate(data['pages']):
        target=BOOK/f'page{i+firstPage}.png'
        stage(target,(HERE/f'art/page{i}.png').read_bytes(),True); meta(target,template)
        index['pages'].append(page)
    index['cells'].extend(dict(c,page=c['page']+firstPage) for c in data['cells'])
    for key,rows in [('action',actions),('stride',steps)]:
        for f in data[key]:
            for channel in ('body','hands','weapon','front','back'):
                f[channel]=[v+n if v>0 else -1 for v in f[channel]]
            rows.append(f)
    stage(BOOK/'index.json',encode(index))
    if (root/LAB).exists():
        debug=read(root/LAB)
        for c in data['clips']:
            debug['clips'].append(dict(id=c['label'],duration=c['duration']*1000/120,frames=[
                dict(summonCell=base+1+f['slot'],key=f['key'],ms=f['tick']*1000/120,grip=f['grip'],inspect=False)
                for f in c['frames']]))
        stage(LAB,encode(debug))
    meta(ART/'p60','fileFormatVersion: 2\nguid: '+'0'*32+'\nfolderAsset: yes\n')
    for name in ('ember','stone','wall'):
        target=ART/f'p60/{name}.png'
        stage(target,(HERE/f'art/{name}.png').read_bytes(),True); meta(target,template)
    path=RT/'Features/j52/OrderVisual.cs'
    stage(path,(HERE/'Runtime'/path.name).read_bytes(),True); meta(path)
    fields=[]
    for right,left in zip(data['clips'][:3],data['clips'][3:]):
        name=right['signal']
        ticks=array(f['tick'] for f in right['frames'])
        r,l=[array(base+f['slot'] for f in c['frames']) for c in (right,left)]
        fields.append(f'        internal static readonly Signal {name} = new Signal("{name}", {right["duration"]},\n            {ticks}, {r}, {l});')
    anchor='        internal static readonly Signal BasicCast'
    change('Features/j52/SignalTable.cs',anchor,'\n'.join(fields)+'\n'+anchor)
    anchor='            SummonSignal += RememberSummonPose;'
    change('Combat/SummonBattle.cs',anchor,anchor+'\n            OrderSignal += RememberOrderPose;')
    anchor='            ("summon.command.basic", "cast") => BasicCast,'
    change('Features/j52/SummonPose.cs',anchor,'''            ("summon.command.return_arc", "cast") => ReturnArc,
            ("summon.command.step_wall", "cast") => StepWall,
'''+anchor)
    anchor='            var e = b.PoseReceipt;'
    change('Features/j52/SummonPose.cs',anchor,'''            if (b.OrderArt.Hook(s,out int hook)) { tick = hook; return ReturnHook; }
'''+anchor)
    change('Features/j52/SummonPose.cs','var action = Order(e);','''var action = Order(e);
                if (action == ReturnArc && s.Orders.ArcWindup == 0 && s.Orders.ReturnTicks == 0) action = null;
                if (action == StepWall && s.Orders.WallWindup == 0 && s.Orders.WallTicks == 0) action = null;''')
    art='Adventure/SummonArt.cs'
    change(art,'new SpriteRenderer[8]','new SpriteRenderer[13]')
    change(art,'bool stepping = slot < 256 && b.Walking;',f'''bool stepping = (slot < 256 || slot >= {base}) && b.Walking;
                if (stepping && slot >= {base}) slot -= {base-256};''')
    anchor='            for (int i = 0; i < 3; ++i)'
    change(art,anchor,'''            void OrderFx(int layer, DnfPixel.SummonTactics.OrderVisual.Stamp mark, int dz)
            {
                if (mark.Visible) Place(layer,Frame("p60/wall",mark.Slot,128,128,88,32),
                    mark.X,mark.Y,Mathf.RoundToInt(mark.Y)*3+dz,mark.Facing<0);
            }
            OrderFx(8,b.OrderArt.Barrier(s,true),-2);
            OrderFx(9,b.OrderArt.Barrier(s,false),5);
            for (int j=0;j<3;j++) OrderFx(10+j,b.OrderArt.Stroke(s,j),1);

'''+anchor)
    anchor='                Place(i, frame, x, petY, z + (i == 2 ? 2 : -2), left);'
    change(art,anchor,'''                var mark = i == 0 ? b.OrderArt.Fox(s,x,petY) : i == 2 ? b.OrderArt.Stone(s,x,petY) : default;
                if (mark.Visible)
                {
                    var ordered = Frame("p60/"+name,mark.Slot,ppu:64f/3);
                    int depth = Mathf.RoundToInt(mark.Y)*3+4;
                    if (System.Math.Abs(mark.X-b.X)<58 && System.Math.Abs(mark.Y-b.Y)<36)
                        depth = Mathf.Min(depth,z-2); // Let the hand read through a homecoming or crossing.
                    Place(i, ordered ? ordered : frame, mark.X, mark.Y, depth, mark.Facing<0);
                }
                else Place(i, frame, x, petY, z + (i == 2 ? 2 : -2), left);''')
    for target,content in changes.items():
        target.parent.mkdir(exist_ok=True,parents=True)
        target.write_bytes(content)
    return list(changes)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project',type=Path)
    print('P60 changed',len(apply(cli.parse_args().project)))
