using DnfPixel.Progression;
using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static readonly string[] StoryTabs = { "序 · 南门", "一 · 暮铃山道", "二 · 回声铜矿", "三 · 逆潮裂谷", "四 · 月痕深庭", "终 · 山门" };
        StoryBook storyCurrent;
        GameProfile storySource;
        int storyIndex;
        GUIStyle storyType;
        Texture2D storyPicture;
        string storyImage;

        StoryBook ReadStory()
        {
            var p = game.P;
            if (storySource == p && storyCurrent != null) return storyCurrent;
            var next = new StoryBook(p.claimedRewards, p.world.worldFlags, p.world.landmarkChoice,
                game.TownVisualState.LamplighterRescued, game.Ended);
            int pageIndex = storyCurrent == null ? 0 : storyIndex;
            if (storyCurrent != null)
            {
                // Avoid rewinding a reader who merely changed gear or sold an item.
                pageIndex = next.Pages.FindIndex(entry => entry.art == storyCurrent.Pages[storyIndex].art);
                for (int i = 0; i < next.Pages.Count; i++)
                    if (!storyCurrent.Pages.Exists(entry => entry.art == next.Pages[i].art)) pageIndex = i;
            }
            storyIndex = Mathf.Max(0, pageIndex);
            storySource = p;
            return storyCurrent = next;
        }

        string StoryLine => game == null ? "" : ReadStory().Line;

        void StoryTurn(int index)
        {
            if (storyIndex == index) return;
            storyIndex = index;
            game.Sound("UiConfirm");
        }

        void DrawStory(Rect area)
        {
            var book = ReadStory();
            if (storyType == null) storyType = Style(20, Ivory);
            Panel(5, 5, 202, 439);
            Label(21, 11, 180, "暮铃镇志", title, 44);
            for (int i = 0; i < StoryTabs.Length; i++)
            {
                int y = 62 + 55 * i;
                if (book.First[i] < 0) Label(37, y, 160, "未到此地", small, 50);
                else if (Button(14, y, 184, StoryTabs[i], book.Pages[storyIndex].chapter == i)) StoryTurn(book.First[i]);
            }
            Label(22, 397, 176, "归灯   " + book.Lamps + " / 4", small, 36);
            Panel(217, 5, 678, 439);
            int last = book.Pages.Count - 1;
            if (storyIndex > 0 && Button(236, 379, 131, "上一页")) StoryTurn(storyIndex - 1);
            if (storyIndex < last && Button(744, 379, 131, "下一页")) StoryTurn(storyIndex + 1);
            else if (storyIndex == last && game.Ended && Button(744, 379, 131, "南门交班", true))
            { OpenHomecoming(false); return; }
            if (Button(398, 379, 148, "翻至卷末")) StoryTurn(last);
            if (Button(562, 379, 151, "回到卷首")) StoryTurn(0);

            var entry = book.Pages[storyIndex];
            DrawStoryArt(entry.art, new Rect(236, 20, 640, 176));
            Label(236, 203, 440, entry.title, title, 46);
            Label(690, 208, 184, "已记   " + (storyIndex + 1) + " / " + book.Pages.Count, small, 40);
            Label(236, 252, 640, entry.text, storyType, 112);
        }

        void DrawStoryArt(string art, Rect destination)
        {
            if (storyImage != art)
            {
                storyImage = art;
                storyPicture = Resources.Load<Texture2D>("P4/story/" + art);
                if (storyPicture) storyPicture.filterMode = FilterMode.Point;
            }
            if (storyPicture) GUI.DrawTexture(destination, storyPicture);
        }
    }
}
