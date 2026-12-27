using UnityEngine;

namespace DnfPixel.Adventure
{
    internal static class ResidentStreet
    {
        static readonly Texture2D[] Figures = new Texture2D[ResidentStories.People.Length];
        static readonly Texture2D[] Faces = new Texture2D[ResidentStories.People.Length];

        internal static Texture2D Art(int index, bool face)
        {
            var textures = face ? Faces : Figures;
            if (textures[index]) return textures[index];
            string resource = "P4/portraits/" + ResidentStories.People[index].id + (face ? "_face" : "");
            var image = Resources.Load<Texture2D>(resource);
            if (image) { image.filterMode = FilterMode.Point; image.wrapMode = TextureWrapMode.Clamp; }
            return textures[index] = image;
        }

        // The canvas magnifies each town pixel twice. Portraits use a (32,58) ground anchor.
        internal static Rect Footprint(TownWalkV02.Window f, int i)
        {
            var p = ResidentStories.People[i];
            return new Rect((p.x - f.X - 32) * 2, (p.y - f.Y - 58) * 2, 128, 128);
        }

        internal static void Draw(WorldDriver world, bool foreground)
        {
            var f = world.Nav.Lens;
            var color = GUI.color;
            for (int i = 0; i < Figures.Length; i++)
            {
                if ((ResidentStories.People[i].y > f.Y + f.FootY) != foreground) continue;
                var rect = Footprint(f, i);
                if (rect.xMax <= 0 || rect.x >= 1280 || rect.yMax <= 0 || rect.y >= 720) continue;
                var image = Art(i, false);
                if (!image) continue;
                GUI.color = new Color32(55, 35, 37, 82);
                GUI.DrawTexture(new Rect(rect.x + 44, rect.y + 111, 40, 8), Texture2D.whiteTexture);
                GUI.DrawTexture(new Rect(rect.x + 38, rect.y + 113, 52, 4), Texture2D.whiteTexture);
                GUI.color = Color.white;
                int frame = ((int)(Time.unscaledTimeAsDouble * 4) + i) % 4;
                GUI.DrawTextureWithTexCoords(rect, image, new Rect(frame * .25f, 0, .25f, 1));
            }
            GUI.color = color;
        }
    }

    public sealed partial class M4Game
    {
        int residentIndex = 5;
        bool residentAnswer;
        readonly ResidentThread[] residentThreads = new ResidentThread[ResidentStories.People.Length];

        void VisitResident(int index)
        {
            residentIndex = index;
            residentAnswer = false;
            game.Sound("UiConfirm");
        }

        // Called only on the free-roam HUD, after all controls. Never steals a site interaction.
        bool ResidentClick()
        {
            if (!game.Walking || world.Panel != 0 || controls.Paused) return false;
            var f = world.Nav.Lens;
            float top = f.FootY > 286 ? 178 : 84;
            float bottom = f.FootY > 286 ? 720 : 621;
            for (int i = 0; i < ResidentStories.People.Length; ++i)
            {
                var rect = ResidentStreet.Footprint(f, i);
                if (rect.xMax <= 0 || rect.x >= 1280 || rect.yMax <= top || rect.y >= bottom) continue;
                float y = Mathf.Max(top, rect.y + 18);
                float h = Mathf.Min(bottom, rect.y + 116) - y;
                if (h < 24) continue;
                var hit = new Rect(rect.x + 20, y, 88, h);
                bool hover = hit.Contains(Event.current.mousePosition);
                float x = Mathf.Clamp(rect.center.x - 51, 2, 1176);
                if (y - 36 >= top)
                {
                    Panel(x, y - 36, 102, 32);
                    string text = hover ? "交谈" : ResidentStories.People[i].name;
                    Label((int)x + 51 - text.Length * 10, (int)y - 36, 94, text, small, 32);
                    hit.yMin = y - 36;
                }
                if (GUI.Button(hit, GUIContent.none, GUIStyle.none))
                {
                    VisitResident(i);
                    return true;
                }
            }
            return false;
        }

        bool ResidentOffered(int i)
        {
            if (i == 2) return game.CanRevisitTower;
            string prefix = i switch { 0 => "C2-H1 ", 1 => "C3-H1 ", 3 => "C4-H1 ", 4 => "捷径 · 修复", _ => null };
            if (prefix == null) return false;
            foreach (var option in game.Options)
                if (option.name.StartsWith(prefix, System.StringComparison.Ordinal)) return true;
            return false;
        }

        void DrawResidents(Rect area)
        {
            var profile = game.P;
            var rewards = profile.claimedRewards;
            int chapter = ResidentStories.Chapter(rewards, game.Ended);
            Panel(6, 5, 224, 438);
            Label(20, 10, 204, "街坊  /  " + ResidentStories.Chapters[chapter], body);
            for (int i = 0; i < residentThreads.Length; i++)
            {
                var thread = residentThreads[i] = ResidentStories.Thread(i, rewards, profile.world.landmarkChoice,
                    game.Ended, world.Visual.LamplighterRescued, ResidentOffered(i));
                string caption = ResidentStories.People[i].name + "  ·  " + ResidentStories.States[(int)thread.Stage];
                if (Button(16, 61 + i * 62, 204, caption, residentIndex == i)) VisitResident(i);
            }

            int index = residentIndex;
            var npc = ResidentStories.People[index];
            var story = residentThreads[index];
            Panel(242, 5, 652, 438);
            var face = ResidentStreet.Art(index, true);
            if (face) GUI.DrawTexture(new Rect(258, 22, 144, 144), face, ScaleMode.ScaleToFit);
            Label(417, 20, 446, npc.name + "  ·  " + npc.role, title);
            Label(417, 69, 446, npc.place, small, 30);
            Label(417, 98, 455, ResidentStories.Greetings[index, chapter], body, 74);
            Label(266, 182, 602, story.Title, title);
            Label(266, 228, 602, residentAnswer ? story.Reply : story.News, body, 84);
            if (Button(266, 328, 358, residentAnswer ? "再听一次" : story.Question, true))
            {
                residentAnswer = !residentAnswer;
                game.Sound("UiConfirm");
            }
            if (Button(636, 328, 232, "拜访下一位")) VisitResident((index + 1) % residentThreads.Length);
            Label(266, 389, 608, "镇里可点击居民交谈。完成沿途事件后，回来听听新消息。", small, 37);
        }
    }
}
