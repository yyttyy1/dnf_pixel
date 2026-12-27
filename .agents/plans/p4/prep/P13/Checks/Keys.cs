using System;
using System.Collections.Generic;
using System.IO;
using DnfPixel.Adventure;
using DnfPixel.Expedition;
using static DnfPixel.Input.InputActionId;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Input
{
    // Substitute only the hardware sampler. Each seat has an independent keyboard and InputRouter.
    internal sealed class UnityKeyboardAdapter
    {
        readonly InputRouter router;
        readonly HashSet<InputKey> previous = new(), held = new();
        static UnityKeyboardAdapter active;
        internal UnityKeyboardAdapter(int i) => router = new InputRouter(new InputSettingsStore(Path.GetFullPath($"keys-{i}.json")));
        internal static bool IsDown(InputKey key) => IsHeld(key) && !active.previous.Contains(key);
        internal static bool IsHeld(InputKey key) => active.held.Contains(key);
        internal static InputKey FromKeyCode(object unused) => throw new NotSupportedException();

        internal RaidPress Sample(RaidPress desired)
        {
            active = this;
            previous.Clear(); previous.UnionWith(held); held.Clear();
            var c=desired.Combat;
            if (c.Horizontal!=0) held.Add(c.Horizontal>0 ? RightArrow : LeftArrow);
            if (c.Depth!=0) held.Add(c.Depth>0 ? DownArrow : UpArrow);
            if (c.BasicAttack) held.Add(X);
            if (c.Chase) held.Add(A);
            if (c.Break) held.Add(S);
            if (c.Guard) held.Add(D);
            if (c.Jump) held.Add(C);
            if (c.Ward || desired.InteractHeld) held.Add(Z);
            router.Poll();
            var input = SummonControls.Read(router.Axis(MoveLeft,MoveRight),router.Axis(MoveUp,MoveDown),
                router.IsPressed,router.IsHeld,false);
            router.ClearUnconsumed();
            return new RaidPress(input, router.IsHeld(Interact));
        }
    }
}
