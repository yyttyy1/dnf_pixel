"""Compile pinned copies; exercise runtime via managed fixtures and loopback TCP only."""
import argparse, os, runpy, sys, tempfile, traceback
from pathlib import Path
from build import GAME,HERE,TMP,WORK,RT,confirm,read,write,need,index,once
import verify as market
market.WORK=WORK

PINS={'Party':('9424259dac08108f3d5b208be222d278d8338e36fe3f5621c7baf7c7876d7c7a',1921),
      'Town':('b380742994aa97f8a42a99b04daed6b347b362352c7f10b340b0ef2f52c502f4',1984),
      'Mirror':('b85670119536c8ea129c141d0f5aedacd0d108d324ede887b718880bde8e2834',2063)}


def mirror_dependencies(rt,case,files,route):
    # The town recorders have neither the battle viewer nor its input driver.
    # Keep the real seat, mirror, ledger and travel checks. Pair UI is run by lobby.
    files[:]=[f for f in files if f.stem not in ('ReviewScreen','MirrorFocus','MirrorStore')]
    files.extend(f for f in sorted(rt.glob('Mirror*.cs')) if f.stem not in ('MirrorPairEntry','MirrorMap'))
    adv=rt/'Adventure'
    if route:
        files.extend(adv/(x+'.cs') for x in ('MirrorFrame','MirrorRun','MirrorHistory','MirrorSounds','MirrorDojo','HallTrace'))
        files.append(rt/'MirrorMap.cs')
        files.append(rt/'Features/wardrobe/WardrobeStore.cs')
    entry=read(rt/'MirrorPairEntry.cs').decode()
    stub=entry.split('    public sealed partial class M4Game')[0]
    stub+='    internal interface IMirrorFence { void ClearEdges(); }\n'
    if route:
        stub+='''    public sealed partial class M4Game {
        static bool PairEnabled => MirrorPair.Available();
        ExpeditionHall PairDesk => expedition is ExpeditionHall hall && hall.MirrorRoom ? hall : null;
        void BeginPair(bool host)=>throw new Exception("unexpected pair");
        void LeavePair(ExpeditionDestination destination)=>throw new Exception("unexpected pair");
        void PumpPair(float seconds)=>throw new Exception("unexpected pair");
        void ClearPair(){ if(PairDesk!=null) throw new Exception("unexpected pair"); }
    }
'''
    write(case/'MirrorBoundary.cs',(stub+'}\n').encode())
    files.append(case/'MirrorBoundary.cs')


def lamps(p,case,base=market.lamp):
    files=base(p,case)
    rt=case/'Project'/RT
    files.extend([rt/'Adventure/ExpeditionForms.cs',rt/'Eraser/ExpeditionOrders.cs'])
    if p.parent.name!='Party':
        old=GAME/'Merge14/LampBoundary.cs'
        text=once(read(old).decode(),'bool HubMenu() => throw new Exception("Unexpected adventure book");',
                  'bool HubMenu() => atlas==AtlasPage.TownMods || atlas==AtlasPage.Residents ? false : throw new Exception("Unexpected adventure book");')
        write(case/old.name,text.encode()); files[files.index(old)]=case/old.name
    if p.parent.name=='Mirror':
        mirror_dependencies(rt,case,files,True)
        path=case/'Check.cs'
        text=read(path).decode()
        for marker in ['game.Service,seat','game.Service,roster.Selected','root,config','fresh.Service,seat']:
            text=once(text,marker+',14)',marker+',15)')
        path.write_bytes(text.encode())
    return files


market.lamp=lamps


def pages(p,case,sources,base=market.pages):
    base(p,case,sources)
    if p.parent.name=='Party': return
    source=read(p/RT/'Features/townMods/TownModPanel.cs').decode()
    hooks=market.festival.part(source,'        void OpenTownMods()', '        void RefreshTownMods()')
    rec=case/'Recorder.cs'
    text=once(read(rec).decode(),'void CloseWardrobe() {}',hooks+'''
        int refreshed,closedResident;
        bool ModLocked=>world.Party!=null;
        void RefreshTownMods()=>refreshed++;
        void DrawTownMods()=>GUI.Labels.Add("sample-panel");
        void CloseResidentMods()=>closedResident++;
        void CloseWardrobe() {}''')
    text=once(text,'internal sealed partial class PreviewCanvas\n    {','''internal sealed partial class PreviewCanvas
    {
        internal sealed class SampleCounter { public int n; internal void Dispose()=>n++; }
        internal readonly SampleCounter Sample=new SampleCounter();''')
    text=once(text,'            KeyPress(InputKey.Escape); Street();\n            Draw("取消追踪");','''            Draw("镇景 Mod");
            Check(atlas==AtlasPage.TownMods && refreshed==1 && Draw().Contains("sample-panel"),"open custom map");
            Draw("居民"); Check(canvas.Sample.n==1 && atlas==AtlasPage.Residents,"release custom preview");
            Draw("双人大厅"); Check(closedResident==1 && atlas==AtlasPage.Lobby,"release resident preview");
            Draw("交易"); Draw("联机寄售"); Check(exchangeRoom!=null,"open market from lobby");
            Draw("双人大厅"); Check(exchangeRoom==null && atlas==AtlasPage.Lobby,"lobby closes market");
            Draw("返回街上"); Street(); Draw("街区图"); Draw("镇景 Mod");
            KeyPress(InputKey.Escape); Street(); Check(canvas.Sample.n==2 && game.HasJournalPin,"escape custom map");
            Draw("取消追踪");''')
    rec.write_bytes(text.encode())


market.pages=pages


def night(p,case,sources,base=market.night):
    base(p,case,sources)
    if p.parent.name=='Mirror':
        for name,count in [('NightVoyage.cs',2),('NightReplay.cs',4)]:
            path=case/name
            text=read(path).decode()
            need(text.count(',14)')==count,name)
            path.write_bytes(text.replace(',14)',',15)').encode())


market.night=night


def load(path,file):
    saved={k:sys.modules.pop(k,None) for k in ('join','verify','check','replay')}
    paths=sys.path[:]
    sys.path.insert(0,str(path))
    try: return runpy.run_path(str(path/file))
    finally:
        sys.path[:]=paths
        for k,mod in saved.items():
            sys.modules.pop(k,None)
            if mod: sys.modules[k]=mod


def mods(p,out,task):
    town=load(GAME/'TownMod','check.py')
    skin=load(GAME/'SkinJoin','verify.py')
    case=out/task
    case.mkdir()
    if task=='routes':
        def v14(path):
            driver=runpy.run_path(path)
            driver['matrix']=lamps
            return driver
        town['routes'].__globals__['run_path']=v14
        town['routes'](p,case,skin)
        styles=read(case/'matrix/styles.csv').splitlines()
        need(len(set(styles))==len(styles)==271,'five town styles + custom scenery')
    else:
        compile_skin=skin['compile_probe']
        def skin_compile(case,files):
            if p.parent.name=='Mirror': mirror_dependencies(p/RT,case,files,False)
            for pattern in ('Market*','Auction*','StreetRoute'):
                files.extend(sorted((p/RT/'Features/Market').glob(pattern+'.cs')))
            hud=read(p/RT/'Adventure/TownStyleHud.cs').decode()
            write(case/'Style.cs',(hud.split('    public sealed partial class M4Game')[0]+'}\n').encode())
            files.append(case/'Style.cs')
            src=read(GAME/'Merge14/LampBoundary.cs').decode()
            extra=market.festival.part(src,'        sealed class TabBoundary','        bool HubShortcut')
            write(case/'Boundary.cs',('''using System; using UnityEngine;
namespace DnfPixel.Adventure { public sealed partial class M4Game {
''' +extra+'''
        const AtlasPage ExchangePage=(AtlasPage)187;
        void CloseExchange()=>throw new Exception();
        bool HubAllowed(AtlasPage page)=>true;
        bool HubMenu(){ if (!Button(0,0,100,"衣橱")) return false; SetAtlas(AtlasPage.Wardrobe); return true; }
        string HubMailLabel(string value)=>value;
        const AtlasPage TownStylePage=(AtlasPage)190;
        string styleNotice;
        void DrawTownStyle()=>throw new Exception();
} }''').encode())
            files.append(case/'Boundary.cs')
            compile_skin(case,files)
        skin['compile_probe']=skin_compile
        town['wardrobe'](p,case,skin)


def party(p,out,task):
    prior=sys.modules.pop('join',None)
    sys.path.insert(0,str(GAME/'Party'))
    party=runpy.run_path(str(GAME/'Party/check.py'))
    sys.path.pop(0)
    v,p81=party['setup'](out)
    sys.modules.pop('join',None)
    if prior: sys.modules['join']=prior
    case=out/task
    if task=='orders':
        v['copy'](p/v['DATA'],case/'Project'/v['DATA'])
        p81['replay'](case,p)
        need(read(case/'results.txt')==read(GAME/'Party/orders.txt'),'orders regression')
    else:
        need(party['extra'](p,case,v,p81)==read(GAME/'Party/formal.txt'),'formal hall regression')


MIRROR_TASKS=('lobby','trace','solo','raid','journal','chorus','maps')


def journal(p,case,v):
    driver=v['p88']('linked').driver('P90')
    # P90 predates HubJoin's tab counters, separated board and street route.
    # Add their real controls on both passes, masking only Unity's paint event.
    def build(path):
        compiler=runpy.run_path(str(path))['compile_and_run']
        def compile_and_run(folder):
            assets=folder/'Assets'
            if not (assets/'Board.cs').exists():
                rt=folder/RT
                def src(name): return read(rt/(name+'.cs')).decode()
                board=once(src('Features/Market/JournalBoard'),'public sealed partial class M4Game','internal sealed partial class RecordedJournal')
                write(assets/'Board.cs',board.encode())
                route=src('Features/Market/StreetRouteHud').split('        void RouteDot(')[0]
                route=once(route,'public sealed partial class M4Game','internal sealed partial class RecordedJournal')
                route=once(route,'using UnityEngine;', 'using System.Linq; using System.IO;')
                route=once(route,v['part'](route,'            if (Event.current.type', '            int step ='),'')
                extra=v['part'](src('Features/guide/GuideHud'),'        void UpdateGuidePath(', '        void GuideMapTo(')
                extra=once(extra,'TownCanvas.Bytes(variant)','File.ReadAllBytes("Assets/Resources/TownV02/"+variant+".bytes")')
                extra=once(extra,'guideMap = Resources.Load<Texture2D>("P4/guide/" + variant);','')
                def line(name,key):
                    match,=[s for s in src(name).splitlines() if key in s]
                    return match+'\n'
                extra+=line('Adventure/CampaignHud','[] mapSites =')+line('Adventure/QuayHud','bool MapSiteVisible(')
                write(assets/'Street.cs',(route+extra+'''        GuidePath guidePath; double guideX,guideY,j01NextPath;
        bool guideBridge; byte[] guideMask; string guideDestination;
    }}''').encode())
                capture=assets/'Capture.cs'
                text=once(read(capture).decode(),'Draw("已完成")','Draw((journalGroup==JournalGroup.Completed?"›  ":"")+"已完成  "+journal.Tasks.Count(t=>t.In(JournalGroup.Completed)))')
                capture.write_bytes(text.encode())
            compiler(folder)
        return {'compile_and_run':compile_and_run}
    driver.run_path=build
    driver.linked(case/'Project',p,PINS['Mirror'][0])
    need(read(case/'results.txt')==read(v['PREP']/'P90/results.txt'),'journal regression')


def mirror(p,out,task):
    v=load(GAME/'V15','check.py')
    case=out/task
    if task=='archive': v['migrate'](p,p.parent/'rollback/Project',out)
    elif task=='journal': journal(p,case,v)
    elif task in ('solo','maps'):
        driver=v[task]
        driver.__globals__['PIN']=PINS['Mirror'][0]
        driver(p,case)
    else:
        probe=v[task]
        if task=='chorus':
            def probe(p,case,sources):
                v['chorus'](p,case,sources)
                board=read(p/RT/'Features/Market/JournalBoard.cs').decode()
                first=v['part'](board,'string journalFeedback;', 'void DrawJournalBoard()')
                write(case/'First.cs', ('namespace DnfPixel.Adventure { internal sealed partial class RecordedBook { '+first+' }}').encode())
                sources.append(case/'First.cs')
        v['play'](p,case,probe)
        if task=='chorus': need(read(case/'replay.csv')==read(v['PREP']/'P108/replay.csv'),'V15 chorus')
        if task=='raid': need(b'PASS SM-0-drop battles=2 returns=1 drops=3' in read(case/'run.log'),'raid reconnect')


def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('layer',type=Path)
    args.add_argument('tasks',nargs='*')
    parsed=args.parse_args()
    layer=parsed.layer.absolute()
    need(layer.resolve(strict=True)==layer and layer.is_relative_to(WORK) and layer.name in PINS,layer)
    p=layer/'Project'
    entries=confirm(layer,*PINS[layer.name])
    out=Path(tempfile.mkdtemp(prefix='qa-',dir=layer))
    print(out,flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
                      **{k:str(out) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    tasks=parsed.tasks or (['compile','formal','orders','ExchangeJoin','Exchange','pages','ledger','archive','book','night']+
        (['lamp'] if layer.name=='Party' else ['wardrobe','routes'])+(list(MIRROR_TASKS) if layer.name=='Mirror' else []))
    summary=[]
    for task in tasks:
        try:
            if task in ('orders','formal'): party(p,out,task)
            elif task in ('wardrobe','routes'): mods(p,out,task)
            elif layer.name=='Mirror' and task in (*MIRROR_TASKS,'archive'): mirror(p,out,task)
            else: market.probe(p,out,task)
            summary.append('PASS '+task)
        except Exception:
            traceback.print_exc()
            summary.append('FAIL '+task)
        print(summary[-1],flush=True)
    need(entries==index(p),'mutated candidate')
    write(out/'summary.txt',('\n'.join(summary)+'\n').encode())
    need(all(row.startswith('PASS ') for row in summary),summary)


if __name__=='__main__': main()
