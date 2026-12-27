"""V14 local appearances. Always build into a new directory under our own scratch tree."""
import argparse
import difflib
import json
import re
import sys
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from runpy import run_path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
AG = HERE.parents[3]
PREP = HERE.parents[1] / 'prep'
SKIN = HERE.parent / 'SkinJoin'
BASE = AG / 'tmp/p4-game-v14/Project'
WORK = AG / 'tmp/p4-game-townmod'
V14 = 'b13a654ca6f2510ec50e3779f266faf47f5c3f551d0cf54dee2481ffc8ffa421'
FINAL = '0d26677d7d93448bfa1f0ca9e6cab156fea423b455f2471b1918cec132c8bd7d'
RT = Path('Assets/Campaign/Runtime')
ADV = RT / 'Adventure'
TOWN = RT / 'Features/townMods'
ART = Path('Assets/Resources/TownV02')
HUD, APP, ATLAS, CANVAS = (ADV/(x+'.cs') for x in ('CampaignHud','M4Game','TownAtlas','TownCanvas'))


def need(test, why):
    if not test:
        raise ValueError('TownMod: '+str(why))


def digest(data):
    return sha256(data).hexdigest()


def manifest(file, expected):
    raw = file.read_bytes()
    need(expected and digest(raw) == expected, file)
    return {Path(s[66:]):s[:64] for s in raw.decode().splitlines()}


def listing(rows):
    return ''.join(f'{rows[k]}  {k.as_posix()}\n' for k in sorted(rows,key=Path.as_posix)).encode()


def snapshot(project):
    def one(file):
        return file.relative_to(project), digest(file.read_bytes())
    with ThreadPoolExecutor(6) as pool:
        return dict(pool.map(one, (f for f in project.rglob('*') if f.is_file())))


def private(p):
    need(p.name=='Project' and p.resolve(strict=True)==p and p.is_relative_to(WORK), p)
    need(not (p.parent/'candidate.sha256').exists(),'already sealed')


def write(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open('xb') as f:
        f.write(data)


def clone(rows, dest, source):
    need(dest.resolve()==dest and dest.is_relative_to(WORK) and not dest.exists(),dest)
    def one(key):
        data=(source(key)/key).read_bytes()
        need(digest(data)==rows[key],key)
        write(dest/key,data)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(one, rows))


def changed(rows, before):
    need(before.keys() <= rows.keys(), 'unexpected removals')
    return {k:v for k,v in rows.items() if before.get(k)!=v}


def zip_rows(path, files):
    with zipfile.ZipFile(path,'x') as z:
        for k in sorted(files,key=Path.as_posix):
            z.writestr(zipfile.ZipInfo(k.as_posix()),files[k],compress_type=zipfile.ZIP_DEFLATED)


def overlay(p, before, target, folder, skip=()):
    delta=changed(target,before)
    need(listing(delta)==(folder/'delta.sha256').read_bytes(),folder)
    with zipfile.ZipFile(folder/'overlay.zip') as z:
        need(sorted(z.namelist())==sorted(k.as_posix() for k in delta),'unexpected overlay files')
        for k,pin in delta.items():
            data=z.read(k.as_posix())
            need(digest(data)==pin,k)
            if k in skip: continue
            if k in before:
                need(digest((p/k).read_bytes())==before[k],k)
                (p/k).write_bytes(data)
            else:
                write(p/k,data)


def edit(path, old, new):
    raw=path.read_bytes()
    sep=b'\r\n' if b'\r\n' in raw else b'\n'
    a,b=[s.encode().replace(b'\n',sep) for s in (old,new)]
    need(raw.count(a)==1, f'{path.name}: {old}')
    path.write_bytes(raw.replace(a,b))


def appearance(p):
    private(p)
    sj=run_path(str(SKIN/'join.py'))
    v13=manifest(HERE.parent/'V13/candidate.sha256',sj['V13'])
    skin=manifest(SKIN/'skin/candidate.sha256',sj['PINS']['skin'])
    npc=manifest(SKIN/'npc/candidate.sha256',sj['PINS']['npc'])
    # Only these two V13 skin hooks overlap V14. Resolve on V14, never restore V13 UI.
    overlay(p,v13,skin,SKIN/'skin',(HUD,APP))
    text=(p/HUD).read_text('utf8')
    edit(p/HUD,text[text.index('        void ChangeOutfit()'):text.index('        void StreetMap()')], '')
    edit(p/HUD,'"切换外观")) { ChangeOutfit();','"试衣镜")) { OpenFittingRoom();')
    edit(p/APP,'view?.Dispose(); canvas?.Dispose();','view?.Dispose(); canvas?.Dispose();\n            ReleaseSkinMods();')
    sj['residents'](p,True)
    # V14 owns actual skin choice including 06A, missing dress and festival timing.
    special={APP,HUD,sj['RES']/'ResidentStreet.cs',sj['RES']/'ResidentModAtlas.cs'}
    for k,h in changed(npc,v13).items():
        if k not in special: need(digest((p/k).read_bytes())==h,k)
    for file,anchor in [(HUD,'DrawLanternNotice();'),(APP,'world?.Ferries.Close();'),
        (sj['P91']['FEST'],'ResidentModView.Resolve(id, skin, image, idle)'),
        (sj['RES']/'ResidentStreet.cs','ResidentStreet.ActiveSkin(npc.id, world.GuardInFestivalDress)')]:
        need(anchor in (p/file).read_text('utf8'),anchor)


def town(p):
    """Town-only hooks, after the V14 version of SkinJoin. Keep the canvas profile explicit."""
    private(p)
    src=PREP/'P52'
    slots=json.loads((src/'slots.json').read_bytes())
    basis=slots.pop('basis')
    need(digest(json.dumps(slots,separators=(',',':')).encode())==basis and
         digest((p/ART/'town_base.bytes').read_bytes())==slots['map'],'town or slots changed')
    need(not (p/TOWN).exists() and not (p/TOWN.with_suffix('.meta')).exists(),'already installed')
    for item in [TOWN,*(TOWN/(name+'.cs') for name in ('TownModStore','TownModPanel','TownModView'))]:
        guid=digest(('dnf-p52/'+item.as_posix()).encode())[:32]
        meta=f'fileFormatVersion: 2\nguid: {guid}\n'
        if item==TOWN: meta+='folderAsset: yes\n'
        else: write(p/item,(src/'Runtime/Features/townMods'/item.name).read_bytes())
        write(Path(str(p/item)+'.meta'),meta.encode())
    view=p/TOWN/'TownModView.cs'
    edit(view,'void LoadScenery()', '''internal bool TownLampVisible(WorldDriver world) => FestivalTexture(world.StreetLamps);

        internal void LoadScenery(string localRoot)''')
    edit(view,'new TownModStore(Bytes("town_base"))','new TownModStore(Bytes("town_base"), localRoot)')
    edit(p/APP,'ResidentModView.Bind(LocalClothesRoot);',
         'ResidentModView.Bind(LocalClothesRoot);\n                canvas.LoadScenery(LocalClothesRoot);')
    edit(p/CANVAS,'Paint(0);\n            if (s.BridgeOpen)', '''Paint(0);
            townArt.Draw(Scenery?.Active, world.MapId, TownLampVisible(world), -2*f.X, -2*f.Y, 2);
            if (s.BridgeOpen)''')
    edit(p/CANVAS,'Paint(0);\n            if(s.BridgeOpen)', '''Paint(0);
            townArt.Draw(Scenery?.Active, world.MapId, FestivalTexture(scene), left, top, scale);
            if(s.BridgeOpen)''')
    edit(p/CANVAS,'DisposeQuay();','ClearScenery();\n            DisposeQuay();')
    edit(p/HUD,'canvas.Overview(world);','''if (!ModLocked && Button(718,25,192,"镇景 Mod")) { OpenTownMods(); return; }
            canvas.Overview(world);''')
    edit(p/ATLAS,'EchoHunt = 102 }','EchoHunt = 102, TownMods = 152 }')
    edit(p/ATLAS,'atlas = next;','if (atlas == AtlasPage.TownMods) canvas.Sample.Dispose();\n            atlas = next;')
    edit(p/ATLAS,'case AtlasPage.Guide: DrawGuide(area); break;', '''case AtlasPage.TownMods: DrawTownMods(); break;
                    case AtlasPage.Guide: DrawGuide(area); break;''')
    panel=p/TOWN/'TownModPanel.cs'
    edit(panel,'            world.Close();', '''            if (ModLocked || world.AtQuay || world.TravelOpen || !game.Walking) return;
            world.Close();''')
    edit(panel,'            RefreshTownMods();','            if (atlas == AtlasPage.TownMods) RefreshTownMods();')
    edit(panel,'void DrawTownMods()\n        {','''void DrawTownMods()
        {
            if (ModLocked) { SetAtlas(AtlasPage.Closed); return; }''')


def patch(p, before, delta):
    data=[]
    for k in sorted(delta,key=Path.as_posix):
        if k.suffix!='.cs': continue
        old=before.get(k,b'').decode().splitlines(True)
        new=(p/k).read_text('utf8').splitlines(True)
        data.extend(difflib.unified_diff(old,new,'a/'+k.as_posix() if k in before else '/dev/null','b/'+k.as_posix()))
    return ''.join(data).encode()


def examples():
    # Ship sample data separately. Neither the installer nor the game activates it by default.
    files={k.relative_to(PREP/name):k.read_bytes() for name in ('P35','P65','P66')
           for k in (PREP/name/'Mods').rglob('*') if k.is_file()}
    with zipfile.ZipFile(PREP/'P66/jade-koi.zip') as z:
        need({Path(k):z.read(k) for k in z.namelist()}=={k:b for k,b in files.items() if k.parts[1]=='Towns'},'P66 example')
    return files


def build(stage,parent,source):
    p=stage/'Project'
    before=manifest(HERE.parent/'V14/candidate.sha256',V14)
    need(snapshot(parent)==before,'not the V14 parent')
    clone(before,p,lambda _:parent)
    if source:
        appearance(p)
        middle=snapshot(p)
        originals={k:(p/k).read_bytes() for k in (APP,HUD,ATLAS,CANVAS)}
        town(p)
    else:
        overlay(p,before,manifest(HERE/'candidate.sha256',FINAL),HERE)
    after=snapshot(p)
    delta=changed(after,before)
    guid=[re.search(rb'^guid: ([a-f0-9]{32})\s*$',(p/k).read_bytes(),re.M)[1] for k in after if k.suffix=='.meta']
    need(len(guid)==len(set(guid)) and all((p/k.with_suffix('')).exists() for k in after if k.suffix=='.meta'),'metadata')
    if source:
        local=changed(after,middle)
        need(local.keys() & middle.keys()==originals.keys(), 'unexpected town edit')
        write(stage/'appearance.sha256',listing(middle))
        write(stage/'town.sha256',listing(local))
        write(stage/'town.patch',patch(p,originals,local))
        zip_rows(stage/'examples.zip',examples())
    write(stage/'candidate.sha256',listing(after))
    write(stage/'delta.sha256',listing(delta))
    write(stage/'changes.patch',patch(p,{k:(parent/k).read_bytes() for k in delta if k in before},delta))
    zip_rows(stage/'overlay.zip',{k:(p/k).read_bytes() for k in delta})
    pin=digest(listing(after))
    print(p,len(after),'files;',len(delta),'delta;',len(before.keys()&delta.keys()),'replacements;',len(guid),'GUID;',pin,flush=True)
    if FINAL: need(pin==FINAL,'candidate drift')
    return after


def rollback(p,parent):
    before=manifest(HERE.parent/'V14/candidate.sha256',V14)
    after=manifest(p.parent/'candidate.sha256',FINAL)
    delta=changed(after,before)
    target=p.parent/'rollback/Project'
    if not target.exists(): clone(before,target,lambda k:parent if k in delta else p)
    need(snapshot(target)==before==snapshot(parent) and snapshot(p)==after,'rollback or input drift')
    print('PASS rollback V14',len(before),'files; intact parent and candidate')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--parent',type=Path,default=BASE)
    ap.add_argument('--from-source',action='store_true')
    args=ap.parse_args()
    WORK.mkdir(exist_ok=True)
    need(WORK.resolve()==WORK and not sys.flags.optimize,WORK)
    stage=Path(tempfile.mkdtemp(dir=WORK,prefix='run-'))
    print(stage,flush=True)
    build(stage,args.parent.resolve(strict=True),args.from_source)

