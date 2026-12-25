using System;
using System.IO;
using System.Linq;
using System.Reflection;
using DnfPixel.Adventure;
using DnfPixel.Audio;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using UnityEngine;

public static class Probe
{
    static CombatConfig config;
    static string keyPath;
    static void Check(bool ok, string description) { if(!ok) throw new Exception(description); }
    static void Set(object obj, string name, object value)
    {
        var type=obj.GetType();
        var prop=type.GetProperty(name);
        if(prop!=null) prop.SetValue(obj,value);
        else type.GetField(name,BindingFlags.NonPublic|BindingFlags.Instance).SetValue(obj,value);
    }
    static void Call(object obj, string name) => obj.GetType().GetMethod(name,
        BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Public).Invoke(obj,null);
    sealed class Store : IProfileStore
    {
        public bool Fail;
        public int Attempts,Writes;
        public GameProfile Last;
        public string Description=>"in-memory";
        public ProfileLoad Load()=>new ProfileLoad { Profile=Last?.Clone(),Message="test" };
        public void Save(GameProfile p)
        {
            Attempts++;
            if(Fail) throw new IOException("test failure");
            Last=p.Clone(); Writes++;
        }
        public void MoveToTrash()=>throw new NotSupportedException();
    }
    sealed class Fixture
    {
        public readonly Store Disk=new Store();
        public readonly AdventureSession Session;
        public readonly ProgressionService Service;
        public readonly object Game,Hud;
        public readonly InputRouter Input;
        public readonly KeyBindingOverlay Settings=new KeyBindingOverlay();
        public Fixture(bool m3,bool full=false,bool clear=true,bool ai=false)
        {
            Screen.width=1280; Screen.height=720; Time.frameCount++;
            Service=new ProgressionService(config,Disk);
            if(full) while(Service.Profile.inventory.Count<ProgressionService.InventoryCapacity)
                Service.Profile.inventory.Add(new ItemInstance { itemId="worn_sword", instanceId="full-"+Service.Profile.inventory.Count });
            var world=m3?new WorldService(Service):null;
            Session=new AdventureSession(config,Service,ai,world);
            Game=m3?(object)new M3TownGame():new M2AdventureGame();
            Hud=m3?(object)new M3TownHud():new M2AdventureHud();
            Input=new InputRouter(new InputSettingsStore(keyPath));
            Settings.Initialize(Input);
            Set(Game,"Service",Service); Set(Game,"config",config); Set(Game,"session",Session); Set(Game,"hud",Hud);
            Set(Game,"keyBindings",Settings); Set(Game,"Input",Input); Set(Game,"sound",new CombatAudio());
            Set(Game,"stageCamera",new Camera()); Set(Game,"view",new CombatSliceView(null,null,null));
            Set(Hud,"Game",Game); Call(Hud,"Awake");
            if(m3)
            {
                Set(Game,"World",world); Set(Game,"walk",new TownWalkController(world.Area("dusk_town")));
                Call(Game,"CreateTownVisuals"); Check(((M3TownGame)Game).EnterLayer(1),"M3 entry");
            }
            else ((M2AdventureGame)Game).EnterLayer(1);
            if(clear) { Disk.Fail=!full; Clear(); Check(Session.RewardBlocked,"expected blocked"); }
        }
        public void Clear()
        {
            for(int i=0;i<200 && Session.Battle.Phase==BattlePhase.Fighting;i++)
            {
                foreach(var enemy in Session.Battle.Enemies) { enemy.X=360; enemy.Y=500; }
                Session.Tick(new CombatCommand(basicAttack:true));
                for(int j=0;j<75 && Session.Battle.Phase==BattlePhase.Fighting;j++) Session.Tick(default);
            }
            Check(Session.Battle.Phase==BattlePhase.RoomCleared,"clear via actual attacks");
            Call(Game,"DrainEvents");
        }
        public void Key(InputKey key=InputKey.None)
        {
            Time.frameCount++; UnityKeyboardAdapter.Down=key; Call(Game,"Update"); UnityKeyboardAdapter.Down=InputKey.None;
        }
        public void Draw(float x=-1,float y=-1,int match=1)
        {
            GUI.Begin(x,y,match); Call(Hud,"OnGUI");
        }
    }
    static void Baseline(bool m3)
    {
        var f=new Fixture(m3); f.Draw();
        var reward=GUI.Buttons.Single(b=>b.text.Contains("结算")).rect;
        var restart=GUI.Buttons.Single(b=>b.text.Contains("重练")).rect;
        Check(reward.Cross(restart)!=m3,"legacy coordinates");
        Check(GUI.Labels.Any(l=>l.text==(m3?"战斗暂停":"奖励尚未提交")),"legacy title");
        f.Draw(reward.x+5,reward.y+5); Check(f.Session.RewardBlocked && f.Disk.Attempts==2,"first matching callback retries");
        f.Draw(restart.x+5,restart.y+5,m3?1:2);
        Check(!f.Session.RewardBlocked && f.Session.Battle.Phase==BattlePhase.Fighting && f.Disk.Writes==0,"room callback discards pending");
        var key=new Fixture(m3); key.Key(InputKey.R);
        Check(!key.Session.RewardBlocked && key.Session.Battle.Phase==BattlePhase.Fighting && key.Disk.Attempts==1,"Retry discarded");
        var leave=new Fixture(m3); leave.Disk.Fail=false; leave.Draw(1120,43);
        Check(!leave.Session.Active && leave.Session.RetryReward(out _) && leave.Service.Profile.encounterCounter==1,"late reward after return");
        Console.WriteLine($"REPRO M{(m3?3:2)} reward={reward} restart={restart} overlap={reward.Cross(restart)}; retry callback preserved, restart callback + R discarded, late grant after return");
    }
    static void Layout(bool m3)
    {
        var f=new Fixture(m3);
        Check(f.Input.Profile.Assign(InputActionId.Retry,InputKey.RightShift).Changed,"assign right shift");
        foreach(var size in new[]{(1280,720),(640,360),(1920,1080),(1024,768),(1720,720)})
        {
            (Screen.width,Screen.height)=size;
            f.Draw();
            Check(GUI.Buttons.Count==2 && GUI.Buttons[0].text.Contains("重试本次结算  [右Shift]") &&
                GUI.Buttons[1].text=="放弃本次奖励并回镇","reward-only buttons + remap");
            float scale=Math.Min(Screen.width/1280f,Screen.height/720f);
            float left=(Screen.width-1280*scale)/2,top=(Screen.height-720*scale)/2;
            var a=GUI.Buttons[0].rect; var b=GUI.Buttons[1].rect;
            Check(a.Equals(new Rect(left+256*scale,top+512*scale,376*scale,44*scale)) &&
                b.Equals(new Rect(left+648*scale,top+512*scale,376*scale,44*scale)),"U3 hitboxes");
            var controls=GUI.Labels.Concat(GUI.Buttons).ToList();
            for(int i=0;i<controls.Count;i++)
            {
                Rect r=controls[i].rect;
                Check(r.x>=0 && r.y>=0 && r.x+r.w<=Screen.width && r.y+r.h<=Screen.height,"off screen");
                for(int j=0;j<i;j++) Check(!r.Cross(controls[j].rect),"overlap");
            }
            f.Draw((a.x+a.w+b.x)/2,b.y+3); Check(f.Disk.Attempts==1,"gap click");
        }
        Screen.width=1280; Screen.height=720;
        f.Settings.OpenSettings(); f.Key(InputKey.RightShift); f.Draw(410,530);
        Check(GUI.Buttons.Count==0 && f.Disk.Attempts==1,"covered HUD hidden");
        GUI.Begin(); Call(f.Settings,"OnGUI");
        Check(GUI.Buttons.Any(b=>b.rect.Hit(410,530)),"settings actually covers point");
        f.Settings.CloseSettings();
        f.Draw(525,402); f.Draw(1120,43); f.Key(InputKey.R);
        Check(f.Disk.Attempts==1 && f.Session.RewardBlocked,"old controls inactive");
        f.Disk.Fail=false; f.Key(InputKey.RightShift);
        Check(f.Disk.Writes==1 && !f.Session.RewardBlocked,"remapped retry");
    }
    static void Retry(bool m3,bool mouse)
    {
        var f=new Fixture(m3);
        string id=$"clear:{f.Service.NextEncounterSeed(1)}:1";
        Check(!f.Session.RetryRoom() && f.Session.RewardBlocked,"session restart rejected");
        f.Key(InputKey.R); f.Draw(410,530); f.Draw(820,530); f.Draw();
        Check(f.Disk.Attempts==2 && f.Disk.Writes==0 && f.Session.RewardBlocked &&
            !f.Input.IsPressed(InputActionId.Retry) && f.Session.Battle.Phase==BattlePhase.RoomCleared &&
            GUI.Labels.Any(l=>l.text.Contains("原子结算未提交")),"one failed attempt in combined frame");
        f.Key(); Check(f.Disk.Attempts==2 && f.Service.Profile.level==1 &&
            f.Service.Profile.processedRequestIds.Count==0 && f.Service.MaterialCount("iron_ore")==0,"no auto-retry, no partial");
        f.Disk.Fail=false;
        if(mouse) f.Draw(410,530); else f.Key(InputKey.R);
        f.Draw(410,530); Call(f.Game,"RetryReward");
        Check(!f.Session.RewardBlocked && f.Session.Battle.Phase==BattlePhase.RoomCleared &&
            !f.Session.RetryReward(out _) && f.Disk.Writes==1 && f.Disk.Attempts==3 &&
            f.Disk.Last.level==2 && f.Disk.Last.claimedRewards.SequenceEqual(new[]{"floor:1"}) &&
            f.Disk.Last.processedRequestIds.SequenceEqual(new[]{id}) && f.Disk.Last.encounterCounter==1 &&
            f.Service.MaterialCount("iron_ore")==3,"one commit using original request ID");
        for(int t=0;t<65;t++) f.Key();
        Check(f.Session.Battle.Room==1 && f.Disk.Writes==1,"transition without new grant");
        f.Draw(1120,43); Check(!f.Session.Active && f.Disk.Last.encounterCounter==1,"return after success");
    }
    static void Exit(bool m3,bool full)
    {
        var f=new Fixture(m3,full);
        if(full)
        {
            f.Draw(410,530); f.Key(InputKey.R); f.Draw();
            Check(f.Disk.Attempts==0 && GUI.Labels.Any(l=>l.text.Contains("背包已满")) &&
                f.Service.Profile.inventory.Count==20,"full inventory, retry denied before store");
        }
        else
        {
            f.Draw(840,530); f.Draw();
            Check(f.Disk.Attempts==2 && GUI.Labels.Any(l=>l.text.Contains("保存失败")),"failed exit feedback");
        }
        Check(f.Session.Active && f.Session.RewardBlocked && f.Service.Profile.encounterCounter==0,"preserve pending");
        f.Disk.Fail=false; f.Key(); f.Draw(840,530);
        Check(!f.Session.Active && !f.Session.RewardBlocked && !f.Session.RetryReward(out _) &&
            f.Game.GetType().GetProperty("Mode").GetValue(f.Game).ToString()=="Town" &&
            f.Disk.Writes==1 && f.Disk.Last.encounterCounter==0 && f.Disk.Last.level==1 &&
            f.Disk.Last.claimedRewards.Count==0 && f.Disk.Last.processedRequestIds.Count==0 &&
            f.Service.MaterialCount("iron_ore")==0,"abandon returned without grant, stale request rejected");
    }
    public static void Run(CombatConfig source,bool candidate,string inputFile)
    {
        config=source; keyPath=inputFile;
        foreach(bool m3 in new[]{false,true})
        {
            if(!candidate) { Baseline(m3); continue; }
            Layout(m3);
            Console.WriteLine($"PASS M{(m3?3:2)} U3 coordinates x5, settings, old controls, remap");
            Retry(m3,true); Retry(m3,false);
            Console.WriteLine($"PASS M{(m3?3:2)} failed save -> simultaneous keys + click once -> recovered mouse/key once -> floor 2 -> town");
            Exit(m3,true); Exit(m3,false);
            Console.WriteLine($"PASS M{(m3?3:2)} inventory full + failed save-on-exit -> abandon -> no stale grant");
            var f=new Fixture(m3,clear:false,ai:true);
            for(int t=0;t<20000 && !f.Session.Battle.Finished;t++) f.Session.Tick(default);
            f.Draw();
            Check(f.Session.Battle.Phase==BattlePhase.Defeated && GUI.Buttons.Any(b=>b.text.Contains("重练")) &&
                !GUI.Buttons.Any(b=>b.text.Contains("结算")),"defeat");
            f.Key(InputKey.R);
            Check(f.Session.Battle.Phase==BattlePhase.Fighting && f.Disk.Attempts==0,"restart after defeat");
            Console.WriteLine($"PASS M{(m3?3:2)} AI defeat -> Retry restarts without reward");
        }
    }
}
