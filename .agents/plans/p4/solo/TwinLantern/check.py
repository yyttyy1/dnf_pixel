"""TwinJourney15: offline controller replay; only write below .agents/tmp/p4-twinlantern."""
from pathlib import Path
from runpy import run_path
import os, sys, tempfile
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
P4=HERE.parents[1]
TMP=P4.parents[1]/'tmp'
V14=P4/'game/V14'
sys.path.insert(0,str(V14))
from join import RT, need, read, manifest, files, once, write, sha, listing
v=run_path(str(V14/'check.py'))
WALK=HERE.parent/'Win15Walk'
BASE=TMP/'p4-win15walk/ready-ddr9mvch'
PIN='e81a24b16d1572aaaba0cfcd4ed902e1a5041fe2bb547c280e6b177fa9b1551f'
WORK=TMP/'p4-twinlantern'


def part(text,a,b):
    start=text.index(a)
    return text[start:text.index(b,start)]


def probe(p,case):
    selected=set(v['matrix'](p,case))
    selected.remove(V14/'Festival.cs')   # never install V14's stand-in Mist ferry
    rt=case/'Project'/RT
    adv=rt/'Adventure'
    selected.update([adv/'ExpeditionForms.cs',rt/'Eraser/ExpeditionOrders.cs'])
    selected.update([adv/'TownStyle.cs',adv/'TownStyleHud.cs',P4/'game/Merge14/LampBoundary.cs'])
    sys.path.insert(0,str(P4/'game/Join15'))
    dependencies=run_path(str(P4/'game/Join15/verify15.py'))['mirror_dependencies']
    temp=list(selected)
    dependencies(rt,case,temp,True)
    selected=set(temp)
    market=rt/'Features/Market'
    selected.update(market.glob('Market*.cs'))
    selected.update(market/(f+'.cs') for f in ['AuctionContract','AuctionSupply','AuctionBook','ShopCounter','SalvageBench','BagIndex','TradeDesk','TradeSession','TradePair','StreetRoute'])
    for sub,pattern in [('townMods','*.cs'),('residents','ResidentMod*.cs')]:
        selected.update((rt/'Features'/sub).glob(pattern))
    selected.update(rt/'Features/wardrobe'/('SkinMod'+s+'.cs') for s in ('Png','Manifest','Files'))
    selected.update(f for f in adv.glob('Mist*.cs') if f.name!='MistHud.cs')
    selected.update((rt/'MistPilot'/s) for s in ['PilotEncounter.cs','PilotBattle.cs'])
    mist=(adv/'MistHud.cs').read_text('utf8')
    write(case/'MistHud.cs',mist[:mist.index('        bool DrawMistStage()')].encode()+b'        void DrawMist(MistVisit v) => throw new Exception("unexpected mist visit");\n    }\n}\n')
    selected.update([case/'MistHud.cs',HERE/'Lantern.cs'])
    rec=case/'Recorder.cs'
    text=once(rec.read_text('utf8'),'public bool LoadImage(byte[] b,bool ro=true)', '''public void LoadRawTextureData(byte[] b)=>throw new Exception("unexpected mod");
        public void Apply(bool m,bool r)=>throw new Exception("unexpected mod");
        public bool LoadImage(byte[] b,bool ro=true)''')
    rec.write_bytes(once(text,'static class Input {','static class Input { public static bool GetMouseButton(int i)=>false;').encode())
    menu=(rt/'Input/MenuKeys.cs').read_text('utf8')
    write(case/'Menu.cs',(menu.split('    public sealed partial class KeyBindingOverlay')[0]+'}\n').encode())
    selected.add(case/'Menu.cs')
    check=case/'Check.cs'
    text=check.read_text('utf8')
    # Keep the recorder host and town navigation only. No direct wins, demo saves or old pilots.
    text=(text[:text.index('        static QuayMap Specification()')]
          +part(text,'        void Walk(int x,int y)', '        void RouteSites(')
          +part(text,'        static Color Ink,Gold;', '        void Board()')
          +text[text.index('        public static void Main()'):])
    text=once(text,'run.CheckLantern(); run.DoneFestival();','run.LanternSuite();')
    text=once(text,part(text,'    internal static class MenuKeys','\n}\n\nnamespace DnfPixel.Adventure'),'')
    text=once(text,'V14 PASS','TwinLantern PASS')
    text=once(text,part(text,'        int assertions, titles','        FileStream Lock()'),'        int assertions;\n')
    check.write_bytes(text.encode())
    awake=(adv/'M4Game.cs').read_text('utf8')
    # Actual campaign, save version, side owner, keyboard, world and ferry registration, without a scene.
    boot=''.join(part(awake,left,right) for left,right in [
        ('                CampaignDataFolder.UpgradeAdventures', '                bindings ='),
        ('                game.AudioCue', '                InitPreferences();'),
        ('                world = controls.OpenWorld', '                InitWardrobe();')])
    write(case/'Boot.cs',('''using DnfPixel.Input; using System.IO;
namespace DnfPixel.Adventure { public sealed partial class M4Game {
    void Boot(string DataFolder, CharacterRoster roster, string savePath) {
'''+boot+'    }\n} }\n').encode())
    selected.add(case/'Boot.cs')
    return sorted(selected)


def validated_units(case,prod):
    # Reproducible inventory: distinguish intact candidate files from generated harness units.
    src=[Path(line.strip('"')) for line in read(case/'compile.rsp').decode('utf-8-sig').splitlines() if line.endswith('.cs"')]
    units={}
    for path in src:
        key=path.relative_to(case).as_posix() if path.is_relative_to(case) else 'p4/'+path.relative_to(P4).as_posix()
        units[key]=sha(read(path))
        if key.startswith('Project/'): need(units[key]==prod[key[8:]],key)
    need(len(units)==len(src)==270 and sum(k.startswith('Project/') for k in units)==253,'source selection')
    for item in ['FerryDriver','FerryRoutes','FerryHud','LanternVisit','LanternRun','LanternRoute','LanternDuel','MistVisit']:
        need('Project/'+RT+'Adventure/'+item+'.cs' in units,item)
    need(read(case/'compile.log')==b'','compiler diagnostics')
    return listing(units)


def main():
    p=BASE/'Project'
    prod=manifest(WALK/'candidate.sha256',PIN)
    need(len(prod)==2065 and prod==manifest(BASE/'candidate.sha256',PIN)==files(p),'frozen source drift')
    need(WORK.resolve()==WORK,WORK)
    WORK.mkdir(exist_ok=True)
    root=Path(tempfile.mkdtemp(prefix='replay-',dir=WORK))
    print('Source',PIN,len(prod),'files; QA',root,flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
                      **{k:str(root) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    case=root/'lantern'
    v['compile_project'].__globals__['matrix']=probe
    v['compile_project'](p,case,probe)
    units=validated_units(case,prod)
    write(case/'compiled.sha256',units)
    need(read(HERE/'compiled.sha256')==units,'changed harness or source selection')
    log=v['run'](case,'run','Game.dll')
    need(log==read(HERE/'checks.txt') and read(case/'events.csv')==read(HERE/'events.csv'),'replay drift')
    need(prod==files(p),'source changed')
    print('PASS candidate unchanged; compiled inputs, controller events and results match')


if __name__=='__main__': main()
