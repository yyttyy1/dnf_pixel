using System;
using System.Linq;
using UnityEngine;
using static DnfPixel.Input.InputActionId;

namespace DnfPixel.Input
{
    internal static class MenuKeys
    {
        static readonly InputActionId[] actions={Pause,Interact,MoveUp,MoveDown,MoveLeft,MoveRight};
        static readonly InputKey[] fallback={InputKey.Escape,InputKey.Enter,InputKey.UpArrow,InputKey.DownArrow,InputKey.LeftArrow,InputKey.RightArrow};
        internal static bool Rescue(InputRouter keys)
        {
            foreach (var a in actions) if (keys.Profile.GetKey(a)==InputKey.None) return true;
            return false;
        }
        internal static bool Held()
        {
            if (UnityEngine.Input.GetMouseButton(0)) return true;
            foreach (var key in InputKeyCatalog.All) if (UnityKeyboardAdapter.IsHeld(key)) return true;
            return false;
        }
        internal static InputActionId Read(InputRouter keys)
        {
            if (Rescue(keys))
            {
                for (int i=0;i<actions.Length;i++) if (UnityKeyboardAdapter.IsDown(fallback[i])) return actions[i];
                return None;
            }
            keys.Poll();
            try
            {
                foreach (var action in actions) if (keys.IsPressed(action)) return action;
                return keys.IsPressed(Mute)?Mute:None;
            }
            finally { keys.ClearUnconsumed(); }
        }
    }

    public sealed partial class KeyBindingOverlay
    {
        readonly InputActionDefinition[] rows=InputActionCatalog.All.Where(x=>x.Listed).ToArray();
        int selection,choice;
        bool releaseKey;
        internal void LostFocus()
        {
            if (IsOpen) { CancelCapture("已暂停按键录入"); releaseKey=true; }
        }
        internal void Navigate()
        {
            if (!IsOpen) return;
            if (releaseKey) { releaseKey=MenuKeys.Held(); return; }
            if (captureAction!=None) return; // IMGUI owns raw key capture only.
            var key=MenuKeys.Read(Router);
            int d=key==MoveDown || key==MoveRight ? 1:key==MoveUp || key==MoveLeft ? -1:0;
            if (conflictAction!=None)
            {
                if (key==Pause || UnityKeyboardAdapter.IsDown(InputKey.Escape)) CancelCapture("已取消改键");
                else if (key==Interact)
                {
                    if (choice==2) CancelCapture("已取消改键");
                    else ResolveConflict(choice==0?BindingConflictResolution.Swap:BindingConflictResolution.Overwrite);
                }
                else choice=(choice+d+3)%3;
                return;
            }
            if (key==Pause) CloseSettings();
            else if (key==Interact)
            {
                if (selection<rows.Length) BeginCapture(rows[selection].Id);
                else if (selection==rows.Length) { Router.RestoreDefaults(); message=Router.StatusMessage; }
                else CloseSettings();
            }
            else selection=(selection+d+rows.Length+2)%(rows.Length+2);
        }
        string Mark(int index,string text) => selection==index ? "› "+text : text;
    }
}
