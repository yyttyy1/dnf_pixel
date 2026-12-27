using DnfPixel.LanternWalk;

namespace DnfPixel.Adventure
{
    internal static class LanternVoices
    {
        internal static void Stop(CampaignMixer mixer)
        {
            foreach (var voice in mixer.Voices)
                if (voice != null && voice.Id.StartsWith("Lantern",System.StringComparison.Ordinal))
                    mixer.Stop(voice.Id);
        }
    }

    public sealed partial class M4Game
    {
        readonly LanternCues lanternCues = new LanternCues();

        partial void LanternSound(LanternRoute route, LanternDuel duel, LanternBeat beat)
        {
            var cue = lanternCues.Observe(route,duel,beat);
            if (cue.id != null) sounds?.Queue(cue.id,cue.ms);
        }

        void LeaveLantern(LanternRoute route)
        {
            if (lanternCues.Leave(route)) sounds?.Queue(LanternCues.Stop,0);
        }
    }
}
