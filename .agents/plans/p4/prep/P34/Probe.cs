// Offline projection only. Real store, settings, mirror, wardrobe, pose and sprite code;
// no player process, no frame scheduling or native GPU calls. Not added to Assets.
using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using UnityEngine;
using DnfPixel.Progression;
using Atlas = DnfPixel.Adventure.WardrobeMirror.Atlas;

namespace UnityEngine
{
    class Object
    {
        bool disposed;
        public static implicit operator bool(Object obj) => obj != null && !obj.disposed;
        public static void Destroy(Object o)
        {
            if (o.disposed) throw new Exception("double release");
            if (o is Texture2D tex)
            {
                if (tex.pixels==null) throw new Exception("deleted Resources texture");
                Texture2D.bytes -= tex.pixels.Length;
                --Texture2D.live;
            }
            if (o is Sprite) --Sprite.live;
            o.disposed = true;
        }
    }
    class TextAsset : Object { public byte[] bytes; public string text => System.Text.Encoding.UTF8.GetString(bytes); }
    static class Resources
    {
        internal static string dir;
        internal static int reads;
        internal static bool fail;
        internal static void UnloadAsset(TextAsset a) => Object.Destroy(a);
        internal static T Load<T>(string name) where T : Object
        {
            string file = Path.Combine(dir,name);
            if (typeof(T)==typeof(TextAsset))
            {
                bool cloth = name.StartsWith("P4/cloth-");
                if (cloth) { ++reads; if (fail) return null; }
                return new TextAsset{bytes=File.ReadAllBytes(file+(cloth?".bytes":".json"))} as T;
            }
            using var stream = File.OpenRead(file+".png");
            var header = new byte[24]; stream.ReadExactly(header);
            return new Texture2D(BinaryPrimitives.ReadInt32BigEndian(header.AsSpan(16)),
                BinaryPrimitives.ReadInt32BigEndian(header.AsSpan(20))) as T;
        }
    }
    static class JsonUtility
    {
        static JsonSerializerOptions options = new JsonSerializerOptions { IncludeFields=true };
        internal static T FromJson<T>(string s) => JsonSerializer.Deserialize<T>(s,options);
    }
    enum TextureFormat { RGBA32 } enum TextureWrapMode { Clamp } enum FilterMode { Point } enum SpriteMeshType { FullRect }
    class Texture2D : Object
    {
        internal static readonly Texture2D whiteTexture = new Texture2D(1,1);
        internal static int live,peak,bytes,high;
        internal int width,height;
        internal byte[] pixels;
        internal Texture2D(int w,int h,TextureFormat format=default,bool mip=false){ width=w;height=h; }
        internal FilterMode filterMode; internal TextureWrapMode wrapMode;
        internal void LoadRawTextureData(byte[] data)
        {
            if (width*height*4!=data.Length) throw new Exception("size");
            pixels=data; bytes+=data.Length; high=Math.Max(high,bytes);peak=Math.Max(peak,++live);
        }
        internal void Apply(bool mip,bool release){ if(mip||!release) throw new Exception("readback"); }
    }
    class Sprite : Object
    {
        internal static int live;
        internal Texture2D source;
        internal static Sprite Create(Texture2D t,Rect r,Vector2 origin,int unit,int border,SpriteMeshType mode)
        { ++live;return new Sprite{source=t}; }
    }
    struct Vector2 { internal static Vector2 zero=>default; }
    struct Vector3 { internal Vector3(float x,float y,float z){} }
    struct Color { internal static Color white=>default; }
    struct Color32 { internal Color32(byte r,byte g,byte b,byte a){} public static implicit operator Color(Color32 c)=>default; }
    struct Rect { public float x,y,width,height; public Rect(float a,float b,float w,float h){ x=a;y=b;width=w;height=h; } }
    class Transform : Object { internal Vector3 localPosition; internal void SetParent(Transform t,bool world){} }
    class GameObject : Object
    {
        internal Transform transform=new Transform(); internal int layer;internal bool activeSelf=true;
        internal GameObject(string name){} internal void SetActive(bool v){activeSelf=v;}
        internal T AddComponent<T>() where T : Component,new() => new T{gameObject=this};
    }
    class Component : Object { internal GameObject gameObject;internal Transform transform=>gameObject.transform; }
    class SpriteRenderer : Component
    {
        internal static readonly List<SpriteRenderer> list=new();
        public SpriteRenderer(){list.Add(this);}
        internal bool enabled,flipX; internal int sortingOrder,sortingLayerID;internal Color color;internal Sprite sprite;
    }
    namespace Rendering { class SortingGroup : Component {internal int sortingLayerID,sortingOrder;} }
    static class GUI
    {
        internal static bool enabled=true; internal static Color color;
        internal static List<Texture2D> draws=new();
        internal static void DrawTextureWithTexCoords(Rect rect,Texture2D texture,Rect uv,bool alpha) => draws.Add(texture);
        internal static void DrawTexture(Rect r,Texture2D t){}
    }
    enum EventType { Repaint } class Event { internal static Event current=new(); internal EventType type; }
    static class Time { internal static int frameCount; internal static float unscaledDeltaTime; }
    static class Application { internal static void OpenURL(string u) => throw new Exception("no file manager in probe"); }
}
namespace DnfPixel.Progression
{
    class GameProfile { internal string classId="swordsman"; internal GameProfile Clone()=>new GameProfile{classId=classId}; }
    class ProgressionService { internal GameProfile Profile=new(); internal ProgressionCatalog Catalog=new(); }
    class ProgressionCatalog {} class ItemInstance { internal string instanceId; }
    class CombatBuildFactory { internal static CombatBuildFactory ActivePreset(GameProfile p)=>new(); internal void Set(string k,string v){} }
}
namespace DnfPixel.Adventure
{
    class HandProjection
    {
        internal struct Look { internal string Class,Seat,Visual,Sleeve,State; }
        internal Look Current;
        internal void Register(params string[] args){}
        internal Look Resolve(string seat, GameProfile p, ProgressionCatalog catalog,int bits) => new Look {
            Seat=seat, Class=p.classId, Visual=p.classId=="swordsman"?"worn_sword":"worn_staff", Sleeve=bits==1?"sleeve":"base" };
        internal void Refresh(string id,ProgressionService s,int bits){Current=Resolve(id,s.Profile,s.Catalog,bits);}
    }
    public sealed partial class M4Game
    {
        class State
        {
            internal ProgressionService Service=new(); internal GameProfile P=>Service.Profile;
            internal State Trail=>this; internal bool Active,InRoom,Pending;internal string Message;
        }
        class World { internal int Look; internal void Outfit(int sleeve,Action action=null)=>action?.Invoke(); }
        readonly State game=new(); readonly World world=new(),canvas=new();
        readonly AppearanceSession appearances=new();
        WornAppearance Appearance=>appearances.Read(RosterId,game.Service,WornLook,WornSkinId,game.InRoom||game.Pending,wornMod);
        enum AtlasPage { Wardrobe } void SetAtlas(AtlasPage p){}
        string RosterId="probe",title,body,small;
        string RosterSavePath()=>throw new Exception("profile access");
        void Label(int x,int y,int w,string name,string style,int h=0){} void Panel(int x,int y,int w,int h){}
        string click;
        bool Button(int x,int y,int w,string text,bool selected=false) => GUI.enabled && text==click;
        void Click(string text=null)
        {
            click=text; ++Time.frameCount; GUI.draws.Clear(); DrawWardrobe(default); click=null;
        }
        static void Check(bool ok,string why) {if (!ok) throw new Exception(why);}
        static bool Overlay(Texture2D tex)=>tex.pixels!=null;
        static void Main(string[] args)
        {
            Resources.dir=args[0]; var app=new M4Game(); app.Run(args[1]);
            Console.WriteLine($"PASS no live assets; peak textures including allocation={Texture2D.peak}, RGBA={Texture2D.high}");
        }

        void Run(string root)
        {
            wardrobeSeat=RosterId;
            Click(); Check(Resources.reads==0&&!GUI.draws.Any(Overlay),"vanilla read cloth");
            skinMods=new SkinModStore(root,skinCloth.Validate);
            Check(skinMods.Issues.Count==0,string.Join(" / ",skinMods.Issues));
            var sword=skinMods.ForActor("swordsman").Single();
            var summon=skinMods.ForActor("summoner").Single();
            var first=sword.Patches[0];
            var png=new SkinModPng(File.ReadAllBytes(Path.Combine(root,"Mods","Skins",sword.Id,first.File)),_=>{});
            string Reject(int cell,string basis=null,bool twice=false)
            {
                var patch=new SkinModPatch("idle",first.File,basis??first.Basis,cell,png);
                return skinCloth.Validate(new SkinModPack("test","test",sword.Actor,sword.Colors,
                    twice ? new[]{first,patch} : new[]{patch}));
            }
            Check(Reject(1)!=null&&Reject(11)!=null&&Reject(8000)!=null&&Reject(143)!=null&&
                Reject(5,new string('0',64))!=null&&Reject(6,null,true)!=null,"invalid patch accepted");
            Console.WriteLine("PASS rejected weapon, hand, missing cell, wrong dimensions, stale basis and duplicate family");
            var file=Path.Combine(root,"settings","skins.json");
            Click("皮肤 Mod"); Click("▶"); Click();
            Check(GUI.draws.Any(Overlay) && draftMod.Pack==sword && Appearance.Mod==null && !File.Exists(file),"preview isolation");
            Click("取消试穿"); Check(draftMod==null&&Texture2D.live==0,"cancel");
            Click("◀"); Click(); CloseWardrobe();
            Check(draftMod==null&&Texture2D.live==0&&!File.Exists(file),"close");
            Click("皮肤 Mod"); Click("▶"); Click("确认穿戴");
            Check(wornMod==draftMod&&wornMod.Pack==sword&&File.Exists(file),"confirm");
            Check(new SkinModStore(root,skinCloth.Validate).Selected("swordsman").Id==sword.Id,"persist");
            Click("试穿原装"); Click(); Check(!GUI.draws.Any(Overlay)&&Appearance.Mod.Pack==sword,"remove preview");
            CloseWardrobe(); Check(draftMod==wornMod,"restore on exit");
            Click("皮肤 Mod"); game.InRoom=true;
            var room=Appearance; TryMod(null); WearMod();
            Check(wardrobeDraft.Tone==0&&draftMod==wornMod&&wornMod.Pack==sword&&
                appearances.Read(RosterId,game.Service,new WardrobeLook(1,5),"chestnut",true,null).Mod==room.Mod,"room lock");
            game.InRoom=false; game.Pending=true; TryMod(null); Check(wornMod==draftMod,"pending lock");
            game.Pending=false;game.Active=true;TryMod(null);Check(wornMod==draftMod,"travel lock");game.Active=false;
            Click("试穿原装"); Click("确认卸下"); Check(wornMod==null&&Texture2D.live==0,"uninstall");
            Click("▶"); Click(); var second=new SkinModStore(root,skinCloth.Validate);
            Check(second.TrySelect("summoner",summon.Id,out _),"parallel save");
            Click("确认穿戴"); Check(wornMod==null&&draftMod==null&&Texture2D.live==0,"failed save rollback");
            CloseWardrobe(); skinMods.Reload(); Check(skinMods.Selected("summoner")!=null,"preserve other class");
            Console.WriteLine("PASS UI isolation, cancel, close, confirm, restart, remove, stale write, room/pending/travel lock");
            foreach (var pack in new[]{sword,summon})
            {
                game.P.classId=pack.Actor; CloseWardrobe();
                wornMod=draftMod=new SkinModView(skinCloth,pack);
                bool blade=pack==sword;
                var book=new WornBook();
                for (int view=0;view<5;view++)
                {
                    for (int tone=0;tone<6;tone++)
                    {
                        wardrobeDraft=wardrobeWorn=new WardrobeLook(0,tone); Click();
                        Check(previewReady&&mirror.View==view&&GUI.draws.Any(Overlay),$"{pack.Id} view {view} tone {tone}");
                        if (view==0)
                        {
                            var mirrorImage=GUI.draws.Where(Overlay).ToArray(); GUI.draws.Clear();
                            Check(book.Paint(default,Appearance,"idle",0,1)&&mirrorImage.SequenceEqual(GUI.draws.Where(Overlay)),"mirror vs town");
                        }
                    }
                    Click("向右转");
                }
                var fallback=new GameObject("hero").AddComponent<SpriteRenderer>();
                using (var sprites=new LayeredHeroSprites(fallback.transform,fallback))
                {
                    var intervals=blade?new[]{("X",35),("town",316),("A",25),("S",29),("j14",63)}:
                        new[]{("motion",32),("bridge",64),("action",376),("stride",2048)};
                    foreach (var pair in intervals)
                    {
                        int hits=0;
                        for(int i=0;i<pair.Item2;i++)
                        {
                            var worn=Appearance;
                            int face=i%2==0?1:-1;
                            GUI.draws.Clear(); Check(book.Paint(default,worn,pair.Item1,i,face),"pose fallback");
                            Check(sprites.Draw(worn,pair.Item1,i,face),"sprite compose");
                            var overlays=SpriteRenderer.list.Where(s=>s.enabled&&s.sprite&&Overlay(s.sprite.source)).OrderBy(s=>s.sortingOrder).ToArray();
                            Check(overlays.Select(x=>x.sprite.source).SequenceEqual(GUI.draws.Where(Overlay)),"sprite/GUI mismatch");
                            Check(overlays.All(s=>s.flipX==(face<0&&blade)&&s.sortingOrder%2==1),"flip/order");
                            if (overlays.Length>0) hits++;
                            Check(!wornMod.Failed&&Texture2D.live<=64,"cache bound");
                        }
                        Console.WriteLine($"{pack.Id} {pair.Item1} overlay frames {hits}/{pair.Item2}");
                        Check(hits>0,"no fabric");
                    }
                    sprites.Conceal();
                    Check(!SpriteRenderer.list.Any(s=>s.enabled&&s.sprite),"transit");
                }
                ReleaseSkinMods();
                Check(Texture2D.live==0&&Sprite.live==0,"asset leak");
            }
            var atlas=Atlas.Load("P4/j56/swordsman/","swordsman");
            using(var view=new SkinModView(skinCloth,sword))
            {
                foreach (int layer in new[]{0,3,5,6,7,8,9}) Check(view.Get(atlas,layer,5)==null,"foreign layer");
                var tile=view.Get(atlas,1,5);
                Check(tile!=null&&tile==view.Get(atlas,1,10),"tone family reuse");
                File.WriteAllBytes(Path.Combine(root,"tile.rgba"),tile.Texture.pixels);
            }
            skinCloth.Release(); Resources.fail=true;
            using(var view=new SkinModView(skinCloth,summon))
            {
                var summoner=Atlas.Load("P4/j56/summoner/","summoner");
                Check(view.Get(summoner,1,5)==null&&view.Failed,"missing asset fallback");
            }
            Resources.fail=false;
            Check(Texture2D.live==0&&Sprite.live==0,"shutdown");
        }
    }
}
