namespace DnfPixel.Expedition
{
    public enum QuayCommand
    {
        Ready, Cancel, NearRing, LeftRing, ConfirmRing, Loaded, LoadFailed, Arrived,
        NearGate, LeftGate, Open, Retry, Home, Leave
    }

    public static class QuayCommands
    {
        // The transport supplies sender. Never reconstruct a fresh ticket on receipt.
        public static bool Dispatch(this QuayParty host, int sender, QuayTicket t, QuayCommand command)
        {
            if (sender != t.Seat) return false;
            switch (command)
            {
                case QuayCommand.Ready: return host.Ready(t);
                case QuayCommand.Cancel: return host.Cancel(t);
                case QuayCommand.NearRing: return host.AtRing(t,true);
                case QuayCommand.LeftRing: return host.AtRing(t,false);
                case QuayCommand.ConfirmRing: return host.ConfirmRing(t);
                case QuayCommand.Loaded: return host.Loaded(t,true);
                case QuayCommand.LoadFailed: return host.Loaded(t,false);
                case QuayCommand.Arrived: return host.Arrived(t);
                case QuayCommand.NearGate: return host.AtGate(t,true);
                case QuayCommand.LeftGate: return host.AtGate(t,false);
                case QuayCommand.Open: return host.Open(t);
                case QuayCommand.Retry: return host.Vote(t,QuayExit.Retry);
                case QuayCommand.Home: return host.Vote(t,QuayExit.Home);
                case QuayCommand.Leave: return host.Leave(t);
                default: return false;
            }
        }
    }
}
