// Offline IMGUI call capture. The unmodified production assembly compiles against Unity;
// check.py also inserts the same ForgeTile method here to exercise it without a Player.
internal sealed class IconProbe
{
    const string Items = "P4/forge/items", Staves = "P4/forge/staves";
    sealed class Texture2D
    {
        public int width, height;
        public static implicit operator bool(Texture2D texture) => texture != null;
    }
    readonly struct Rect
    {
        public readonly float x, y, w, h;
        public Rect(float x, float y, float w, float h) { this.x=x; this.y=y; this.w=w; this.h=h; }
    }
    static class Resources
    {
        public static readonly Texture2D items = new Texture2D {width=192,height=96};
        public static Texture2D keys;
        public static int keyLoads, itemLoads;
        public static T Load<T>(string path) where T:class
        {
            if (path == Items) { itemLoads++; return items as T; }
            if (path == Staves) { keyLoads++; return keys as T; }
            throw new Exception(path);
        }
    }
    static class GUI
    {
        public static int count;
        public static Texture2D image;
        public static Rect box, uv;
        public static void DrawTextureWithTexCoords(Rect rect, Texture2D texture, Rect texCoords)
        {
            count++; image=texture; box=rect; uv=texCoords;
        }
    }

    // INSERT_FORTILE

    static void Need(bool ok, string context)
    {
        if (!ok) throw new Exception("J57: " + context);
    }
    void Draw(string id, int size, Texture2D image, int i=0)
    {
        GUI.count=0;
        ForgeTile(id, 35, 67, size);
        if (!image) { Need(GUI.count==0, "unexpected draw " + id); return; }
        Need(GUI.count==1 && GUI.image==image && GUI.box.Equals(new Rect(35,67,size,size)), id);
        var r = GUI.uv;
        Need(r.w*image.width==24 && r.h*image.height==24 &&
             r.x*image.width==i*24%image.width && (1-r.y-r.h)*image.height==i*24/image.width*24,
             "incorrect cell " + id);
    }

    static readonly IconProbe shared = new IconProbe();
    internal static void Check(string job, ForgeBook book, CombatConfig config, string[] staff)
    {
        bool mage = job=="summoner";
        if (Resources.keys==null) Resources.keys=new Texture2D {width=96,height=24};
        Need(book.Rows.Length==20 && config.items.Length==31, "catalog");
        foreach (var item in config.items.Reverse())
        {
            bool useStaff = mage && item.slot=="weapon";
            int i = useStaff ? Array.IndexOf(staff, item.id) : ItemIcons.Tile(item.id);
            Need(i>=0 && (!useStaff || ItemIcons.Tile(item.id)<0), item.id);
            foreach (int size in new[]{24,25,30,32,42,48,72,96})
                shared.Draw(item.id, size, useStaff ? Resources.keys : Resources.items, i);
        }
        Console.WriteLine($"J57 {job}: 31 items x 8 sizes incl. 20 forge entries");
        if (!mage) return;
        Need(Resources.itemLoads==1 && Resources.keyLoads==1, "cache on character switch");
        foreach (var row in book.Rows.Where(r=>r.Def.slot=="weapon" && r.Recipe!=null))
            Need(row.Recipe.outputItem==row.Def.id && ItemIcons.Tile(row.Recipe.id)>=0,
                 "recipe mistaken for output: " + row.Recipe.id);
        foreach (var id in new[]{null,"","none","missing_staff","WORN_STAFF","worn_staff "})
            shared.Draw(id,32,null);

        foreach (var bad in new[]{null, new Texture2D {width=192,height=96},
            new Texture2D {width=96,height=48}, new Texture2D {width=72,height=24}})
        {
            Resources.keys=bad;
            int loads=Resources.keyLoads, baseLoads=Resources.itemLoads;
            var fresh=new IconProbe();
            foreach (string id in staff) fresh.Draw(id,32,null);
            Need(Resources.keyLoads==loads+1 && Resources.itemLoads==baseLoads, "bad staff fallback");
            fresh.Draw("worn_sword",32,Resources.items);
            foreach (string id in staff) fresh.Draw(id,96,null);
        }
        Console.WriteLine("J57 no draw: 6 unknown/empty IDs + 4 invalid sheets x 4 keys before and after sword");
    }
}
