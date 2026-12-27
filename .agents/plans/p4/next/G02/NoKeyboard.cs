// These offline replays must never poll a real keyboard or invoke Unity.
namespace DnfPixel.Input
{
    internal static class UnityKeyboardAdapter
    {
        internal static bool IsDown(InputKey key) => throw new System.NotSupportedException();
        internal static bool IsHeld(InputKey key) => throw new System.NotSupportedException();
    }
}
