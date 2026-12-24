using DnfPixel.Audio;
using DnfPixel.Combat;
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
        private Camera stageCamera;
        private float lagMs;
        private bool attackQueued;
        private int aim;
        public TrainingRoom Room { get; private set; }
        public bool Paused { get; private set; }

        private void Awake()
        {
            stageCamera = GetComponent<Camera>();
            Room = new TrainingRoom(JsonUtility.FromJson<CombatConfig>(combatConfig.text));
            sound = gameObject.AddComponent<TrainingAudio>();
            view = new TrainingView(heroPrefab, backdrop, dummy, actionFrames);
            hud = new TrainingHud(view.Portrait, stageCamera);
            FitCamera();
            Draw();
        }

        private void FitCamera()
        {
            stageCamera.orthographicSize = Mathf.Max(TrainingRoom.Height,
                TrainingRoom.Width / stageCamera.aspect) / (2 * TrainingView.PixelsPerUnit);
        }

        private static int Key(KeyCode a, KeyCode b) => Input.GetKey(a) || Input.GetKey(b) ? 1 : 0;

        private void Update()
        {
            FitCamera();
            if (Input.GetKeyDown(KeyCode.M))
            {
                sound.Muted = !sound.Muted;
                hud.Draw(Room, Paused, sound.Muted);
            }
            if (Input.GetKeyDown(KeyCode.R))
            {
                Room.Reset();
                SetPaused(false);
                return;
            }
            if (Input.GetKeyDown(KeyCode.Escape) && !Room.Finished) SetPaused(!Paused);
            if (Room.Finished || Paused) return;

            int x = Key(KeyCode.D, KeyCode.RightArrow) - Key(KeyCode.A, KeyCode.LeftArrow);
            int y = Key(KeyCode.S, KeyCode.DownArrow) - Key(KeyCode.W, KeyCode.UpArrow);
            bool click = Input.GetMouseButtonDown(0);
            if (Input.GetKeyDown(KeyCode.J) || Input.GetKeyDown(KeyCode.Space) || click)
            {
                attackQueued = true;
                float cursor = stageCamera.ScreenToWorldPoint(Input.mousePosition).x;
                aim = click ? (cursor < TrainingView.Position(Room.X, Room.Y).x ? -1 : 1)
                    : x != 0 ? x : Room.Facing;
            }

            // 帧间锁存短按；卡顿时限制追帧数，防止切回窗口后战斗快进。
            lagMs += Mathf.Min(Time.unscaledDeltaTime * 1000, 100);
            while (lagMs >= TrainingRoom.TickMs)
            {
                var oldPhase = Room.Phase;
                string oldSegment = Room.Skill.SegmentId;
                int hits = Room.Hits, hearts = Room.Hearts;
                Room.Tick(new PlayerCommand(x, y, attackQueued, aim));
                attackQueued = false;
                lagMs -= TrainingRoom.TickMs;
                if (Room.Skill.SegmentId == "strike" && oldSegment != "strike") sound.Swing();
                if (hits != Room.Hits || hearts != Room.Hearts) sound.Hit();
                if (oldPhase == RoomPhase.Fighting && (Room.Phase == RoomPhase.Intermission || Room.Phase == RoomPhase.Cleared))
                    sound.ClearRoom();
            }
            Draw();
        }

        private void SetPaused(bool value)
        {
            Paused = value;
            lagMs = 0;
            attackQueued = false;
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
            hud.Draw(Room, Paused, sound.Muted);
        }

        private void OnDestroy()
        {
            hud?.Dispose();
            view?.Dispose();
        }
    }
}
