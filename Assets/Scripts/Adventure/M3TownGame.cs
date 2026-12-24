using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using DnfPixel.Audio;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using DnfPixel.World;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public enum M3Mode { Town, Dungeon }

    public sealed class M3TownGame : MonoBehaviour
    {
        [SerializeField] private TextAsset combatConfig;
        [SerializeField] private GameObject heroPrefab;
        [SerializeField] private Sprite enemySprite;
        [SerializeField] private Sprite townBase, bridgeOpen, clockStopped, clockRinging;
        [SerializeField] private Sprite lampGateOn, lampsAllOn, innOpen, lamplighterRescued;
        [SerializeField] private Sprite battleMountain, battleTower;

        private readonly CombatFrameClock clock = new CombatFrameClock();
        private readonly Dictionary<string, SpriteRenderer> townLayers = new Dictionary<string, SpriteRenderer>();
        private CombatConfig config;
        private AdventureSession session;
        private Camera stageCamera;
        private CombatSliceView view;
        private CombatAudio sound;
        private M3TownHud hud;
        private KeyBindingOverlay keyBindings;
        private GameObject worldRoot;
        private Transform heroRoot;
        private TownWalkController walk;
        private string capturePath, captureShot;
        private string smokeReportPath;
        private bool capturePrepared;
        private bool captureFrozen;

        public ProgressionService Service { get; private set; }
        public WorldService World { get; private set; }
        public M3Mode Mode { get; private set; }
        public bool Paused { get; private set; }
        public string Message { get; private set; } = "";
        public AdventureSession Session => session;
        public BattleSimulation Battle => session == null ? null : session.Battle;
        public InputRouter Input { get; private set; }
        public KeyBindingOverlay KeyBindings => keyBindings;
        public bool Muted => sound != null && sound.Muted;
        public float PlayerX => walk == null ? 0 : walk.X;
        public float PlayerY => walk == null ? 0 : walk.Y;
        public string InteractionPrompt { get; private set; } = "";
        public WorldInteractableDefinition Nearby { get; private set; }

        public void Configure(TextAsset progressionConfig, GameObject hero, Sprite enemy,
            Sprite baseMap, Sprite bridge, Sprite stoppedClock, Sprite ringingClock,
            Sprite gateLamp, Sprite allLamps, Sprite openInn, Sprite rescuedNpc,
            Sprite mountainBattle, Sprite towerBattle)
        {
            combatConfig = progressionConfig;
            heroPrefab = hero;
            enemySprite = enemy;
            townBase = baseMap;
            bridgeOpen = bridge;
            clockStopped = stoppedClock;
            clockRinging = ringingClock;
            lampGateOn = gateLamp;
            lampsAllOn = allLamps;
            innOpen = openInn;
            lamplighterRescued = rescuedNpc;
            battleMountain = mountainBattle;
            battleTower = towerBattle;
        }

        private void Awake()
        {
            stageCamera = GetComponent<Camera>();
            config = JsonUtility.FromJson<CombatConfig>(combatConfig.text);
            string savePath = ArgumentAfter("-save-path");
#if UNITY_EDITOR
            if (string.IsNullOrEmpty(savePath))
                savePath = Path.GetFullPath(Path.Combine(Application.dataPath,
                    "../.agents/tmp/m3-editor-save/save.json"));
#endif
            Service = new ProgressionService(config, new ProfileStorage(savePath));
            World = new WorldService(Service);
            session = new AdventureSession(config, Service, true, World);
            walk = new TownWalkController(World.Area("dusk_town"));
            Input = new InputRouter(new InputSettingsStore(ArgumentAfter("-input-settings-path")));
            keyBindings = gameObject.AddComponent<KeyBindingOverlay>();
            keyBindings.Initialize(Input);
            keyBindings.Opened += HandleSettingsOpened;
            if (Input.RecoveredFromInvalid) Debug.LogWarning("DnfPixel input: " + Input.StatusMessage);
            sound = gameObject.AddComponent<CombatAudio>();
            CreateTownVisuals();
            view = new CombatSliceView(heroPrefab, battleMountain, enemySprite);
            view.SetVisible(false);
            hud = gameObject.AddComponent<M3TownHud>();
            hud.Game = this;
            Message = Service.LoadMessage + "  ·  存档：" + Service.StorageDescription;
            capturePath = ArgumentAfter("-capture-m3");
            captureShot = ArgumentAfter("-m3-shot") ?? "town";
            smokeReportPath = ArgumentAfter("-m3-smoke");
            if (!string.IsNullOrEmpty(ArgumentAfter("-open-input-settings")))
                keyBindings.OpenSettings();
            RefreshTownVisuals();
            if (!string.IsNullOrEmpty(capturePath)) StartCoroutine(CaptureScenario());
            else if (!string.IsNullOrEmpty(smokeReportPath)) StartCoroutine(SmokeAndQuit());
        }

        private static string ArgumentAfter(string flag)
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i + 1 < args.Length; i++)
                if (args[i] == flag) return args[i + 1];
            return null;
        }

        private void CreateTownVisuals()
        {
            worldRoot = new GameObject("Dusk Town - original pixel layers");
            AddTownLayer("base", townBase, -200);
            townLayers["bridge_open"] = AddTownLayer("bridge repaired", bridgeOpen, -190);
            townLayers["clock_stopped"] = AddTownLayer("clock stopped", clockStopped, -185);
            townLayers["clock_ringing"] = AddTownLayer("clock ringing", clockRinging, -184);
            townLayers["lamp_gate"] = AddTownLayer("gate lamp lit", lampGateOn, -180);
            townLayers["lamps_all"] = AddTownLayer("all street lamps lit", lampsAllOn, -179);
            townLayers["inn_open"] = AddTownLayer("inn open", innOpen, -178);
            townLayers["lamplighter"] = AddTownLayer("rescued lamplighter", lamplighterRescued, -177);
            var hero = Instantiate(heroPrefab, worldRoot.transform);
            heroRoot = hero.transform;
            heroRoot.localScale = new Vector3(.44f, .44f, 1);
            foreach (var renderer in hero.GetComponentsInChildren<SpriteRenderer>(true))
                renderer.sortingOrder = 1000;
            UpdateTownHero();
        }

        private SpriteRenderer AddTownLayer(string name, Sprite sprite, int order)
        {
            var item = new GameObject(name);
            item.transform.SetParent(worldRoot.transform, false);
            var renderer = item.AddComponent<SpriteRenderer>();
            renderer.sprite = sprite;
            renderer.sortingOrder = order;
            return renderer;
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
                return;
            }
            if (Mode == M3Mode.Town) UpdateTown();
            else UpdateDungeon();
        }

        private void UpdateTown()
        {
            if (Input.IsPressed(InputActionId.QuickSave))
            {
                SaveNow();
                Input.Consume(InputActionId.QuickSave);
            }
            bool blocked = hud.HasModal || Paused;
            int x = Input.Axis(InputActionId.MoveLeft, InputActionId.MoveRight);
            int y = Input.Axis(InputActionId.MoveUp, InputActionId.MoveDown);
            walk.Tick(x, y, Time.unscaledDeltaTime * 1000f, blocked);
            Nearby = blocked ? null : FindNearby();
            InteractionPrompt = Nearby == null ? "" :
                $" [{Input.KeyLabel(InputActionId.Interact)}] {PromptFor(Nearby)}";
            if (!blocked && Nearby != null && Input.IsPressed(InputActionId.Interact))
            {
                var target = Nearby;
                Input.Consume(InputActionId.Interact);
                hud.OpenInteractable(target);
            }
            else if (blocked) Input.ClearUnconsumed();
            UpdateTownHero();
        }

        private void UpdateDungeon()
        {
            if (Input.IsPressed(InputActionId.Retry))
            {
                RetryCurrentRoom();
                return;
            }
            if (Input.IsPressed(InputActionId.Pause) && !session.Completed && !session.GateReached)
                SetPaused(!Paused);
            if (Input.IsPressed(InputActionId.QuickSave))
            {
                SaveNow();
                Input.Consume(InputActionId.QuickSave);
            }
            if (captureFrozen)
            {
                DrawCombatView();
                return;
            }
            if (Paused || hud.HasModal || session.GateReached || session.Completed || session.RewardBlocked ||
                session.Battle == null)
            {
                Input.ClearUnconsumed();
                DrawCombatView();
                return;
            }
            if (session.WorldBoss && session.BellAvailable && Input.IsPressed(InputActionId.Interact))
            {
                if (session.UseBell()) Message = session.LastMessage;
                Input.Consume(InputActionId.Interact);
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
            DrawCombatView();
        }

        private WorldInteractableDefinition FindNearby()
        {
            WorldInteractableDefinition best = null;
            float bestDistance = 40f * 40f;
            foreach (var row in World.Interactables)
            {
                if (row.area != "dusk_town") continue;
                if (row.kind == "clue" && World.HasEvent(WorldService.HiddenEventId)) continue;
                float dx = row.x - walk.X, dy = row.y - walk.Y;
                float distance = dx * dx + dy * dy;
                if (distance >= bestDistance) continue;
                best = row;
                bestDistance = distance;
            }
            return best;
        }

        private string PromptFor(WorldInteractableDefinition row)
        {
            if (row.kind != "repair") return row.prompt;
            if (World.State.landmarkChoice == row.outcomeValue) return "查看已修通地标与路线";
            if (World.State.landmarkChoice != "unselected") return "查看本局已封锁的另一处修复选择";
            return row.prompt;
        }

        private void UpdateTownHero()
        {
            if (heroRoot == null) return;
            Vector3 position = MapPosition(walk.X, walk.Y);
            heroRoot.localPosition = position;
            float scale = .44f;
            heroRoot.localScale = new Vector3(scale * (walk.Facing < 0 ? -1 : 1), scale, 1);
            foreach (var renderer in heroRoot.GetComponentsInChildren<SpriteRenderer>(true))
                renderer.sortingOrder = 1000 - (int)walk.Y;
        }

        private static Vector3 MapPosition(float x, float y) =>
            new Vector3((x - 320f) / 32f, (y - 180f) / 32f, 0);

        public void OpenInputSettings()
        {
            if (keyBindings != null) keyBindings.OpenSettings();
        }

        public bool OpenRoute(string routeId)
        {
            WorldRouteDefinition route;
            try { route = World.Route(routeId); }
            catch { Message = "路线不存在"; return false; }
            bool entered;
            string reason;
            if (route.mode == "standard") entered = session.Enter(route.layer, out reason);
            else entered = session.EnterWorldRoute(route, out reason);
            if (!entered)
            {
                Message = reason;
                return false;
            }
            hud.CloseModal();
            Mode = M3Mode.Dungeon;
            Paused = false;
            worldRoot.SetActive(false);
            view.SetVisible(true);
            view.SetBackdrop(route.area == "old_tower" ? battleTower : battleMountain);
            clock.Clear();
            Input.ClearUnconsumed();
            sound.StopAll();
            Message = session.LastMessage;
            DrawCombatView();
            return true;
        }

        public bool EnterLayer(int layer)
        {
            foreach (var route in World.Routes)
                if (route.mode == "standard" && route.layer == layer) return OpenRoute(route.id);
            string reason;
            if (!session.Enter(layer, out reason))
            {
                Message = reason;
                return false;
            }
            hud.CloseModal();
            Mode = M3Mode.Dungeon;
            worldRoot.SetActive(false);
            view.SetVisible(true);
            view.SetBackdrop(battleMountain);
            clock.Clear();
            Input.ClearUnconsumed();
            Message = session.LastMessage;
            return true;
        }

        public void LeaveDungeon()
        {
            if (Mode != M3Mode.Dungeon) return;
            if (!session.LeaveDungeon(out string result))
            {
                Message = result;
                return;
            }
            Mode = M3Mode.Town;
            Paused = false;
            view.SetVisible(false);
            worldRoot.SetActive(true);
            clock.Clear();
            Input.ClearUnconsumed();
            sound.StopAll();
            walk.Place(World.Area("dusk_town").entryX, World.Area("dusk_town").entryY);
            Message = result + "；城镇、修复与灯的状态均从存档恢复";
            RefreshTownVisuals();
            UpdateTownHero();
        }

        public void RetryCurrentRoom()
        {
            if (Mode != M3Mode.Dungeon || !session.RetryRoom())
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
        }

        public void RetryReward()
        {
            session.RetryReward(out string result);
            Message = result;
        }

        public void SetPaused(bool paused)
        {
            Paused = paused;
            clock.Clear();
            Input.ClearUnconsumed();
            if (paused && Mode == M3Mode.Dungeon && Battle != null) Battle.ClearPendingInput();
            sound.StopAll();
        }

        public void ConfirmRepair(WorldInteractableDefinition row)
        {
            string request = "repair:" + row.id + ":" + Service.Profile.encounterCounter;
            var result = World.Repair(row.id, request);
            Message = result.Message;
            if (result.Ok) hud.CloseModal();
            RefreshTownVisuals();
        }

        public void RestAtInn()
        {
            string request = "rest:" + Service.Profile.encounterCounter + ":" + Service.Profile.processedRequestIds.Count;
            Message = World.RestAtInn(request).Message;
            RefreshTownVisuals();
        }

        public void EquipSelected(string instanceId)
        {
            var item = Find(instanceId);
            if (item == null) return;
            string slot = "";
            try { slot = Service.Catalog.Item(item.itemId).slot; } catch { }
            Message = Service.Equip(instanceId, slot, Guid.NewGuid().ToString("N")).Message;
        }

        public void UnequipSelected(string instanceId)
        {
            var item = Find(instanceId);
            if (item == null) return;
            string slot = "";
            try { slot = Service.Catalog.Item(item.itemId).slot; } catch { }
            Message = Service.Unequip(slot, Guid.NewGuid().ToString("N")).Message;
        }

        public void SwitchPreset(string presetId)
        {
            Message = Service.SwitchPreset(presetId).Message;
        }

        public void Craft(string recipeId)
        {
            Message = Service.Craft(recipeId, Guid.NewGuid().ToString("N")).Message;
        }

        public void EnhanceSelected(string instanceId)
        {
            long seed = unchecked(Service.Profile.seed +
                Service.Profile.processedRequestIds.Count * 104729L +
                Service.Profile.encounterCounter * 7919L);
            Message = Service.Enhance(instanceId, seed, Guid.NewGuid().ToString("N")).Message;
        }

        public void SaveAndQuit()
        {
            if (SaveNow()) Application.Quit();
        }

        public bool SaveNow()
        {
            bool saved = Service.SaveNow(out string result);
            Message = result;
            return saved;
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

        public void DeleteSave()
        {
            Message = Service.DeleteSave().Message;
            worldRoot.SetActive(true);
            view.SetVisible(false);
            Mode = M3Mode.Town;
            walk.Reset(World.Area("dusk_town"));
            RefreshTownVisuals();
            UpdateTownHero();
        }

        private void RefreshTownVisuals()
        {
            townLayers["bridge_open"].enabled = World.Facility("town.bridge") == "repaired";
            bool clockOn = World.Facility("town.clock") == "ringing";
            townLayers["clock_stopped"].enabled = !clockOn;
            townLayers["clock_ringing"].enabled = clockOn;
            bool all = World.Facility("town.lamp") == "all_lit";
            bool gate = all || World.Facility("town.lamp.gate") == "lit";
            townLayers["lamp_gate"].enabled = gate;
            townLayers["lamps_all"].enabled = all;
            townLayers["inn_open"].enabled = World.Facility("town.inn") == "open";
            townLayers["lamplighter"].enabled = World.Facility("town.lamplighter") == "rescued";
            RefreshTownObstacles();
        }

        private void RefreshTownObstacles()
        {
            var items = new List<TownObstacle> {
                Rect(28, 61, 34, 97), Rect(28, 61, 127, 326),
                Rect(47, 190, 228, 322), Rect(272, 397, 224, 322),
                Rect(197, 268, 184, 236), Rect(366, 510, 190, 248),
                Rect(464, 579, 135, 213), Rect(544, 613, 210, 325),
                Rect(245, 279, 34, 82), Rect(357, 391, 34, 82),
                Rect(530, 594, 96, 121),
            };
            if (World.Facility("town.bridge") != "repaired")
                items.Add(Rect(62, 117, 98, 127));
            walk.SetObstacles(items);
        }

        private static TownObstacle Rect(float minX, float maxX, float minY, float maxY) =>
            new TownObstacle { minX = minX, maxX = maxX, minY = minY, maxY = maxY };

        private void HandleSettingsOpened()
        {
            Input.ClearUnconsumed();
            clock.Clear();
            sound.StopAll();
            if (Mode == M3Mode.Dungeon && Battle != null)
            {
                Paused = true;
                Battle.ClearPendingInput();
            }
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

        private void DrawCombatView()
        {
            if (view == null || session == null || session.Battle == null) return;
            bool stopped = Paused || session.Completed || session.GateReached || session.RewardBlocked ||
                           session.Battle.Phase == BattlePhase.Defeated || hud.HasModal;
            view.Draw(session.Battle, stopped);
        }

        private void FitCamera()
        {
            if (Mode == M3Mode.Town)
                stageCamera.orthographicSize = Mathf.Max(180f / 32f, 320f / (stageCamera.aspect * 32f));
            else
                stageCamera.orthographicSize = Mathf.Max(BattleSimulation.Height,
                    BattleSimulation.Width / stageCamera.aspect) / (2 * 32f);
        }

        private IEnumerator CaptureScenario()
        {
            yield return null;
            PrepareCaptureState();
            yield return new WaitForEndOfFrame();
            if (captureShot == "combat") yield return new WaitForSecondsRealtime(1.45f);
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(capturePath);
            yield return new WaitForSecondsRealtime(.8f);
            Application.Quit();
        }

        private IEnumerator SmokeAndQuit()
        {
            yield return null;
            string report = "";
            try
            {
                var smoke = new AdventureSession(config, Service, false, World);
                if (!smoke.Enter(1, out string reason)) throw new InvalidOperationException(reason);
                for (int safety = 0; safety < 200 && smoke.Active && !smoke.GateReached &&
                     !smoke.Completed && smoke.Battle.Phase == BattlePhase.Fighting; safety++)
                {
                    foreach (var enemy in smoke.Battle.Enemies)
                    {
                        if (!enemy.IsAlive) continue;
                        enemy.X = 360;
                        enemy.Y = 500;
                    }
                    smoke.Tick(new CombatCommand(basicAttack: true));
                    for (int tick = 0; tick < 75 && smoke.Battle.Phase == BattlePhase.Fighting; tick++)
                        smoke.Tick(default);
                }
                if (Service.MaterialCount(WorldService.KeyMaterial) != 1)
                    throw new InvalidOperationException("first trip did not grant key material");
                if (!smoke.LeaveDungeon(out string leave)) throw new InvalidOperationException(leave);
                var repaired = World.Repair("bridge", "m3-build-smoke-repair");
                if (!repaired.Ok) throw new InvalidOperationException(repaired.Message);
                if (!SaveNow()) throw new InvalidOperationException(Message);
                string savePath = ArgumentAfter("-save-path");
                var reopened = new ProgressionService(config, new ProfileStorage(savePath));
                var reopenedWorld = new WorldService(reopened);
                if (reopened.Profile.level != 2 || reopenedWorld.State.landmarkChoice != "bridge" ||
                    reopenedWorld.Facility("town.bridge") != "repaired" ||
                    reopenedWorld.Facility("town.clock") != "stopped")
                    throw new InvalidOperationException("reopen did not restore bridge/level state");
                report = "PASS M3 build smoke: new -> real room clear -> key material -> town -> repair bridge -> save -> reopen\n";
            }
            catch (Exception exception)
            {
                report = "FAIL M3 build smoke: " + exception + "\n";
            }
            File.WriteAllText(smokeReportPath, report);
            Debug.Log(report.Trim());
            yield return new WaitForSecondsRealtime(.2f);
            Application.Quit(report.StartsWith("PASS", StringComparison.Ordinal) ? 0 : 1);
        }

        private void PrepareCaptureState()
        {
            if (capturePrepared) return;
            capturePrepared = true;
            if (captureShot == "bridge-fixed" || captureShot == "clock-fixed" ||
                captureShot == "hidden" || captureShot == "combat")
            {
                Service.GrantRoomClear(1, 411, "capture-first-clear");
                string choice = captureShot == "bridge-fixed" || captureShot == "combat" ? "bridge" : "clock";
                World.Repair(choice, "capture-repair-" + choice);
            }
            if (captureShot == "hidden")
                World.DiscoverHiddenEvent("capture-hidden");
            RefreshTownVisuals();
            if (captureShot == "bridge-fixed")
                walk.Place(108, 112);
            else if (captureShot == "prompt")
                walk.Place(126, 112);
            else if (captureShot == "clock-fixed")
                walk.Place(580, 196);
            else if (captureShot == "hidden")
                walk.Place(435, 94);
            else if (captureShot == "combat")
            {
                OpenRoute("sentry_route");
                for (int i = 0; i < 2400 && !session.Battle.Enemies[0].IsWarning; i++)
                    session.Tick(default);
                captureFrozen = true;
                DrawCombatView();
                return;
            }
            UpdateTownHero();
            Nearby = FindNearby();
            InteractionPrompt = Nearby == null ? "" :
                $" [{Input.KeyLabel(InputActionId.Interact)}] {PromptFor(Nearby)}";
            Message = captureShot == "town" ? "新档已进入暮铃镇；方向键行走，靠近地标按 Z 交互。" : Message;
        }

        private void OnApplicationFocus(bool focused)
        {
            if (!focused && Mode == M3Mode.Dungeon && session?.Battle != null &&
                !session.Completed && !session.GateReached) SetPaused(true);
        }

        private void OnApplicationQuit()
        {
            if (Service != null) Service.SaveNow(out _);
        }

        private void OnDestroy()
        {
            view?.Dispose();
        }
    }
}
