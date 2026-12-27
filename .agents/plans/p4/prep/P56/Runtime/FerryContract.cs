namespace DnfPixel.Adventure
{
    // Native pixels, top-left origin. The sign has no QuayMap gate index.
    public static class FerryBoard
    {
        public const string Site = "ferry_board", Quay = "bell_quay", Town = "dusk_town";
        public const string Mist = "mist_crossing", Lantern = "lantern_walk", Mirror = "mirror_hall";
        public const int X = 408, Y = 164, Radius = 32;
        public const int ReturnX = 320, ReturnY = 224, TownX = 782, TownY = 602;
        public static int ReturnSeatX(int seat) => seat == 0 ? 296 : seat == 1 ? 344 :
            throw new System.ArgumentOutOfRangeException(nameof(seat));

        // Geometry only: eligibility and both players' independent confirmations belong to the host.
        public static bool CanTouch(double x, double y, byte[] walkmask)
        {
            double dx = X - x, dy = Y - y;
            if (walkmask?.Length != 640 * 360 || !(dx * dx + dy * dy < Radius * Radius)) return false;
            bool Open(int col, int row) => walkmask[row * 640 + col] == 255;
            int i = (int)x, j = (int)y, sx = System.Math.Sign(dx), sy = System.Math.Sign(dy);
            if (!Open(i, j)) return false;
            while (i != X || j != Y)
            {
                double tx = i == X ? double.PositiveInfinity : (i + (sx > 0 ? 1 : 0) - x) / dx;
                double ty = j == Y ? double.PositiveInfinity : (j + (sy > 0 ? 1 : 0) - y) / dy;
                // A corner touches both orthogonal neighbours as well as the diagonal.
                if (tx <= ty && !Open(i + sx, j) || ty <= tx && !Open(i, j + sy)) return false;
                if (tx <= ty) i += sx;
                if (ty <= tx) j += sy;
                if (!Open(i, j)) return false;
            }
            return true;
        }

        public static bool CanBoard(FerryTrip trip, bool paired, bool mirrorVerified)
        {
            if (trip.Paired != paired || (trip.KiteFirst && trip.MapId != Lantern)) return false;
            if (trip.Mode == FerryMode.Practice)
                return !paired && trip.MapId == Mirror && (uint)trip.PracticePart < 3;
            if (trip.Mode != FerryMode.Full || trip.PracticePart != 0) return false;
            if (paired) return mirrorVerified && trip.MapId == Mirror;
            return trip.MapId == Mist || trip.MapId == Lantern || trip.MapId == Mirror;
        }
    }

    public enum FerryMode { Full, Practice }
    public enum FerryExit { Stay, Quay, Town }

    public readonly struct FerryTrip
    {
        public readonly string MapId;
        public readonly FerryMode Mode;
        public readonly bool Paired;
        public readonly bool KiteFirst;
        public readonly int PracticePart; // 0 留位, 1 折返, 2 破屏
        public FerryTrip(string mapId, FerryMode mode = FerryMode.Full, bool paired = false,
            bool kiteFirst = false, int practicePart = 0)
        { MapId = mapId; Mode = mode; Paired = paired; KiteFirst = kiteFirst; PracticePart = practicePart; }
    }

    // A factory stages only a playable map. Null means unavailable; keep the quay.
    public interface IFerryVisit : System.IDisposable
    {
        string MapId { get; }
        FerryExit Step(float ms);
        void Draw();
    }
}
