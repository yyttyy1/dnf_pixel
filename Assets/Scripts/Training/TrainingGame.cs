using DnfPixel.Audio;
using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Training
{
    [RequireComponent(typeof(Camera))]
    public sealed class TrainingGame : MonoBehaviour
    {
        [SerializeField] private TextAsset combatConfig;
        [SerializeField] private GameObject heroPrefab;
        [SerializeField] private Sprite backdrop, dummy;
        [Tooltip("可选：按 Animation.csv 的帧名匹配正式走路和出招图。")]
        [SerializeField] private Sprite[] actionFrames;

        private TrainingView view;
        private TrainingHud hud;
        private TrainingAudio sound;
        private InputRouter input;
        private KeyBindingOverlay keyBindings;
        private Camera stageCamera;
        private float lagMs;
        private bool attackQueued;
        public TrainingRoom Room { get; private set; }
        public bool Paused { get; private set; }

        public void OpenInputSettings()
        {
            if (keyBindings != null) keyBindings.OpenSettings();
        }

        private void Awake()
        {
            stageCamera = GetComponent<Camera>();
            Room = new TrainingRoom(JsonUtility.FromJson<CombatConfig>(combatConfig.text));
            input = new InputRouter(new InputSettingsStore(ArgumentAfter("-input-settings-path")));
            keyBindings = gameObject.AddComponent<KeyBindingOverlay>();
            keyBindings.Initialize(input);
            keyBindings.Opened += () => SetPaused(true);
            input.Changed += Draw;
            if (input.RecoveredFromInvalid) Debug.LogWarning("DnfPixel input: " + input.StatusMessage);
            sound = gameObject.AddComponent<TrainingAudio>();
            view = new TrainingView(heroPrefab, backdrop, dummy, actionFrames);
            hud = new TrainingHud(view.Portrait, stageCamera, input.Profile);
            FitCamera();
            if (!string.IsNullOrEmpty(ArgumentAfter("-open-input-settings")))
                keyBindings.OpenSettings();
            Draw();
        }

        private void FitCamera()
        {
            stageCamera.orthographicSize = Mathf.Max(TrainingRoom.Height,
                TrainingRoom.Width / stageCamera.aspect) / (2 * TrainingView.PixelsPerUnit);
        }

        private static string ArgumentAfter(string flag)
        {
            string[] args = System.Environment.GetCommandLineArgs();
            for (int i = 0; i + 1 < args.Length; i++)
                if (args[i] == flag) return args[i + 1];
            return null;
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
                Room.Reset();
                SetPaused(false);
                return;
            }
            if (input.IsPressed(InputActionId.Pause) && !Room.Finished) SetPaused(!Paused);
            if (Room.Finished || Paused)
            {
                input.ClearUnconsumed();
                Draw();
                return;
            }

            int x = input.Axis(InputActionId.MoveLeft, InputActionId.MoveRight);
            int y = input.Axis(InputActionId.MoveUp, InputActionId.MoveDown);
            attackQueued = input.IsPressed(InputActionId.BasicAttack);

            // 帧间锁存短按；卡顿时限制追帧数，防止切回窗口后战斗快进。
            lagMs += Mathf.Min(Time.unscaledDeltaTime * 1000, 100);
            int ticks = 0;
            while (lagMs >= TrainingRoom.TickMs)
            {
                var oldPhase = Room.Phase;
                string oldSegment = Room.Skill.SegmentId;
                int hits = Room.Hits, hearts = Room.Hearts;
                Room.Tick(new PlayerCommand(x, y, attackQueued));
                attackQueued = false;
                ticks++;
                lagMs -= TrainingRoom.TickMs;
                if (Room.Skill.SegmentId == "strike" && oldSegment != "strike") sound.Swing();
                if (hits != Room.Hits || hearts != Room.Hearts) sound.Hit();
                if (oldPhase == RoomPhase.Fighting && (Room.Phase == RoomPhase.Intermission || Room.Phase == RoomPhase.Cleared))
                    sound.ClearRoom();
            }
            if (ticks > 0) input.ClearUnconsumed();
            Draw();
        }

        private void SetPaused(bool value)
        {
            Paused = value;
            keyBindings.ShowPauseLauncher = value && !Room.Finished;
            lagMs = 0;
            attackQueued = false;
            input.ClearUnconsumed();
            sound.StopAll();
            Draw();
        }

        private void OnApplicationFocus(bool focused)
        {
            if (!focused && Room != null && !Room.Finished) SetPaused(true);
        }

        private void Draw()
        {
            view.Draw(Room, Paused || Room.Finished);
            hud.Draw(Room, Paused, sound.Muted, input.Profile, input);
        }

        private void OnDestroy()
        {
            if (input != null) input.Changed -= Draw;
            hud?.Dispose();
            view?.Dispose();
        }
    }
}
