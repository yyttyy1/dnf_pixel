"""Managed checks with repository fixtures, synthetic files and loopback endpoints only."""
from extend import *
import argparse,os,traceback
import verify15 as v
v.market.WORK=WORK
part=v.market.festival.part

def book(p,case,sources):
    v.market.festival.chorus(p,case,sources)
    board=read(p/BOARD).decode()
    first=part(board,'string journalFeedback;', 'void DrawOuting()')
    text='namespace DnfPixel.Adventure { internal sealed partial class RecordedBook { '+first+'''
    enum AtlasPage { Wardrobe,Codex,Story }
    void SetAtlas(AtlasPage page)=>throw new System.Exception();
    }}'''
    write(case/'First.cs',text.encode()); sources.append(case/'First.cs')

v.market.book=book

def links(p,case,sources):
    v.pages(p,case,sources)
    rec=case/'Recorder.cs'
    text=once(read(rec).decode(),'            Draw("街区图"); Check(tab==5', '''            foreach (var target in new[]{AtlasPage.Wardrobe,AtlasPage.Codex,AtlasPage.Story})
            {
                KeyPress(InputKey.J); Check(tab==4,"journal shortcut");
                Draw("轻松 3");
                for(int i=0; i<(target==AtlasPage.Wardrobe ? 0 : target==AtlasPage.Codex ? 1 : 2); ++i)
                    KeyPress(InputKey.DownArrow);
                Check(Draw().Contains("直接打开"),"leisure link");
                KeyPress(InputKey.Z); Check(atlas==target && game.HasJournalPin,"retained street pin");
                Draw("返回街上"); Street();
            }
            KeyPress(InputKey.J); Draw("挑战 1");
            Check(Draw().Contains("取消追踪"),"challenge reflects existing pin");
            KeyPress(InputKey.Escape); Street(); Check(game.HasJournalPin,"escape");
            Draw("街区图"); Check(tab==5''')
    rec.write_bytes(text.encode())

def pace_check(p,out):
    base=GAME/'Pace15'
    driver=v.load(base,'check.py')
    env=driver['fixture'].__globals__
    def source(path):
        raw=read(path)
        if path==p/ADV/'TownAtlas.cs':
            # The new atlas has a dynamic sidebar instead of the old name table.
            return once(raw.decode(),'        AtlasPage atlas;','        static readonly string[] AtlasNames').encode()
        return raw
    env.update(write=write,read=source)
    def fixture(p,case,sources):
        driver['fixture'](p,case,sources)
        def emit(name,text):
            write(case/name,text.encode()); sources.append(case/name)
        capture=case/'Capture.cs'
        code=read(capture).decode()
        code=once(code,'            if (click != value) return false;', '''            if (y == 136 && x >= 364)
            {
                int g=(x-364)/142;
                var group=(JournalGroup)g;
                int count = g<4 ? journal.Tasks.Count(t=>t.In(group)) : game.Outings(journal,group).Length;
                if (value!=journalGroups[g]+" "+count || selected!=(group==journalGroup)) throw new Exception("tab/total: "+value);
                value=journalGroups[g];
            }
            if (click != value) return false;''')
        capture.write_bytes(code.encode())
        board=once(read(p/BOARD).decode(),'public sealed partial class M4Game','internal sealed partial class RecordedJournal')
        emit('Board.cs',board)
        route=part(read(p/RT/'Features/Market/StreetRouteHud.cs').decode(),'        string routeLastId','        void RouteDot(')
        route=once(route,part(route,'            if (Event.current.type == EventType.Repaint)','            int step = '),'')
        guide=part(read(p/RT/'Features/guide/GuideHud.cs').decode(),'        void UpdateGuidePath(', '        void GuideMapTo(')
        guide=once(guide,'TownCanvas.Bytes(variant)','System.IO.File.ReadAllBytes("Assets/Resources/TownV02/"+variant+".bytes")')
        guide=once(guide,'guideMap = Resources.Load<Texture2D>("P4/guide/" + variant);','')
        sites=part(read(p/ADV/'CampaignHud.cs').decode(),'        static readonly (string id,string name,int x,int y)[] mapSites','        string SiteName(')
        emit('Route.cs','''using System; using System.Linq; using DnfPixel.Input; using DnfPixel.World; using static DnfPixel.Input.InputActionId;
namespace DnfPixel.Adventure { internal sealed partial class RecordedJournal {
        const AtlasPage ExchangePage=(AtlasPage)187, TownStylePage=(AtlasPage)190;
        bool HubAllowed(AtlasPage page)=>true;
        sealed class Link { internal Action Open,Close; }
        Link HubFind(AtlasPage page)=>null;
        void CloseExchange()=>throw new Exception();
        void CloseResidentMods()=>throw new Exception();
        string styleNotice;
        sealed class Boundary { public void ReleasePreviews()=>throw new Exception(); public IDisposable Sample; }
        Boundary canvas;
        GuidePath guidePath;
        double guideX,guideY,j01NextPath;
        bool guideBridge;
        byte[] guideMask;
        string guideDestination;
        bool MapSiteVisible(string id)=>id=="south_ring" ? world.SouthRingOpen : game.LandmarkVisible(id);
''' +sites+guide+route+'}}')
    env['fixture']=fixture
    case=out/'pace'
    driver['compile_project'](p,case,True)
    replay=driver['run'](case,'run','Game.dll')
    need(replay==read(base/'results.txt'),'pace replay drift')

def summit_check(p,out):
    base=GAME/'Summit15'
    driver=v.load(base,'check.py')
    def harness(p,case,sources,mode):
        driver['harness'](p,case,sources,mode)
        if mode in ('original','light'):
            replay=case/'Replay.cs'
            replay.write_bytes(once(read(replay).decode(),'seat.Swaps==2 && seat.CoreDamage==0,',
                    'seat.Swaps==2 && seat.CoreDamage==0 && seat.Orders==null,').encode())
        src=base/'Isolation.cs'
        code=read(src).decode()
        code=once(code,'Check(ManaRules.Policy==','Check(ExpeditionHall.Version=="1.3-party-1" && ManaRules.Policy==')
        code=once(code,'Check(f.BossHp==hp && f.Seats[seat].Mp==mp,"unlocked raid order");','''var member=f.Seats[seat];
                    if(jobs.Length==1) Check(member.Orders==null && f.BossHp==hp && member.Mp==mp,"unlocked raw solo raid");
                    else Check(member.Orders?.Owner==seat && member.Orders.Slots.SequenceEqual(ids) && member.Mp<mp &&
                               member.Orders.Cooldowns.Any(cd=>cd>0),"paired order dropped");''')
        code=once(code,'open={f.Elapsed} MP={mp}', 'open={f.Elapsed} MP={mp}->{f.Seats[seat].Mp}')
        code=once(code,'no optional casts', 'only paired seats cast')
        write(case/src.name,code.encode()); sources[sources.index(src)]=case/src.name
    driver['build'].__globals__['harness']=harness
    baseline=p.parent.parent/'Pace'
    confirm(baseline,*PINS['Pace'])
    results=b''
    for mode in ('test','baseline','disabled','original','light'):
        results+=driver['build'](baseline/'Project' if mode=='baseline' else p,out/mode,mode)
    write(out/'comparison.sha256',driver['comparisons'](out))
    write(out/'results.txt',results)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('layer',type=Path)
    ap.add_argument('tasks',nargs='*')
    args=ap.parse_args()
    layer=args.layer.absolute()
    need(layer.is_relative_to(WORK) and layer.resolve(strict=True)==layer and layer.name in PINS,layer)
    before=confirm(layer,*PINS[layer.name]); p=layer/'Project'
    out=Path(tempfile.mkdtemp(prefix='qa-',dir=layer))
    print(out,flush=True)
    os.environ.update(DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_NOLOGO='1',
                      **{k:str(out) for k in ('USERPROFILE','LOCALAPPDATA','APPDATA','TEMP','TMP','DOTNET_CLI_HOME')})
    tasks=args.tasks or ['compile','pages','book','pace']+(['links','formal','orders','summit'] if layer.name=='Summit' else [])
    rows=[]
    for task in tasks:
        try:
            if task=='pace': pace_check(p,out)
            elif task=='summit': summit_check(p,out)
            elif task=='links':
                v.market.festival.compile_project(p,out/task,links)
                v.market.festival.run(out/task,'run','Game.dll')
            elif task in ('orders','formal'): v.party(p,out,task)
            else: v.market.probe(p,out,task)
            rows.append('PASS '+task)
        except Exception:
            traceback.print_exc()
            rows.append('FAIL '+task)
        print(rows[-1],flush=True)
    need(index(p)==before,'mutated candidate')
    write(out/'summary.txt', ('\n'.join(rows)+'\n').encode())
    need(all(row.startswith('PASS ') for row in rows),rows)

if __name__=='__main__': main()
