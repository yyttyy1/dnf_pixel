from run import *
from pathlib import Path
from textwrap import dedent

fresh()
assert not (PROJECT/'Library').exists()
snapshot=json.loads(checked(WORK/'stage.json').read_bytes())
assets=PROJECT/'Assets'
adv='Assets/Scripts/Adventure/'
base=BASE/'Project'

def read(name):
    p=base/name
    assert snapshot['baseline'][name]==digest(p.read_bytes())
    return p.read_text('utf-8')

def local(name): return (HERE/name).read_text('utf-8')

def sub(s, anchor, value):
    assert s.count(anchor)==1, anchor
    return s.replace(anchor,value)

def block(s, first, stop, value):
    assert s.count(first)==1 and s.count(stop)==1,(first,stop)
    return s[:s.index(first)]+value+s[s.index(stop,s.index(first)):]

changes={}
def emit(name,s): changes[name]=s.encode('utf-8')

build='Assets/Editor/BuildCampaign.cs'
emit(build,read(build).replace('play-build-next','play-world-join').replace('DuskTownPlayBuildNext','DuskTownWorldJoin'))
ctrl=read(adv+'CampaignControls.cs')
ctrl=sub(ctrl,'        internal void Flush()', '''        internal WorldDriver OpenWorld(byte[] broken, byte[] repaired) =>
            new WorldDriver(game, this, keys, broken, repaired);

        internal void Flush()''')
emit(adv+'CampaignControls.cs',ctrl)
emit(adv+'WorldDriver.cs',local('WorldDriver.cs.in'))
canvas=local('TownCanvas.cs.in')
canvas=sub(canvas,'        public void Dispose()',local('Overview.part')+'        public void Dispose()')
emit(adv+'TownCanvas.cs',canvas)
main=read(adv+'M4Game.cs')
main=block(main,'        GameObject town, trial;', '        Font font;', '''        GameObject trial;
        Transform target, hero;
        WorldDriver world;
        TownCanvas canvas;
        bool focused = true;
''')
main=block(main,'                town = new GameObject(', '                view = new CombatSliceView(', '''                world = controls.OpenWorld(TownCanvas.Bytes("broken"),TownCanvas.Bytes("repaired"));
                canvas = new TownCanvas();
                bindings.Opened += world.Freeze;
''')
main=sub(main,'                Debug.Log("M4 campaign ready:', '''                Debug.Log("Town v02 ready: 8 layers, 2 masks, H11, " + world.Near);
                Debug.Log("M4 campaign ready:''')
main=block(main,'        void Update()', '            trial.SetActive(game.InTrial);', '''        void Update()
        {
            if (error != null) return;
            world.Frame(Time.unscaledDeltaTime * 1000f, bindings.IsOpen || !focused);
            SyncPanel();
            DrawStage();
        }

        void SyncPanel()
        {
            if (world.Panel == tab) return;
            page = 0;
            tab = world.Panel;
            if (tab == 4) OpenJournal();
        }

        void DrawStage()
        {
            world.Sync();
''')
main=sub(main,'            if (!focused && game != null && game.Running) controls.SetPaused(true);','''            this.focused = focused;
            if (focused || world == null) return;
            world.Freeze();
            if (game.Running) controls.SetPaused(true);''')
main=sub(main,'        void OnDestroy() => view?.Dispose();','''        void OnDestroy() { view?.Dispose(); canvas?.Dispose(); }''')
emit(adv+'M4Game.cs',main)
view=read(adv+'CombatSliceView.cs')
view=sub(view,'        private readonly TrainingSprites art', '''        private readonly MineCues mine;
        private readonly RiftCues rift;
        private readonly CourtCues court;
        private readonly TrainingSprites art''')
view=sub(view,'            watcherSprite = EnemyPlaceholder(0);','''            mine = new MineCues(root);
            rift = new RiftCues(root);
            court = new CourtCues(root);
            watcherSprite = EnemyPlaceholder(0);''')
view=sub(view,'            DrawHero(battle, stopped);','''            mine.Draw(battle, stopped);
            rift.Draw(battle, stopped);
            court.Draw(battle, stopped);
            DrawHero(battle, stopped);''')
view=sub(view,'            if (root != null) root.gameObject.SetActive(visible);','''            if (!visible) { mine.Clear(); rift.Clear(); court.Clear(); }
            if (root != null && root.gameObject.activeSelf != visible) root.gameObject.SetActive(visible);''')
view=sub(view,'view.Warning.enabled = alive && enemy.IsWarning && enemy.CurrentAttack != null;', '''view.Warning.enabled = alive && enemy.IsWarning && enemy.CurrentAttack != null
                && !mine.ReplacesWarning(enemy) && !rift.ReplacesWarning(enemy) && !court.ReplacesWarning(enemy);''')
view=sub(view,'            art.Dispose();','''            mine.Dispose(); rift.Dispose(); court.Dispose();
            art.Dispose();''')
emit(adv+'CombatSliceView.cs',view)
site_table=json.loads((ROOT/'.agents/art/maps/dusk-town-rework-v1/production-a/nav-v02/nav.json').read_bytes())['interactables']
labels=['道场','公告栏','工坊','仓库','旅馆','南门','断桥','钟楼','裂墙']
rows='\n'.join(f'            ("{row["id"]}","{label}",{row["x"]},{row["y"]}),' for row,label in zip(site_table,labels,strict=True))
site='''        static readonly (string id,string name,int x,int y)[] mapSites = {
'''+rows+'''
        };
        string SiteName(string id) => id == "gate" ? "南门   /   选择下一步" : mapSites.FirstOrDefault(s=>s.id==id).name ?? "路线";
'''
hud=read(adv+'CampaignHud.cs')
hud=sub(hud,'                if (controls.Paused) { PauseMenu(); return; }','''                if (!game.InRoom) canvas.Draw(world);
                if (controls.Paused) { PauseMenu(); return; }''')
hud=block(hud,'        void TownHud()', '        void Skills()',local('StreetMap.part')+site+local('TownHud.part'))
hud=sub(hud,'            Panel(302,165,676,310);','''            if (game.InTrial && game.Defeated && !game.Pending) { TrialFailureMenu(); return; }
            Panel(302,165,676,310);''')
hud=block(hud,'            Panel(22,18,1236,124);','                var b = game.Battle;', '''            if (game.InTrial) { TrialFightHud(); return; }
            Panel(22,18,1236,124);
            {
''')
hud=sub(hud,'{ game.Retry(); controls.Flush(); return; }','{ game.Retry(); controls.Flush(); DrawStage(); return; }')
emit(adv+'CampaignHud.cs',hud)
expected=snapshot['files'].copy()
for k,v in changes.items(): expected[k]=digest(v)
for k,v in index(PROJECT).items():
    if k not in changes: assert expected[k]==v,k
for k,v in changes.items(): write(PROJECT/k,v)
assert expected==index(PROJECT)
write(WORK/'inputs.json',json.dumps(dict(base=MANIFEST,stage=digest((WORK/'stage.json').read_bytes()),changed=list(changes),files=expected),indent=2).encode())
compile_offline()
print('MERGE',digest((WORK/'inputs.json').read_bytes()))
