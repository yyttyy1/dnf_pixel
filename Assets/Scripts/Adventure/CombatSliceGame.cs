using System.Collections;
using DnfPixel.Audio;
using DnfPixel.Combat;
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
        private string capturePath;
        public BattleSimulation Battle { get; private set; }
        public bool Paused { get; private set; }

        private static int Key(KeyCode a, KeyCode b) => Input.GetKey(a) || Input.GetKey(b) ? 1 : 0;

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
            sound = gameObject.AddComponent<CombatAudio>();
            view = new CombatSliceView(heroPrefab, backdrop, enemySprite);
            hud = new CombatSliceHud(view.Portrait, stageCamera);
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
            if (Input.GetKeyDown(KeyCode.M))
            {
                sound.Muted = !sound.Muted;
                Draw();
            }
            if (Input.GetKeyDown(KeyCode.R))
            {
                if (Battle.Phase == BattlePhase.Completed) Battle.ResetRun();
                else Battle.RetryRoom();
                SetPaused(false);
                return;
            }
            if (Input.GetKeyDown(KeyCode.Escape) && !Battle.Finished) SetPaused(!Paused);
            if (Paused || Battle.Finished) return;

            int x = Key(KeyCode.D, KeyCode.RightArrow) - Key(KeyCode.A, KeyCode.LeftArrow);
            int y = Key(KeyCode.S, KeyCode.DownArrow) - Key(KeyCode.W, KeyCode.UpArrow);
            bool click = Input.GetMouseButtonDown(0);
            bool basic = Input.GetKeyDown(KeyCode.J) || Input.GetKeyDown(KeyCode.Space) || click;
            bool chase = Input.GetKeyDown(KeyCode.K);
            bool @break = Input.GetKeyDown(KeyCode.L);
            bool guard = Input.GetKeyDown(KeyCode.I) || Input.GetKeyDown(KeyCode.RightShift);
            int aim = 0;
            if (click)
            {
                float cursor = stageCamera.ScreenToWorldPoint(Input.mousePosition).x;
                aim = cursor < CombatSliceView.Position(Battle.X, Battle.Y).x ? -1 : 1;
            }
            else if (x != 0) aim = x;
            else if (Input.GetKey(KeyCode.LeftArrow) || Input.GetKey(KeyCode.A)) aim = -1;
            else if (Input.GetKey(KeyCode.RightArrow) || Input.GetKey(KeyCode.D)) aim = 1;

            int ticks = clock.AccumulateMs(Time.unscaledDeltaTime * 1000f);
            for (int i = 0; i < ticks; i++)
            {
                Battle.Tick(new CombatCommand(x, y, i == 0 && basic, i == 0 && chase,
                    i == 0 && @break, i == 0 && guard, aim));
                DrainEvents();
            }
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
            clock.Clear();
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
            hud.Draw(Battle, Paused, sound != null && sound.Muted);
        }

        private void OnDestroy()
        {
            hud?.Dispose();
            view?.Dispose();
        }
    }
}
