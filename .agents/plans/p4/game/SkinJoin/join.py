"""Rebuild either V13 appearance layer in a fresh work tree, never on its parent."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import zipfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PREP = HERE.parents[1] / 'prep'
SKIN = HERE.parent / 'Skin'
TMP = HERE.parents[3] / 'tmp'
WORK = TMP / 'p4-game-skinjoin'
BASE = TMP / 'p4-game-v13'
V13 = 'c937cfffee83ac3d694a6104d7f28cc4eeb0de6ad4839e4f3f6bad08a22517c4'
PINS = {'skin':'6e5b75bc83e8880291f4964647487315acae108b8ac3bee5f9dbe92b0a9df555',
        'npc':'276efe6572ad0c2e198d9026c840e845afc7ea500088acadf6a8a628be8f63e6'}
P91 = run_path(str(PREP/'P91/join.py'))
RT, ADV, STYLE, RES, edit, add, need = (P91[k] for k in ('RT','ADV','STYLE','RES','edit','add','need'))


def digest(data):
    return sha256(data).hexdigest()


def manifest(parent, pin):
    data = (parent/'candidate.sha256').read_bytes()
    need(digest(data)==pin,'wrong parent: '+str(parent))
    rows = {Path(x[66:]):x[:64] for x in data.decode().splitlines()}
    need(all(k.parts[0] in ('Assets','Config','Tools','ProjectSettings','Packages') and '..' not in k.parts for k in rows), 'bad path')
    return rows


def listing(table):
    return ''.join(f'{table[k]}  {k.as_posix()}\n' for k in sorted(table,key=lambda k:k.as_posix())).encode()


def snapshot(p):
    def item(f):
        return f.relative_to(p),digest(f.read_bytes())
    with ThreadPoolExecutor(max_workers=6) as pool:
        return dict(pool.map(item, (f for f in p.rglob('*') if f.is_file())))


def copy_verified(table, target, source):
    need(target.resolve()==target and target.is_relative_to(WORK) and not target.exists(),'new private directory required')
    target.mkdir(parents=True)
    def copy(rel):
        data = (source(rel)/rel).read_bytes()
        need(digest(data)==table[rel],rel)
        dest = target/rel
        dest.parent.mkdir(exist_ok=True, parents=True)
        with dest.open('xb') as out:
            out.write(data)
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(copy, table))


def player(p):
    # J56 index metadata differs from P80. Pin the actual V13 pages and re-bake all
    # seven sheets. The appended sword and summon pages are NOT in J34's overlay.
    P91['skin'](p)
    cmd = ['git','apply','--no-index','--whitespace=error']
    patch = (HERE/'mirror.patch').read_bytes().replace(b'\r\n', b'\n')
    for opts in (['--check'],[]):
        subprocess.run(cmd+opts+['-'], input=patch,cwd=p,check=True,
                       env=dict(os.environ,GIT_CEILING_DIRECTORIES=str(p.parent)))
    add(p,STYLE/'GameMirror.cs',(SKIN/'GameMirror.cs').read_bytes(),'dnf-m-skin/')
    edit(p/STYLE/'SkinModPanel.cs','|| game.Trail.Active;',
         '|| game.Trail.Active ||\n            world.FerryMenu || world.FerryAway || world.Departing || world.Party != null;')
    for path,data in run_path(str(PREP/'P34/cloth.py'))['generate'](p):
        add(p,path.relative_to(p),data,'dnf-p34/')
    for path,text in [(ADV/'M4Game.cs','world?.Ferries.Close();'),(ADV/'CampaignHud.cs','world.DrawFerry();'),
                      (ADV/'CampaignHud.cs','OpenFittingRoom();'),(RT/'Features/j51/WornActions.cs','SwordForms.Arc'),
                      (RT/'Features/j51/WornActions.cs','PrepareCloth(mod);')]:
        need(text in (p/path).read_text('utf8'),text)


def residents(p, festival=False):
    P91['residents'](p,festival)
    # Use the same editor-only sandbox as the player mirror. Bind before any town draw.
    edit(p/ADV/'M4Game.cs','            InitWardrobe();',
         '            InitWardrobe();\n                ResidentModView.Bind(LocalClothesRoot);')
    edit(p/RES/'ResidentModView.cs','internal static ResidentModStore Store => store ??= new ResidentModStore();',
         '''internal static ResidentModStore Store => store ?? throw new InvalidOperationException("居民外观尚未绑定。");
        internal static void Bind(string localRoot)
        {
            Release();
            store = new ResidentModStore(localRoot);
        }''')
    edit(p/RES/'ResidentModView.cs','if (!hasIdle || !original', 'if (store == null || !hasIdle || !original')
    edit(p/RES/'ResidentStreet.cs','            residentIndex = index;',
         '            CloseResidentMods();\n            residentIndex = index;')
    edit(p/RES/'ResidentStreet.cs','"居民外观")) { residentModsOpen',
         '"居民外观") && !ModLocked) { residentModsOpen')
    edit(p/RES/'ResidentModPanel.cs','if (!residentModsOpen) return false;',
         'if (!residentModsOpen) return false;\n            if (ModLocked) { CloseResidentMods(); return false; }')


def finish(stage, before, kind):
    p = stage/'Project'
    after = snapshot(p)
    need(before.keys() <= after.keys(),'unexpected removals')
    delta = {k:h for k,h in after.items() if before.get(k)!=h}
    need(bool(delta), 'empty overlay')
    with zipfile.ZipFile(stage/'overlay.zip','x',zipfile.ZIP_DEFLATED) as z:
        for k in sorted(delta):
            z.writestr(zipfile.ZipInfo(k.as_posix()),(p/k).read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(stage/'overlay.zip') as z:
        need({Path(k):digest(z.read(k)) for k in z.namelist()}==delta,'archive drift')
    (stage/'candidate.sha256').write_bytes(listing(after))
    (stage/'delta.sha256').write_bytes(listing(delta))
    print(kind,len(before),'->',len(after),digest(listing(after)),len(delta),'delta;',len(delta.keys() & before.keys()),'edited',flush=True)
    return after


def build(home, npc=False, archive=False):
    kind = 'npc' if npc else 'skin'
    stage = home/kind
    parent = home/'skin' if npc else BASE
    pin = PINS['skin'] if npc else V13
    before = manifest(parent,pin)
    after = manifest(HERE/kind,PINS[kind])
    delta = {k:h for k,h in after.items() if before.get(k)!=h}
    need((HERE/kind/'delta.sha256').read_bytes()==listing(delta),'pinned delta drift')
    copy_verified(before,stage/'Project',lambda _:parent/'Project')
    if archive:
        with zipfile.ZipFile(HERE/kind/'overlay.zip') as z:
            need(sorted(z.namelist())==sorted(k.as_posix() for k in delta),'unexpected archive paths')
            for k,pin in delta.items():
                data=z.read(k.as_posix())
                need(digest(data)==pin,k)
                target=stage/'Project'/k
                target.parent.mkdir(exist_ok=True,parents=True)
                with target.open('wb' if k in before else 'xb') as stream:
                    stream.write(data)
    else:
        (residents if npc else player)(stage/'Project')
    need(finish(stage,before,kind)==after,'candidate drift')
    return after


def rollback(home,kind):
    stage = home/kind
    parent = home/'skin' if kind=='npc' else BASE
    pin = PINS['skin'] if kind=='npc' else V13
    before = manifest(parent,pin)
    after = manifest(stage,PINS[kind])
    delta = {k:h for k,h in after.items() if before.get(k)!=h}
    need((stage/'delta.sha256').read_bytes()==listing(delta),'delta changed')
    restore = stage/'rollback/Project'
    if not restore.exists():
        copy_verified(before,restore,lambda k:(parent if k in delta else stage)/'Project')
    need(snapshot(restore)==before and snapshot(stage/'Project')==after, 'rollback or replay drift')
    print('PASS rollback',kind,len(before),'files',pin,flush=True)


if __name__=='__main__':
    import tempfile
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--skin-only',action='store_true')
    cli.add_argument('--archive',action='store_true',help='restore from the two verified overlays instead of regenerating')
    args=cli.parse_args()
    need(not sys.flags.optimize,'do not run with -O')
    WORK.mkdir(parents=True,exist_ok=True)
    home=Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))
    print(home,flush=True)
    build(home,archive=args.archive)
    if not args.skin_only:
        build(home,True,archive=args.archive)
