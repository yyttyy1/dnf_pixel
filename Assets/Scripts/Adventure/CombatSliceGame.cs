using System.Collections;
using DnfPixel.Audio;
using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Adventure
{
    [RequireComponent(typeof(Camera))]
    public sealed class CombatSliceGame : MonoBehaviour
    {
        [SerializeField] private TextAsset combatConfig;
        [SerializeField] private GameObject heroPrefab;
        [SerializeField] private Sprite backdrop, enemySprite;

        private readonly CombatFrameClock clock = new CombatFrameClock();
        private Camera stageCamera;
        private CombatSliceView view;
        private CombatSliceHud hud;
        private CombatAudio sound;
        private InputRouter input;
        private KeyBindingOverlay keyBindings;
        private string capturePath;
        public BattleSimulation Battle { get; private set; }
        public bool Paused { get; private set; }

        public void OpenInputSettings()
        {
            if (keyBindings != null) keyBindings.OpenSettings();
        }

        public void Configure(TextAsset config, GameObject hero, Sprite stage, Sprite enemy)
        {
            combatConfig = config;
            heroPrefab = hero;
            backdrop = stage;
            enemySprite = enemy;
        }

        private void Awake()
        {
            stageCamera = GetComponent<Camera>();
            var config = JsonUtility.FromJson<CombatConfig>(combatConfig.text);
            Battle = new BattleSimulation(config);
            input = new InputRouter(new InputSettingsStore(ArgumentAfter("-input-settings-path")));
            keyBindings = gameObject.AddComponent<KeyBindingOverlay>();
            keyBindings.Initialize(input);
            keyBindings.Opened += () => SetPaused(true);
            input.Changed += Draw;
            if (input.RecoveredFromInvalid) Debug.LogWarning("DnfPixel input: " + input.StatusMessage);
            sound = gameObject.AddComponent<CombatAudio>();
            view = new CombatSliceView(heroPrefab, backdrop, enemySprite);
            hud = new CombatSliceHud(view.Portrait, stageCamera, input.Profile);
            FitCamera();
            capturePath = ArgumentAfter("-capture-slice");
            if (!string.IsNullOrEmpty(capturePath))
            {
                // 自动截图入口只用于构建烟测：推进到首个可读预警，不改变正常启动路径。
                for (int i = 0; i < 600; i++)
                {
                    bool warning = false;
                    foreach (var enemy in Battle.Enemies) warning |= enemy.IsWarning;
                    if (warning) break;
                    Battle.Tick(default);
                }
            }
            if (!string.IsNullOrEmpty(ArgumentAfter("-open-input-settings")))
                keyBindings.OpenSettings();
            Draw();
            if (!string.IsNullOrEmpty(capturePath)) StartCoroutine(CaptureAndQuit());
        }

        private static string ArgumentAfter(string flag)
        {
            var args = System.Environment.GetCommandLineArgs();
            for (int i = 0; i + 1 < args.Length; i++)
                if (args[i] == flag) return args[i + 1];
            return null;
        }

        private IEnumerator CaptureAndQuit()
        {
            yield return new WaitForEndOfFrame();
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(capturePath);
            yield return new WaitForSecondsRealtime(.6f);
            Application.Quit();
        }

        private void FitCamera()
        {
            stageCamera.orthographicSize = Mathf.Max(BattleSimulation.Height,
                BattleSimulation.Width / stageCamera.aspect) / (2 * 32f);
        }

        private void Update()
        {
            FitCamera();
            if (keyBindings.IsOpen) return;

            input.Poll();
            if (input.IsPressed(InputActionId.Mute))
            {
                sound.Muted = !sound.Muted;
                input.Consume(InputActionId.Mute);
                Draw();
            }
            if (input.IsPressed(InputActionId.Retry))
            {
                if (Battle.Phase == BattlePhase.Completed) Battle.ResetRun();
                else Battle.RetryRoom();
                SetPaused(false);
                return;
            }
            if (input.IsPressed(InputActionId.Pause) && !Battle.Finished)
            {
                SetPaused(!Paused);
                return;
            }
            if (Paused || Battle.Finished)
            {
                input.ClearUnconsumed();
                Draw();
                return;
            }

            int x = input.Axis(InputActionId.MoveLeft, InputActionId.MoveRight);
            int y = input.Axis(InputActionId.MoveUp, InputActionId.MoveDown);
            bool basic = input.IsPressed(InputActionId.BasicAttack);
            bool jump = input.IsPressed(InputActionId.Jump);
            bool chase = input.IsPressed(InputActionId.Chase);
            bool @break = input.IsPressed(InputActionId.Break);
            bool guard = input.IsPressed(InputActionId.Guard);

            int ticks = clock.AccumulateMs(Time.unscaledDeltaTime * 1000f);
            for (int i = 0; i < ticks; i++)
            {
                Battle.Tick(new CombatCommand(x, y, i == 0 && basic, i == 0 && chase,
                    i == 0 && @break, i == 0 && guard, jump: i == 0 && jump));
                DrainEvents();
            }
            if (ticks > 0) input.ClearUnconsumed();
            Draw();
        }

        private void DrainEvents()
        {
            while (Battle.TryDrainEvent(out var item))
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
        }

        private void SetPaused(bool value)
        {
            Paused = value;
            keyBindings.ShowPauseLauncher = value && !Battle.Finished;
            clock.Clear();
            input.ClearUnconsumed();
            if (value) Battle.ClearPendingInput();
            sound.StopAll();
            Draw();
        }

        private void OnApplicationFocus(bool focused)
        {
            if (!focused && Battle != null && !Battle.Finished) SetPaused(true);
        }

        private void Draw()
        {
            view.Draw(Battle, Paused || Battle.Finished);
            hud.Draw(Battle, Paused, sound != null && sound.Muted, input.Profile, input);
        }

        private void OnDestroy()
        {
            if (input != null) input.Changed -= Draw;
            hud?.Dispose();
            view?.Dispose();
        }
    }
}
