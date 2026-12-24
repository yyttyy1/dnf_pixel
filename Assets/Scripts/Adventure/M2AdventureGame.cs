using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using DnfPixel.Audio;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public enum M2GameMode { Town, Dungeon }

    public sealed class M2AdventureGame : MonoBehaviour
    {
        [SerializeField] private TextAsset combatConfig;
        [SerializeField] private GameObject heroPrefab;
        [SerializeField] private Sprite backdrop, enemySprite;

        private readonly CombatFrameClock clock = new CombatFrameClock();
        private CombatConfig config;
        private ProfileStorage storage;
        private AdventureSession session;
        private BattleSimulation townPreview;
        private Camera stageCamera;
        private CombatSliceView view;
        private CombatAudio sound;
        private M2AdventureHud hud;
        private KeyBindingOverlay keyBindings;
        private string capturePath;

        public ProgressionService Service { get; private set; }
        public M2GameMode Mode { get; private set; }
        public bool Paused { get; private set; }
        public string Message { get; private set; } = "";
        public AdventureSession Session => session;
        public BattleSimulation VisibleBattle => Mode == M2GameMode.Dungeon ? session.Battle : townPreview;
        public BattleSimulation Battle => session == null ? null : session.Battle;
        public bool Muted => sound != null && sound.Muted;
        public InputRouter Input { get; private set; }
        public KeyBindingOverlay KeyBindings => keyBindings;

        public void Configure(TextAsset progressionConfig, GameObject hero, Sprite stage, Sprite enemy)
        {
            combatConfig = progressionConfig;
            heroPrefab = hero;
            backdrop = stage;
            enemySprite = enemy;
        }

        private void Awake()
        {
            stageCamera = GetComponent<Camera>();
            config = JsonUtility.FromJson<CombatConfig>(combatConfig.text);
            string savePath = ArgumentAfter("-save-path");
#if UNITY_EDITOR
            if (string.IsNullOrEmpty(savePath))
                savePath = Path.GetFullPath(Path.Combine(Application.dataPath,
                    "../.agents/tmp/m2-editor-save/save.json"));
#endif
            storage = new ProfileStorage(savePath);
            Service = new ProgressionService(config, storage);
            session = new AdventureSession(config, Service);
            Input = new InputRouter(new InputSettingsStore(ArgumentAfter("-input-settings-path")));
            keyBindings = gameObject.AddComponent<KeyBindingOverlay>();
            keyBindings.Initialize(Input);
            keyBindings.Opened += HandleSettingsOpened;
            Input.Changed += Draw;
            if (Input.RecoveredFromInvalid) Debug.LogWarning("DnfPixel input: " + Input.StatusMessage);
            Message = Service.LoadMessage + "  ·  存档：" + Service.StorageDescription;
            sound = gameObject.AddComponent<CombatAudio>();
            view = new CombatSliceView(heroPrefab, backdrop, enemySprite);
            hud = gameObject.AddComponent<M2AdventureHud>();
            hud.Game = this;
            RefreshTownPreview();
            FitCamera();
            capturePath = ArgumentAfter("-capture-m2");
            if (!string.IsNullOrEmpty(ArgumentAfter("-open-input-settings")))
                keyBindings.OpenSettings();
            if (!string.IsNullOrEmpty(capturePath)) StartCoroutine(CaptureAndQuit());
            Draw();
        }

        private static string ArgumentAfter(string flag)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i + 1 < args.Length; i++)
                if (args[i] == flag) return args[i + 1];
            return null;
        }

        private IEnumerator CaptureAndQuit()
        {
            yield return new WaitForEndOfFrame();
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(capturePath);
            yield return new WaitForSecondsRealtime(.7f);
            Application.Quit();
        }

        private void Update()
        {
            FitCamera();
            if (keyBindings.IsOpen) return;

            Input.Poll();
            if (Input.IsPressed(InputActionId.Mute) && sound != null)
            {
                sound.Muted = !sound.Muted;
                Input.Consume(InputActionId.Mute);
                Draw();
                return;
            }
            if (Mode == M2GameMode.Town)
            {
                if (Input.IsPressed(InputActionId.QuickSave)) SaveNow();
                Input.ClearUnconsumed();
                Draw();
                return;
            }

            if (Input.IsPressed(InputActionId.Retry))
            {
                RetryCurrentRoom();
                return;
            }
            if (Input.IsPressed(InputActionId.Pause) && !session.Completed && !session.GateReached)
                SetPaused(!Paused);
            if (Input.IsPressed(InputActionId.QuickSave)) SaveNow();
            if (Paused || session.GateReached || session.Completed || session.RewardBlocked ||
                session.Battle == null)
            {
                Input.ClearUnconsumed();
                Draw();
                return;
            }

            int x = Input.Axis(InputActionId.MoveLeft, InputActionId.MoveRight);
            int y = Input.Axis(InputActionId.MoveUp, InputActionId.MoveDown);
            bool basic = Input.IsPressed(InputActionId.BasicAttack);
            bool jump = Input.IsPressed(InputActionId.Jump);
            bool chase = Input.IsPressed(InputActionId.Chase);
            bool @break = Input.IsPressed(InputActionId.Break);
            bool guard = Input.IsPressed(InputActionId.Guard);

            int ticks = clock.AccumulateMs(Time.unscaledDeltaTime * 1000f);
            for (int i = 0; i < ticks; i++)
            {
                session.Tick(new CombatCommand(x, y, i == 0 && basic, i == 0 && chase,
                    i == 0 && @break, i == 0 && guard, jump: i == 0 && jump));
                DrainEvents();
            }
            if (ticks > 0) Input.ClearUnconsumed();
            Draw();
        }

        public void EnterLayer(int layer)
        {
            if (!session.Enter(layer, out string reason))
            {
                Message = reason;
                return;
            }
            Mode = M2GameMode.Dungeon;
            Paused = false;
            clock.Clear();
            Input.ClearUnconsumed();
            session.Battle?.ClearPendingInput();
            sound.StopAll();
            Message = session.LastMessage;
            Draw();
        }

        public void LeaveDungeon()
        {
            if (Mode != M2GameMode.Dungeon) return;
            if (!session.LeaveDungeon(out string result))
            {
                Message = result;
                return;
            }
            Mode = M2GameMode.Town;
            Paused = false;
            clock.Clear();
            Input.ClearUnconsumed();
            sound.StopAll();
            Message = result + "；退出与回镇均恢复到最近安全点";
            RefreshTownPreview();
            Draw();
        }

        public void RetryCurrentRoom()
        {
            if (Mode != M2GameMode.Dungeon || !session.RetryRoom())
            {
                Message = "当前不能重练本房";
                return;
            }
            while (session.TryDrainEvent(out _)) { }
            Paused = false;
            clock.Clear();
            Input.ClearUnconsumed();
            sound.StopAll();
            Message = session.LastMessage;
            Draw();
        }

        public void RetryReward()
        {
            Message = session.RetryReward(out string result) ? result : result;
        }

        public void EquipSelected(string instanceId)
        {
            var item = Find(instanceId);
            if (item == null) return;
            string slot;
            try { slot = Service.Catalog.Item(item.itemId).slot; }
            catch { slot = ""; }
            var result = Service.Equip(instanceId, slot, Guid.NewGuid().ToString("N"));
            Message = result.Message;
            RefreshTownPreview();
        }

        public void UnequipSelected(string instanceId)
        {
            var item = Find(instanceId);
            if (item == null) return;
            string slot;
            try { slot = Service.Catalog.Item(item.itemId).slot; }
            catch { slot = ""; }
            Message = Service.Unequip(slot, Guid.NewGuid().ToString("N")).Message;
            RefreshTownPreview();
        }

        public void SwitchPreset(string presetId)
        {
            Message = Service.SwitchPreset(presetId).Message;
            RefreshTownPreview();
        }

        public void Craft(string recipeId)
        {
            var result = Service.Craft(recipeId, Guid.NewGuid().ToString("N"));
            Message = result.Message;
            RefreshTownPreview();
        }

        public void EnhanceSelected(string instanceId)
        {
            long seed = unchecked(Service.Profile.seed +
                Service.Profile.processedRequestIds.Count * 104729L +
                Service.Profile.encounterCounter * 7919L);
            var result = Service.Enhance(instanceId, seed, Guid.NewGuid().ToString("N"));
            Message = result.Message;
            RefreshTownPreview();
        }

        public void DeleteSave()
        {
            Message = Service.DeleteSave().Message;
            Mode = M2GameMode.Town;
            RefreshTownPreview();
        }

        public bool SaveNow()
        {
            bool saved = Service.SaveNow(out string result);
            Message = result;
            return saved;
        }

        public void SaveAndQuit()
        {
            if (SaveNow()) Application.Quit();
        }

        public void OpenInputSettings()
        {
            if (keyBindings != null) keyBindings.OpenSettings();
        }

        public ItemInstance Find(string instanceId)
        {
            foreach (var item in Service.Profile.inventory)
                if (item.instanceId == instanceId) return item;
            return null;
        }

        public bool IsEquipped(string instanceId)
        {
            var preset = CombatBuildFactory.ActivePreset(Service.Profile);
            return preset.weapon == instanceId || preset.top == instanceId ||
                   preset.boots == instanceId || preset.accessory == instanceId;
        }

        private void RefreshTownPreview()
        {
            townPreview = new BattleSimulation(config, false, Service.CreateBuild());
        }

        private void SetPaused(bool value)
        {
            Paused = value;
            clock.Clear();
            Input.ClearUnconsumed();
            if (value && Mode == M2GameMode.Dungeon && session?.Battle != null)
                session.Battle.ClearPendingInput();
            sound.StopAll();
            Draw();
        }

        private void HandleSettingsOpened()
        {
            Input.ClearUnconsumed();
            clock.Clear();
            sound.StopAll();
            if (Mode == M2GameMode.Dungeon && session?.Battle != null)
            {
                Paused = true;
                session.Battle.ClearPendingInput();
            }
            Draw();
        }

        private void DrainEvents()
        {
            while (session.TryDrainEvent(out var item))
            {
                switch (item.Type)
                {
                    case CombatEventType.Swing: sound.Swing(); break;
                    case CombatEventType.Hit: sound.Hit(); break;
                    case CombatEventType.PlayerHurt: sound.Hurt(); break;
                    case CombatEventType.Blocked: sound.Hit(); break;
                    case CombatEventType.PerfectBlocked: sound.PerfectCheer(); break;
                    case CombatEventType.Interrupted:
                    case CombatEventType.BreakFailed:
                    case CombatEventType.WallStunned: sound.Interrupt(); break;
                    case CombatEventType.EnemyWarning: sound.WarningCue(); break;
                    case CombatEventType.RoomCleared: sound.ClearRoom(); break;
                    case CombatEventType.Defeated: sound.Defeat(); break;
                }
            }
            Message = session.LastMessage;
        }

        private void FitCamera()
        {
            stageCamera.orthographicSize = Mathf.Max(BattleSimulation.Height,
                BattleSimulation.Width / stageCamera.aspect) / (2 * 32f);
        }

        private void Draw()
        {
            var battle = VisibleBattle;
            if (view != null && battle != null)
                view.Draw(battle, Paused || Mode == M2GameMode.Town ||
                    (Mode == M2GameMode.Dungeon &&
                     (session.Completed || session.GateReached || session.RewardBlocked ||
                      session.Battle.Phase == BattlePhase.Defeated)));
        }

        private void OnApplicationFocus(bool focused)
        {
            if (!focused && Mode == M2GameMode.Dungeon && session != null && session.Battle != null &&
                !session.Completed && !session.GateReached) SetPaused(true);
        }

        private void OnApplicationQuit()
        {
            if (Service != null) Service.SaveNow(out _);
        }

        private void OnDestroy()
        {
            if (Input != null) Input.Changed -= Draw;
            view?.Dispose();
        }
    }
}
