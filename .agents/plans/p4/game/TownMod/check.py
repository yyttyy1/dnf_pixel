"""Run the V14 offline render, input and campaign probes only in a private TownMod build."""
import argparse
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from runpy import run_path
from PIL import Image
from join import (HERE, WORK, SKIN, BASE, FINAL, PREP, CANVAS, ADV, HUD, ART, RT, TOWN, digest,
                  need, edit, write, examples, listing, snapshot, manifest, rollback)


def load(folder,name):
    # Older packs import their own `join` and `verify`; give each its own scope.
    saved={k:sys.modules.pop(k,None) for k in ('join','verify')}
    sys.path.insert(0,str(folder))
    try:
        return run_path(str(folder/name))
    finally:
        sys.path.pop(0)
        for k,module in saved.items():
            sys.modules.pop(k,None)
            if module: sys.modules[k]=module


def local(case,folder):
    for k,data in examples().items(): write(case/folder/k,data)
    return case/folder/'Mods'


def artwork(p,case):
    # Also inspect the *shipping* sample ZIP, not just the source folders.
    with zipfile.ZipFile(HERE/'examples.zip') as z:
        files=examples()
        need(len(z.infolist())==len(files) and {Path(k):z.read(k) for k in z.namelist()}==files,'example archive')
    p52=PREP/'P52'
    rows=json.loads((p52/'slots.json').read_bytes())
    need(digest((p/ART/'town_base.bytes').read_bytes())==rows['map'],'map basis')
    from PIL import ImageChops
    boxes={r['slot']:(r['x'],r['y'],r['x']+64,r['y']+32) for r in rows['slots']}
    states=[f for f in (p/ART).glob('town_*.bytes') if f.stem!='town_base']
    lamps=[p/ART/'Festival'/(k+'.bytes') for k in ('copper_leaf','paper_kite')]
    need(len(states)==7 and len(boxes)==4,'protected state count')
    for file in states+lamps:
        with Image.open(file) as layer:
            need(layer.size==(1536,864) and layer.mode=='RGBA' and layer.getchannel('A').getbbox(),file)
            for rect in boxes.values(): need(not layer.crop(rect).getchannel('A').getbbox(),file)
    sheet=Image.new('RGB',(1020,540),'#211f2b')
    for i,lamp in enumerate([None,None,*lamps]):
        original=Image.open(p/ART/'town_base.bytes').convert('RGBA')
        active=original.copy()
        visible=[name for name in boxes if i and (lamp or name!='festival')]
        for name in visible:
            tile=Image.open(PREP/'P66/Mods/Towns/jade-koi'/(name+'.png')).convert('RGBA')
            active.alpha_composite(tile,boxes[name][:2])
        if lamp:
            layer=Image.open(lamp).convert('RGBA')
            original.alpha_composite(layer); active.alpha_composite(layer)
        diff=ImageChops.difference(active.convert('RGB'),original.convert('RGB'))
        for j,(name,rect) in enumerate(boxes.items()):
            need(bool(diff.crop(rect).getbbox())==(name in visible),name)
            diff.paste('black',rect)
            x,y,w,h=rect
            crop=active.crop((x-8,y-4,w+8,h+4)).resize((240,120),Image.Resampling.NEAREST)
            sheet.paste(crop,(12+252*j,12+132*i))
        need(not diff.getbbox(),'pixels outside approved slots')
    sheet.save(case/'tiles.png')
    print('PASS four slots outside seven story layers and both lamps, no changed RGB outside slots')
    print('PASS optional examples.zip',len(files),'files',flush=True)


def wardrobe(p,case,sj):
    files=sj['sources'](p,case,True)
    files.remove(p/ADV/'LanternAudio.cs')  # the UI recorder has no battle sound device
    prior=sj['prior']
    f=p/RT/'Features'
    files.extend((p/TOWN).glob('*.cs'))
    files.extend([p/CANVAS,p/ADV/'QuayCanvas.cs',f/'lanternTown/LanternTown.cs'])
    def add(name,text):
        out=case/(name+'.cs')
        write(out,text.encode())
        files.append(out)
    add('Board',prior.part(f/'lanternTown/LanternBoard.cs','using DnfPixel.LanternWalk;', '    public sealed partial class M4Game')+'}\n')
    add('Lantern','using UnityEngine; using DnfPixel.SideAdventures;\n'+prior.part(f/'lanternTown/LanternView.cs',
        'namespace DnfPixel.Adventure','    public sealed partial class M4Game')+'}\n')
    files.remove(SKIN/'Neighbours.cs')
    text=(SKIN/'Neighbours.cs').read_text('utf8')
    text=text.replace('File.WriteAllText(future,"synthetic future choice");','Check(!File.Exists(future),"fresh 06A");')
    text=text.replace('store.Packs.Count==6','store.Packs.Count==7').replace('six resident slots','seven resident slots')
    text=text.replace('File.ReadAllText(future)=="synthetic future choice" && ResidentModSlot.Find("guard","06A")==null',
                      '!File.Exists(future) && ResidentModSlot.Find("guard","06A")!=null').replace('V13','V14')
    add('Neighbours',text)
    probe=case/'Actions.cs'
    shell=case/'Renderer.cs'
    edit(shell,'cloth?".bytes"','cloth || name.StartsWith("TownV02/")?".bytes"')
    edit(shell,'if (tex.pixels==null)','if (tex.image) { o.disposed=true; return; } if (tex.pixels==null)')
    edit(shell,'internal static void DrawTexture(Rect r,Texture2D t){}','internal static void DrawTexture(Rect r,Texture2D t)=>Record(r,t,default);')
    edit(probe,'    partial class Texture2D { internal string name; }',prior.part(PREP/'P91/Draw.cs','    partial class Texture2D','    partial struct Vector2'))
    edit(probe,'using System;', 'using System; using System.Buffers.Binary;')
    edit(probe,'            Neighbours();','            TownCases();\n            Neighbours();\n            canvas.Dispose();')
    edit(probe,'OpenFittingRoom(); TryMod(null);','OpenFittingRoom(); OpenTownMods(); TryMod(null);')
    edit(probe,'ResidentModView.Bind(LocalClothesRoot); canvas.Appearance',
         'ResidentModView.Bind(LocalClothesRoot); canvas.ClearScenery(); canvas.LoadScenery(LocalClothesRoot); canvas.Appearance')
    hooks=case/'GameHooks.cs'
    needle=prior.part(p/CANVAS,'        internal void Outfit(', '        internal void Draw(')
    edit(hooks,needle,'')
    line,=[s for s in (p/HUD).read_text('utf8').splitlines() if '"镇景 Mod"' in s]
    edit(hooks,'        void HudEntry()', '        void StreetEntry() {\n'+line+'\n        }\n        void HudEntry()')
    files.append(HERE/'TownCases.cs')
    sj['compile_probe'](case,files)
    mods=local(case,'local-appearance')
    for npc,key in [('smith','01A'),('bard','02B'),('mage','04A'),('mayor','05B'),('guard','06A'),('guard','06B')]:
        sj['example'](p/'Assets/Resources/P4/idle'/(key+'.png'),mods,npc)
    before=snapshot(mods)
    result=subprocess.run(['dotnet','Probe.dll',p/'Assets'],cwd=case,check=True,stdout=subprocess.PIPE)
    need(before==snapshot(mods),'modified samples')
    write(case/'replay.txt',result.stdout.replace(b'\r\n',b'\n'))
    print((case/'replay.txt').read_text('utf8'),flush=True)
    load(PREP/'P91','verify.py')['comparison'](case,p/'Assets/Resources')


def routes(p,case,sj):
    sys.modules.pop('join',None)
    sys.path.insert(0,str(HERE.parent/'V14'))
    v14=run_path(str(HERE.parent/'V14/check.py'))
    matrix=v14['matrix']
    p52=PREP/'P52'
    def with_town(p,run):
        files=set(matrix(p,run))
        rt=run/'Project'/RT
        for sub,pattern in [('townMods','*.cs'),('residents','ResidentMod*.cs')]:
            files.update((rt/'Features'/sub).glob(pattern))
        files.update(rt/'Features/wardrobe'/('SkinMod'+s+'.cs') for s in ('Png','Manifest','Files'))
        files.add(HERE/'TownRoutes.cs')
        mods=local(run,'synthetic')
        for key in ('06A','06B'):
            sj['example'](p/'Assets/Resources/P4/idle'/(key+'.png'),mods,'guard')
        write(run/'samples.sha256',listing(snapshot(mods)))
        rec=run/'Recorder.cs'
        edit(rec,'if(o!=null) o.dead=true;', 'if (o && o.name?.StartsWith("townMod:")==true) Texture2D.Live--; if(o!=null) o.dead=true;')
        edit(rec,'public bool LoadImage(byte[] b,bool ro=true)', '''
        public static int Live, Fail;
        public void LoadRawTextureData(byte[] b) {
            if (--Fail==0) throw new IOException("upload failure");
            if(b.Length!=width*height*4) throw new Exception("invalid upload");
            name="townMod:"+Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(b)); Live++;
        }
        public void Apply(bool m,bool r){ if(m || !r) throw new Exception("texture flags"); }
        public bool LoadImage(byte[] b,bool ro=true)''')
        check=run/'Check.cs'
        edit(check,'canvas=new TownCanvas(); AttachTravel();','canvas=new TownCanvas(); canvas.LoadScenery(Path.GetFullPath("synthetic")); AttachTravel();')
        edit(check,'run.CheckLantern(); run.DoneFestival();','run.CheckScenery(); run.CheckLantern(); run.DoneFestival();')
        edit(check,'PrepareVersion(road); var before=', 'EnableTown(); PrepareVersion(road); var before=')
        edit(check,'Must(game.TrackJournal(Tour),"track tour");','Must(game.TrackJournal(Tour),"track tour"); CheckLead();')
        edit(check,'Wardrobe(); CheckLamp(); CheckBackup();','Wardrobe(); CheckLamp(); CheckBackup(); Guards();')
        edit(check,'Layer(title,scene);', '''Must(GUI.draws.Count(d=>Mod(d.name))==(scene==LanternScene.Off?3:4),"native layers + town");
                        Layer(title,scene);''')
        edit(check,'        public static void Main()', (p52/'Cases.cs.in').read_text('utf8').replace(
          'path=Path.Combine(Directory.CreateDirectory(job+road).FullName,"save.json");', 'StartSeat(job,road+"-town");').replace(
          'path=Path.Combine(Directory.CreateDirectory("chapter-"+road+chapter).FullName,"save.json");',
          'seat="default"; path=Path.Combine(Directory.CreateDirectory("chapter-"+road+chapter).FullName,"save.json");')+'\n        public static void Main()')
        tiles=[]
        slots=json.loads((p52/'slots.json').read_bytes())['slots']
        for s in slots:
            img=Image.open(mods/'Towns/jade-koi'/(s['slot']+'.png')).convert('RGBA')
            sha=digest(img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()).upper()
            tiles.append(f"{s['slot']} {s['x']} {s['y']} townMod:{sha}")
        write(run/'tiles.txt','\n'.join(tiles).encode())
        return sorted(files)
    v14['compile_project'].__globals__['matrix']=with_town
    run=case/'matrix'
    v14['compile_project'](p,run,with_town)
    v14['run'](run,'run','Game.dll')
    need((run/'samples.sha256').read_bytes()==listing(snapshot(run/'synthetic/Mods')),'altered packs')
    for k in ('routes.csv','layers.csv'):
        need((run/k).read_bytes()==(HERE.parent/'V14'/k).read_bytes(),'V14 replay mismatch: '+k)
    print('PASS exact V14 routes and layers, unchanged examples',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('--parent',type=Path,default=BASE)
    parser.add_argument('--only',choices=['compile','art','wardrobe','routes','rollback'])
    args=parser.parse_args()
    p=args.project.resolve(strict=True)
    need(not sys.flags.optimize and p.is_relative_to(WORK) and p.name=='Project',p)
    need(snapshot(p)==manifest(p.parent/'candidate.sha256',FINAL),'candidate drift')
    sj=load(SKIN,'verify.py')
    case=Path(tempfile.mkdtemp(dir=p.parent,prefix='check-'))
    print(case,flush=True)
    if args.only in (None,'compile'): sj['prior'].compile_game(p)
    if args.only in (None,'art'): artwork(p,case)
    if args.only in (None,'wardrobe'): wardrobe(p,case,sj)
    if args.only in (None,'routes'): routes(p,case,sj)
    if args.only in (None,'rollback'): rollback(p,args.parent.resolve(strict=True))
