"""Source inserts are checked against the frozen base by install.py."""
from pathlib import Path


def binding(edit,block):
    key='Input/KeyBindingOverlay'
    edit(key,'sealed class KeyBindingOverlay','sealed partial class KeyBindingOverlay')
    edit(key,'            IsOpen = true;', '            IsOpen = true; releaseKey=true;')
    edit(key,'            Event current = Event.current;', '''            Event current = Event.current;
            if (conflictAction!=InputActionId.None) { DrawConflict(); return; }
            if (releaseKey && current.type==EventType.KeyDown) { current.Use(); return; }''')
    block(key,'            if (conflictAction != InputActionId.None && current.type', '            GUI.DrawTexture(new Rect(0, 0, W, H)', '')
    edit(key,'            int index = 0;','''            bool enabled=GUI.enabled;
            GUI.enabled=enabled && captureAction==InputActionId.None && !releaseKey;
            int index = 0;''')
    edit(key,'462, 41), text, button))\n                    BeginCapture(definition.Id);','462, 41), Mark(index,text), button))\n                { selection=index; BeginCapture(definition.Id); }')
    edit(key,'"恢复 DNF 默认", button','Mark(rows.Length,"恢复默认"), button')
    edit(key,'"关闭设置", button','Mark(rows.Length+1,"返回设置"), button')
    edit(key,'            if (conflictAction != InputActionId.None) DrawConflict();','''            GUI.enabled=enabled;
            GUI.Label(new Rect(345,612,598,42), MenuKeys.Rescue(Router)?"导航键未绑定：方向键、Enter、Esc":"按键单独即时保存。方向键选择，交互录入。",small);''')
    edit(key,'            captureAction = action;','            releaseKey=true; captureAction = action;')
    edit(key,'                pendingConflict = result.Action;', '                choice=2; releaseKey=true; pendingConflict = result.Action;')
    for i,id in enumerate(('交换','覆盖','取消')):
        edit(key,'180, 44), "'+id+'",',f'180, 44), choice=={i}?"› {id}":"{id}",')


def patch(scripts):
    from install import WORK, check, safe
    check(scripts.parents[3]==WORK and scripts.parents[2].name.startswith('run-') and
          scripts.parts[-3:]==('Project','Assets','Scripts'), 'Only a freshly staged sound probe')
    checked={}
    def edit(file, old, new, count=1):
        path=safe(scripts/(file+'.cs'))
        text=checked.get(path) or path.read_text(encoding='utf8')
        check(text.count(old)==count, f'Anchor mismatch: {file} {old[:70]}')
        checked[path]=text.replace(old,new)
    def block(file, start, end, new):
        text=checked[scripts/(file+'.cs')]
        i=text.index(start)
        edit(file,text[i:text.index(end,i)],new)

    c='Adventure/Campaign'
    r='World/ChapterRoute'
    edit(r,'        public bool RetrySettlement()', '''        internal Action<ChapterAction,string,string,bool> Settled;
        internal Action SettlementError;
        public bool RetrySettlement()''')
    edit(r,'            var result = submit(pending);','''            string request=pending.RequestId;
            bool alreadyCleared=world.Profile.world.worldFlags.Contains("clear:"+step.NodeId);
            var result = submit(pending);
            if (!result.Ok) SettlementError?.Invoke();''')
    edit(r,'                Current = next;\n            }','''                Current = next;
            }
            Settled?.Invoke(step.Action,step.NodeId,request,alreadyCleared);''')
    edit(c,'            Trial = new TrialGate','''            route.Settled=Settled;
            route.SettlementError=()=>Sound("UiError");
            Trial = new TrialGate''')
    edit(c,'            if (!Service.TrySetSkill(slot, expected, next, out Message)) return false;', '''            if (!Service.TrySetSkill(slot, expected, next, out Message)) { Sound("UiError"); return false; }
            if (expected!=next) Sound("Loadout");''')
    edit(c,'            regionalBuild = Battle.Build;', '            NewRound();\n            regionalBuild = Battle.Build;')
    edit(c,'                        else DrainTrial();', '                        else { NewRound(); DrainTrial(); }')
    edit(c,'if (First.RewardBlocked) First.RetryReward(out Message);','''if (First.RewardBlocked) { First.RetryReward(out Message); DrainChapter(); }''')
    edit(c,'if (Cleared && !Ended && !Trial.TryRecordEnding(Trial.PendingEndingId, out Message)) return;','''if (Cleared && !Ended)
                {
                    if (!Trial.TryRecordEnding(Trial.PendingEndingId, out Message)) { Sound("UiError"); return; }
                    if (Ended) Win("TrialVictory");
                }''')
    edit(c,'''            if (InTrial) { Trial.Retry(); DrainTrial(); }
            else if (First.Active) First.RetryRoom();
            else route.RetryRoom();''','''            if (InTrial) { if (Trial.Retry()) NewRound(); DrainTrial(); }
            else if (First.Active) { if (First.RetryRoom()) NewRound(); }
            else if (route.RetryRoom()) NewRound();''')
    edit(c,'            if (Practice != null) { Practice.Tick(command, Signal); return; }','''            stepSounds.Clear();
            if (Practice != null)
            {
                bool before=Practice.Done;
                Practice.Tick(command, ObserveAudio);
                if (Practice.Done && !before) Sound(Practice.Passed ? "PracticePass" : "PracticeMiss");
                return;
            }''')
    edit(c,'while (First.TryDrainEvent(out var signal)) Signal?.Invoke(signal);','DrainChapter();')
    edit(c,'route.Tick(command, Signal);','route.Tick(command, ObserveAudio);')
    edit(c,'void DrainTrial() { while (Trial.TryDrain(out string signal)) LastSignal = signal; }','void DrainTrial() => ObserveTrial();')
    edit(c,'                    Message = result.Ok ?', '                    ResultSound(result.Ok,"DeliverySuccess",id);\n                    Message = result.Ok ?')
    edit(c,'Message = "已取消修复";', 'Sound("UiCancel"); Message = "已取消修复";')
    edit(c,'                Message = town.Repair(row.id, "town:repair:" + row.id).Message;', '''                var repair = town.Repair(row.id, "town:repair:" + row.id);
                Message=repair.Message;
                ResultSound(repair.Ok && repair.Code==WorldCode.Ok,SoundBank.Resolve("RepairSuccess",row.id),"repair:"+row.id);''')
    edit(c,'out Message)) Battle = First.Battle;', 'out Message)) { Battle = First.Battle; NewRound(); }',2)
    edit(c,'            Battle = Practice.Arena;', '''            Battle = Practice.Arena;
            NewRound();
            if (counter) Sound(SoundBank.Resolve("Warning","thrower_stone"),1250);''')
    town='Adventure/CampaignTown'
    edit(town,'            ActiveSite = id;', '            ActiveSite = id;\n            Sound("UiConfirm");')
    edit(town,'if (ActiveSite != null && !InRoom && !Pending) Refresh();','if (ActiveSite != null && !InRoom && !Pending) { Sound("UiCancel"); Refresh(); }')
    edit(town,'                Message = TownWorld.RestAtInn("rest:" + Guid.NewGuid().ToString("N")).Message;', '''                var result = TownWorld.RestAtInn("rest:" + Guid.NewGuid().ToString("N"));
                Message=result.Message;
                ResultSound(result.Ok && result.Code==WorldCode.Ok,"Rest");''')
    for file in (town,'Adventure/CampaignControls'):
        edit(file,'game.Service.SaveNow(out game.Message);','game.ResultSound(game.Service.SaveNow(out game.Message),"Saved");')

    g='Adventure/M4Game'
    edit(g,'        CombatAudio sound;','        CampaignSounds sounds;')
    block(g,'                sound = gameObject.AddComponent<CombatAudio>();','                world = controls.OpenWorld', '''                sounds = new CampaignSounds(gameObject);
                game.AudioCue = sounds.Queue;
                controls.ToggleSound = ToggleSfx;
                InitPreferences();
''')
    block(g,'        void PlaySound(CombatEvent item)','        void SyncPanel()', '''        void Update()
        {
            if (error != null) return;
            bool paused=controls.Paused;
            if (!PreferencesFrame()) world.Frame(Time.unscaledDeltaTime * 1000f,false);
            if (!paused && controls.Paused) EnterPause();
            SyncPanel();
            DrawStage();
            SyncSound();
        }

''')
    edit(g,'            if (focused || world == null) return;','''            if (world==null) return;
            FocusPreferences(focused);
            if (focused) return;''')
    edit(g,'            if (game.Running) controls.SetPaused(true);','            if (game.Running && !controls.Paused) { controls.SetPaused(true); EnterPause(); }')
    edit(g,'void OnDestroy() { view?.Dispose();','void OnDestroy() { sounds?.Dispose(); view?.Dispose();')
    h='Adventure/CampaignHud'
    edit(h,'            if (bindings && bindings.IsOpen) return;', '''            if (clearPointer) { GUIUtility.hotControl=0; clearPointer=false; }
            if (bindings && bindings.IsOpen) return;''')
    edit(h,'                if (controls.Paused) { PauseMenu(); return; }','''                if (!focused) return;
                if (release && Event.current.isMouse) return;
                if (settingsOpen) { SettingsHud(); return; }
                if (controls.Paused) { PauseHud(); return; }
                if (game.Running && keys.Profile.GetKey(Pause)==InputKey.None && Button(1120,110,130,"暂停"))
                { controls.SetPaused(true); EnterPause(); return; }''')
    edit(h,'            finally { GUI.matrix = matrix; }','''            finally
            {
                if (prefs!=null && !settingsOpen && !controls.Paused && infoUntil>Now)
                { Panel(365,88,550,52); Label(384,92,520,prefs.Message,small); }
                GUI.matrix=matrix;
            }''')
    edit(h,'"按键设置")) { bindings.OpenSettings(); return; }','"游戏设置")) { OpenPreferences(); return; }',2)
    edit(h,'if (Button(1080,41,145,"游戏设置"))','if (game.ActiveSite==null && (craft==null || craft.Request==null) && Button(1080,41,145,"游戏设置"))')
    block(h,'        void PauseMenu()', '        void ResultMenu()', '')
    edit(h,'                game.Message = "已取消" + craft.Verb;','                game.Sound("UiCancel");\n                game.Message = "已取消" + craft.Verb;')
    edit(h,'            game.Message = result.Code == ProgressionCode.SaveFailed ?', '''            game.ResultSound(result.Ok && result.Code==ProgressionCode.Ok,craft.Step==null ? "CraftSuccess":"Ascended",craft.Request);
            game.Message = result.Code == ProgressionCode.SaveFailed ?''')
    for anchor in ('var result = game.Service.SwitchPreset(preset.id);','var result = game.Service.Equip(candidate.instanceId,gearSlot);','var result = game.Service.Unequip(gearSlot);'):
        edit(h,anchor,anchor+'\n                game.ResultSound(result.Ok,"Loadout");')
    binding(edit,block)
    for path,text in checked.items(): path.write_bytes(text.encode('utf8'))
