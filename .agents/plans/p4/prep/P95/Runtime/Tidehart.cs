namespace DnfPixel.Combat
{
    // A temporary contract owned by one combat simulation, never a fourth familiar slot.
    public sealed class Tidehart
    {
        public const string Id = "summoner_tidehart";
        public const int Level = 50, Cost = 36, CooldownTicks = 2880, WindowTicks = 360, DelayTicks = 36;
        public const int MainPower = 46, EchoPower = 18, EchoTicks = 18;
        public const int MinSpan = 48, MaxSpan = 480, MainRadius = 42, EchoRadius = 16;
        public static int EffectiveCost => Cost;

        public bool Enabled { get; internal set; }
        public string Phase { get; private set; } = "idle";
        public string Hint { get; private set; } = "";
        public int PhaseAge { get; private set; }
        public int Age { get; private set; }
        public int Cooldown { get; private set; }
        public bool Waiting => Phase == "mark";
        public bool EchoPending => Phase == "wave";
        public int EchoAge => EchoPending ? PhaseAge : Phase == "echo" ? EchoTicks + PhaseAge : 0;
        public float X1 { get; private set; }
        public float Y1 { get; private set; }
        public float X2 { get; private set; }
        public float Y2 { get; private set; }
        public long CommandSequence { get; private set; }
        public long PetInstanceId { get; private set; }
        public long PartnerInstance { get; private set; }
        public int PartnerSlot { get; private set; } = -1;
        internal bool Queued;
        int hintTicks;

        public bool PreviewValid(float x, float y)
        {
            float dx = x - X1, dy = y - Y1, span = dx * dx + dy * dy;
            return Waiting && span >= MinSpan * MinSpan && span <= MaxSpan * MaxSpan;
        }

        // Project the current enemy feet onto the closed segment. End caps are round;
        // neither infinite line extensions nor sprite/hurtbox size widen the shoal.
        internal bool Contains(float x, float y, int radius)
        {
            float dx = X2 - X1, dy = Y2 - Y1;
            float t = ((x - X1) * dx + (y - Y1) * dy) / (dx * dx + dy * dy);
            t = System.Math.Clamp(t, 0, 1);
            float rx = x - (X1 + dx * t), ry = y - (Y1 + dy * t);
            return rx * rx + ry * ry <= radius * radius;
        }

        internal void Notice(string text) { Hint = text; hintTicks = 140; }

        internal void Mark(SummonPact pact, float x, float y, int rest)
        {
            // The longest-lived contract leads; a renewal retains its identity.
            PartnerSlot = 0;
            for (int i = 1; i < 3; ++i) if (pact.Life(i) > pact.Life(PartnerSlot)) PartnerSlot = i;
            PartnerInstance = pact.Instance[PartnerSlot];
            PetInstanceId = ++pact.NextPet;
            CommandSequence = pact.Sequence + 1;
            X1 = X2 = x; Y1 = Y2 = y;
            Cooldown = rest;
            Age = PhaseAge = 0;
            Phase = "mark";
            Notice("首岸已定 · 换位再按引潮鹿");
        }

        internal void Wave(float x, float y)
        {
            X2 = x; Y2 = y;
            Phase = "wave"; PhaseAge = 0;
        }

        internal void Echo() { Phase = "echo"; PhaseAge = 0; }

        internal bool Tick(SummonPact pact)
        {
            bool pressed = Queued;
            Queued = false;
            if (Cooldown > 0) Cooldown--;
            if (hintTicks > 0 && --hintTicks == 0) Hint = "";
            if (Phase == "idle") return pressed;
            Age++; PhaseAge++;
            if (Waiting || EchoPending)
            {
                if (!pact.IsActive(PartnerSlot) || pact.Instance[PartnerSlot] != PartnerInstance)
                {
                    Cancel("领契伙伴已离场");
                    return false;
                }
                if (Waiting && Age >= WindowTicks)
                {
                    Phase = "fade"; PhaseAge = 0;
                    Notice("水印已退潮");
                    return false;
                }
            }
            else if (PhaseAge >= EchoTicks) Clear();
            return pressed;
        }

        void Clear()
        {
            Phase = "idle";
            Age = PhaseAge = 0;
            X1 = Y1 = X2 = Y2 = 0;
            PartnerSlot = -1;
            PartnerInstance = PetInstanceId = CommandSequence = 0;
        }

        internal void Cancel(string reason)
        {
            Queued = false;
            if (Waiting || EchoPending) Notice(reason);
            Clear();
        }

        internal void ResetRoom()
        {
            Cancel("");
            Hint = "";
            Cooldown = hintTicks = 0;
        }
    }
}
