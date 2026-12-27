using System.Collections.Generic;

namespace DnfPixel.Input
{
    // 短按锁存在下一次固定 tick 消费前一直保留；暂停、设置或场景切换显式清空。
    public sealed class ActionInputBuffer
    {
        private readonly HashSet<InputActionId> pressed = new HashSet<InputActionId>();

        public void Press(InputActionId action)
        {
            if (action != InputActionId.None) pressed.Add(action);
        }

        public bool IsPressed(InputActionId action) => pressed.Contains(action);

        public int Count => pressed.Count;

        public void Consume(InputActionId action) => pressed.Remove(action);

        public void Clear() => pressed.Clear();
    }
}
