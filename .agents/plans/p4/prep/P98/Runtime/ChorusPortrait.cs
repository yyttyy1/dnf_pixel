using UnityEngine;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        Texture2D hartPage, petPage;
        bool readChorusArt;

        void Portrait(int pet, int x, int y)
        {
            if (!readChorusArt)
            {
                hartPage = Resources.Load<Texture2D>("P4/p97/hart");
                petPage = Resources.Load<Texture2D>("P4/p97/chorus");
                readChorusArt = true;
            }
            var texture = pet < 0 ? hartPage : petPage;
            if (!texture || texture.width != 512 || texture.height != 192) return;
            GUI.DrawTextureWithTexCoords(new Rect(x,y,64,64),texture,
                new Rect(pet < 0 ? 0 : 3/8f, (pet < 0 ? 2 : 2-pet)/3f, 1/8f, 1/3f));
        }
    }
}
