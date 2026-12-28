using System;
using System.IO;
using System.Linq;
using DnfPixel.Audio;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using M4.SoloTrial;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game : MonoBehaviour
    {
        [SerializeField] TextAsset combatConfig;
        [SerializeField] GameObject heroPrefab;
        [SerializeField] Sprite townBase, enemySprite, battleMountain, battleTower, lampGateOn, lampsAllOn;
        Campaign game;
        CampaignControls controls;
        CombatConfig config;
        InputRouter keys;
        KeyBindingOverlay bindings;
        CampaignSounds sounds;
        CombatSliceView view;
        Camera stage;
        GameObject trial;
        Transform target, hero;
        WorldDriver world;
        TownCanvas canvas;
        bool focused = true;
        Font font;
        string error;
        int tab, page;
        string DataFolder { get; set; }

        void Awake()
        {
            font = Font.CreateDynamicFontFromOSFont(new[]{ "Microsoft YaHei", "SimHei", "Arial" }, 24);
            try
            {
                stage = GetComponent<Camera>();
                config = JsonUtility.FromJson<CombatConfig>(combatConfig.text);
                DataFolder = CampaignDataFolder.Open(Application.dataPath,
                    Application.isEditor ? null : Application.persistentDataPath, Application.isEditor, out string folderNotice);
                string savePath = RosterSavePath();
                game = new Campaign(config, savePath, roster.Get(RosterId).ClassId);
                game.ShowSummit = OpenSummit;
                game.ShowHomecoming = first => world.OnHomecoming(first);
                keys = new InputRouter(new InputSettingsStore(Path.Combine(DataFolder, "input.json")));
                controls = new CampaignControls(game, keys);
                bindings = gameObject.AddComponent<KeyBindingOverlay>();
                bindings.Initialize(keys);
                bindings.Opened += controls.Flush;
                sounds = new CampaignSounds(gameObject);
                game.AudioCue = sounds.Queue;
                controls.ToggleSound = ToggleSfx;
                InitPreferences();
                world = controls.OpenWorld(TownCanvas.Bytes("broken"),TownCanvas.Bytes("repaired"));
                canvas = new TownCanvas();
                canvas.LoadStyle(DataFolder);
                AttachTravel();
                InitWardrobe();
                canvas.Appearance = () => Appearance;
                bindings.Opened += world.Freeze;
                view = new CombatSliceView(heroPrefab, battleMountain, enemySprite);
                game.Signal += view.OnMonsterSignal;
                game.Signal += e => view.OnChapterSignal(game.Battle, e);
                game.ShowEchoBoard = () => OpenEchoHunt();
                game.Signal += ObserveBounty;
                game.Signal += ObserveReport;
                trial = new GameObject("单人试炼");
                var background = Layer(trial, battleTower, -100);
                background.transform.localScale = new Vector3(BattleSimulation.Width / battleTower.rect.width,
                    BattleSimulation.Height / battleTower.rect.height, 1);
                hero = Instantiate(heroPrefab, trial.transform).transform;
                target = Layer(trial, enemySprite, 5).transform;
                DrawStage();
                if (folderNotice != null) game.Message += "  " + folderNotice;
                Debug.Log("Town v02 ready: 8 layers, 2 masks, H11, " + world.Near);
                Debug.Log("M4 campaign ready: " + game.Objective + " · Lv." + game.P.level);
            }
            catch (Exception e) { Debug.LogException(e); error = e.Message; }
        }

        SpriteRenderer Layer(GameObject root, Sprite sprite, int order)
        {
            var renderer = new GameObject(sprite.name).AddComponent<SpriteRenderer>();
            renderer.transform.SetParent(root.transform, false);
            renderer.sprite = sprite;
            renderer.sortingOrder = order;
            return renderer;
        }

        void Update()
        {
            if (error != null) return;
            PumpExpedition(Time.unscaledDeltaTime);
            if (TickHomecoming() || TickAtlas() || ExpeditionKeys()) { SyncSound(); return; }
            bool paused=controls.Paused;
            if (!PreferencesFrame()) world.Frame(Time.unscaledDeltaTime * 1000f,false);
            TickReport(Time.unscaledDeltaTime);
            if (!paused && controls.Paused) EnterPause();
            SyncPanel();
            DrawStage();
            SyncSound();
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
            var worn = Appearance;
            trial.SetActive(game.InTrial);
            view.SetVisible(game.Battle != null);
            stage.orthographicSize = game.InRoom ? Mathf.Max(BattleSimulation.Height, BattleSimulation.Width / stage.aspect) / 64f :
                Mathf.Max(360, 640 / stage.aspect) / 64f;
            if (game.Battle != null)
            {
                view.SetCampaignBackdrop(game, battleMountain, battleTower);
                view.Draw(game.Battle, controls.Paused || !game.Running, worn);
            }
            if (game.InTrial)
            {
                var gate = game.Trial;
                hero.localPosition = CombatSliceView.Position(gate.X, gate.Y);
                target.localPosition = CombatSliceView.Position(gate.TargetX, gate.TargetY);
                DrawFinaleStage(worn);
            }
        }

        void OnApplicationFocus(bool focused)
        {
            this.focused = focused;
            if (world==null) return;
            FocusPreferences(focused);
            // Losing focus cancels sensitive quotes before the next IMGUI event.
            if (!focused && HubFind(atlas)?.Close != null) SetAtlas(AtlasPage.Closed);
            if (focused) return;
            game?.Battle?.SuspendSummons();
            game?.Trial.SuspendSummons();
            world.Freeze();
            if (game.Running && !controls.Paused) { controls.SetPaused(true); EnterPause(); }
        }
        void OnDestroy()
        {
            TownFrames.Dispose();
            TownGlyphs.Dispose();
            DisposeCrest();
            DisposeForge();
            DisposeFightIcons();
            damageDigits.Dispose();
            StopExpedition();
            CloseLobby();
            DisposeFinale();
            sounds?.Dispose(); view?.Dispose(); canvas?.Dispose();
        }
    }
}
