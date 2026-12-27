// Compiled only in a scratch directory with the real J34 Campaign and selected UI handlers.
using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Text.Json;
using DnfPixel.Progression;
using DnfPixel.Combat;
using DnfPixel.Input;
using UnityEngine;

namespace DnfPixel.Input
{
    static class UnityKeyboardAdapter
    {
        internal static bool IsDown(InputKey _) => false;
        internal static bool IsHeld(InputKey _) => false;
    }
}
namespace UnityEngine
{
    partial class Texture2D { internal string name; }
    static partial class GUI
    {
        internal static void BeginGroup(Rect r) { }
        internal static void EndGroup() { }
        internal static void FocusControl(string _) { }
        internal static void Label(Rect r,string text) => throw new Exception(text);
    }
}
namespace DnfPixel.Adventure
{
    // No network or transitions: these are disabled for this single-user exercise.
    internal sealed partial class WorldDriver
    {
        internal class Solo
        {
            internal bool MayWalk => false;
            internal void Decide(int gate,bool yes) => throw new Exception();
            internal void Track() => throw new Exception();
        }
        internal Solo Party => null;
    }
    public sealed partial class M4Game
    {
        string DataFolder = Path.GetFullPath("CampaignProfile");
        string rosterTarget, rosterNote, rosterHeading, title, small, body;
        CharacterRoster roster;
        ProfileRecovery recovery;
        Campaign game;
        WorldDriver world;
        CampaignControls controls;
        TownCanvas canvas = new TownCanvas();
        CombatConfig config;
        int page, tab;
        bool openingExpedition, HasExpedition;
        string StoryLine, BountyTitle;
        void OpenJournal() => throw new Exception();
        void StopExpedition() => throw new Exception();
        void CloseLobby() => throw new Exception();
        void OpenLobbySettings() => throw new Exception();
        void CancelRosterForm() { }
        void Fence() { world.Freeze(); controls.Flush(); }
        InputKey AtlasShortcut(InputKey k) => k;
        void DrawEchoHunt() => throw new Exception();
        void DrawGuide(Rect r) { }
        void DrawRoster(Rect r) => throw new Exception();
        void DrawResidents(Rect r) => throw new Exception();
        void DrawCodex(Rect r) => throw new Exception();
        void DrawBounty(Rect r) => throw new Exception();
        void DrawForge(Rect r) => throw new Exception();
        void DrawStory(Rect r) => throw new Exception();
        void DrawSaves(Rect r) => throw new Exception();
        void DrawSword(Rect r) => throw new Exception();
        void DrawSummon(Rect r) => throw new Exception();
        void DrawLobby(Rect r) => throw new Exception();
        void OutfitBook() => throw new Exception();
        void ForgeTile(string item,int x,int y,int size) { }
        void Panel(int x,int y,int width,int height) { }
        readonly List<string> labels = new();
        void Label(int x,int y,int w,string text,string style=null,int h=42) => labels.Add(text);
        string click;
        bool Button(int x,int y,int w,string text,bool selected=false)
        {
            if (text == "动作检查") throw new Exception("lab leaked into player");
            if (GUI.enabled && click == text.Trim()) { click = null; return true; }
            return false;
        }
        static void Check(bool ok,string why) { if (!ok) throw new Exception(why); }
        static void Clear()
        {
            GUI.calls.Clear(); GUI.draws.Clear(); ++Time.frameCount;
        }
        static bool Dyed => GUI.draws.Any(t => t.pixels != null);
        void Frame(string action=null)
        {
            Clear(); labels.Clear(); click=action;
            if (atlas != AtlasPage.Closed) DrawAtlas();
            else if (action == "冒险册" || action == "试衣镜") HudEntry();
            else if (tab == 1) GearOverview();
            else canvas.PaintWalker(world,default);
            Check(click == null,"action not handled: " + click + " / " + wardrobeNotice);
        }
        void Press(string action) { Frame(action); Frame(); }
        void EquipMenu()
        {
            world.Shortcut(1); SyncPanel(); Frame(); Check(tab==1,"gear page");
        }
        void Bind()
        {
            string path = RosterSavePath();
            game = new Campaign(config, path, roster.Get(RosterId).ClassId);
            var keys = new InputRouter(new InputSettingsStore(Path.Combine(DataFolder,"input.json")));
            controls = new CampaignControls(game,keys);
            byte[] Map(string id) => File.ReadAllBytes(Path.Combine(Resources.dir,"TownV02",id+".bytes"));
            world = controls.OpenWorld(Map("broken"),Map("repaired"));
            tab = page = gearIndex = 0;
            InitWardrobe(); canvas.Appearance = () => Appearance;
        }
        static void Main(string[] args)
        {
            Resources.dir=Path.Combine(args[0],"Resources");
            var m = new M4Game();
            m.config = JsonSerializer.Deserialize<CombatConfig>(File.ReadAllBytes(Path.Combine(args[0],"Data","Campaign.json")),
                new JsonSerializerOptions { IncludeFields = true });
            Directory.CreateDirectory(m.DataFolder);
            m.Bind();
            m.Run();
        }
        void Run()
        {
            Actor(true);
            roster.CreateCampaign("合成星钥", "summoner", config);
            Bind(); Actor(false);
            roster.CreateCampaign("另席", "swordsman", config);
            Bind(); Frame();
            Check(Dyed && WornLook.Tone==0 && Appearance.Hand.Visual=="worn_sword", "local pack / fresh tone");
            roster.Select(CharacterRoster.Original); Bind(); Frame();
            Check(Dyed && WornLook.Tone==4 && Appearance.Hand.Visual=="watchman_blade", "original seat");
            Console.WriteLine("PASS separate tones on two swordsmen, career-level local pack, real roster reload");
            Faults();
            ReleaseSkinMods();
            Check(Texture2D.live==0 && Sprite.live==0, "live assets");
            Console.WriteLine("PASS shutdown, no live created texture or sprite");
        }

        string ProfileStamp()
        {
            string path = RosterSavePath();
            string FileStamp(string name) => File.Exists(name) ? Convert.ToBase64String(File.ReadAllBytes(name)) : "-";
            return FileStamp(path) + "/" + FileStamp(path+".bak");
        }
        string Settings => Path.Combine(LocalClothesRoot,"settings","skins.json");
        void Capture(string name)
        {
            string key = game.P.classId+"-"+name;
            using var stream = File.CreateText(key+".tsv");
            int n=0;
            foreach (var (tex,rect,uv) in GUI.calls)
            {
                string path = tex.name;
                if (tex.pixels!=null)
                {
                    path=key+"-"+(++n)+".rgba";
                    File.WriteAllBytes(path,tex.pixels);
                }
                stream.WriteLine(string.Join("\t",path,tex.width,tex.height,(int)rect.x-80,(int)rect.y-61,
                    (int)rect.width,(int)rect.height,(int)Math.Round(uv.x*tex.width),(int)Math.Round(uv.y*tex.height)));
            }
        }
        void Actor(bool blade)
        {
            string actor = game.P.classId;
            string starter = blade ? "worn_sword" : "worn_staff", upgrade = blade ? "watchman_blade" : "watchman_staff";
            string pack = blade ? "ember-maple" : "lilac-orbit";
            int tone = blade ? 4 : 2;
            Check(game.Service.TryCommitAtomic(p => {
                p.inventory.Add(new ItemInstance { instanceId="item_"+(++p.itemSequence).ToString("D4"), itemId=upgrade });
                return null;
            },out string error), error);
            var original = Appearance.Hand;
            string before = ProfileStamp();
            EquipMenu();
            Check(!Dyed && original.Visual==starter && labels.Contains(game.Service.Catalog.Item(upgrade).name), "vanilla candidate");
            Press("试衣镜");
            Check(atlas==AtlasPage.Wardrobe && previewReady && !Dyed && !File.Exists(RosterSavePath()+".wardrobe"),"gear to mirror");
            Capture("plain");
            Press("皮肤 Mod"); Press("▶");
            Check(Dyed && draftMod.Pack.Id==pack && Appearance.Mod==null && original.Equals(Appearance.Hand),"draft");
            Press("向左转"); Check(mirror.View==4,"rotate previous"); Press("向右转");
            Press("取消试穿"); Check(!Dyed && Texture2D.live==0,"cancel");
            Press("▶"); Press("返回街上"); Check(!Dyed && mirror==null && draftMod==null,"close");
            Press("冒险册"); Press("衣橱"); Press("皮肤 Mod"); Press("▶"); Press("确认穿戴");
            Check(Dyed && Appearance.Mod.Pack.Id==pack && File.Exists(Settings),"enabled");
            Capture("dressed");
            string setting = File.ReadAllText(Settings);
            Press("皮肤颜色");
            for (int i=0; i<6; ++i)
            {
                Press(WardrobeLook.Names[i]);
                for (int k=0; k<5; ++k)
                {
                    Check(mirror.View==k && Dyed && previewReady && wardrobeDraft.Tone==i &&
                          WornLook.Tone==0 && original.Equals(Appearance.Hand), "turn or tone changed equipment");
                    Press("向右转");
                }
            }
            Press(WardrobeLook.Names[tone]); Press("确认穿戴");
            Check(WornLook.Tone==tone && File.ReadAllText(Settings)==setting && ProfileStamp()==before,"tone isolation");
            Capture("tone");
            Press("返回街上"); Check(Dyed,"street dye");
            Console.WriteLine($"PASS {actor} equipment + atlas entry, preview, cancel, close, 5x6 views, separate color");

            EquipMenu();
            Check(GUI.calls.Any(c=>c.t.pixels!=null && c.r.x<875) && GUI.calls.Any(c=>c.t.pixels!=null && c.r.x>875)
                && original.Equals(Appearance.Hand) && ProfileStamp()==before,"candidate touched live weapon");
            Press("装备候选");
            var equipped = Appearance.Hand;
            Check(equipped.Visual==upgrade && equipped.Instance!=original.Instance && Dyed,"equip");
            Press(game.P.presets[1].name); Check(Appearance.Hand.Visual==starter && Appearance.Hand.Instance==original.Instance && Dyed,"preset B");
            Press(game.P.presets[0].name); Check(equipped.Equals(Appearance.Hand),"preset A");
            Press("卸下当前"); Press("试衣镜");
            Check(Appearance.Hand.State=="empty" && previewReady && Dyed && labels.Any(s=>s?.Contains("空手")==true), "unarmed mirror");
            Capture("empty");
            Press("返回街上"); EquipMenu(); Press("装备候选");
            Check(equipped.Equals(Appearance.Hand),"reequip");
            Press("试衣镜");
            Check(labels.Any(s=>s?.Contains(game.Service.Catalog.Item(upgrade).name)==true) && Dyed,"equipped label");
            Capture("equipped");
            Press("返回街上");
            Bind(); Frame();
            Check(Dyed && WornLook.Tone==tone && equipped.Equals(Appearance.Hand),"reload");
            CheckPose(blade, equipped);
            Check(File.ReadAllText(Settings)==setting,"equipment changed settings");
            Console.WriteLine($"PASS {actor} actual GearOverview {starter} > {upgrade} > B > A > empty > {upgrade}; reload {equipped.Instance}");
        }
        void CheckPose(bool blade, HandProjection.Look equipped)
        {
            game.Trail.Begin(); OpenFittingRoom(); Check(ModLocked && atlas==AtlasPage.Closed,"trail lock"); game.Trail.End();
            game.Selected = game.Options.FindIndex(o => o.name.StartsWith("C1-01"));
            Check(game.Selected>=0,"missing first room"); game.Confirm(); world.Sync();
            Check(game.InRoom && ModLocked && game.Battle!=null,"battle lock: "+game.Message);
            OpenFittingRoom(); TryMod(null);
            Check(atlas==AtlasPage.Closed && draftMod==wornMod && equipped.Equals(Appearance.Hand),"room appearance");
            var book = new WornBook();
            string clip = blade ? "X" : "action";
            Check(book.Prepare(Appearance,clip,99999,1) && book.Status==WornBook.Result.Standing && book.Id[WornBook.Weapon]>0,"missing frame fallback");
            var fallback = new GameObject("hero").AddComponent<SpriteRenderer>();
            using (var sprites = new LayeredHeroSprites(fallback.transform,fallback))
            {
                int n=0,hits=0;
                var intervals = blade ? new[]{("X",35),("town",316),("A",25),("S",29),("j14",63)} :
                    new[]{("motion",32),("bridge",64),("action",376),("stride",2048)};
                foreach (var (id,length) in intervals)
                for (int i=0; i<length; ++i)
                {
                    Clear(); int face = i%2==0 ? 1 : -1;
                    Check(book.Paint(default,Appearance,id,i,face) && sprites.Draw(Appearance,id,i,face),"pose");
                    var tiles = SpriteRenderer.list.Where(s=>s.enabled && s.sprite && s.sprite.source.pixels!=null).OrderBy(s=>s.sortingOrder);
                    Check(tiles.Select(s=>s.sprite.source).SequenceEqual(GUI.draws.Where(t=>t.pixels!=null)) &&
                        tiles.All(s=>s.sortingOrder%2==1 && s.flipX==(blade && face<0)) && !wornMod.Failed && Texture2D.live<=64, "layer mismatch");
                    ++n; if (Dyed) ++hits;
                }
                Check(hits>0,"no cloth"); sprites.Conceal();
                Check(!SpriteRenderer.list.Any(s=>s.enabled && s.sprite),"transit");
                Console.WriteLine($"PASS {equipped.Class} C1-01 locked, equipped idle fallback; {hits}/{n} cloth, GUI and Sprite agree");
            }
            game.Leave(); world.Sync(); Frame();
            Check(!game.InRoom && !ModLocked && Dyed && equipped.Equals(Appearance.Hand),"return to town");
        }
        void Faults()
        {
            Press("冒险册"); Press("衣橱"); Press("皮肤 Mod");
            string before = ProfileStamp(), settings = File.ReadAllText(Settings);
            var hand = Appearance.Hand;
            Press("试穿原装");
            using (File.Open(Settings+".writer", FileMode.CreateNew, FileAccess.Write, FileShare.None))
                Press("确认卸下");
            File.Delete(Settings+".writer");
            Check(Dyed && File.ReadAllText(Settings)==settings && draftMod==wornMod,"failed write rollback");
            string file = Path.Combine(skinMods.ModsPath,"ember-maple","back-217.png");
            byte[] good = File.ReadAllBytes(file);
            File.Delete(file); Press("刷新列表");
            Check(!Dyed && wornMod==null && skinMods.Issues.Any(x=>x.Contains("ember-maple")),"missing patch");
            File.WriteAllBytes(file,good[..28]); Press("刷新列表");
            Check(!Dyed && wornMod==null && skinMods.Selected("summoner")!=null,"bad png");
            File.WriteAllBytes(file,good); Press("刷新列表"); Check(Dyed,"restored");
            // A body can be ready before discovering a bad sleeve. Detect partial-frame draws.
            var book = new WornBook();
            Check(book.Prepare(Appearance,"idle",0,1),"idle");
            var cell = book.Source.cells[book.Id[4]-1];
            cell.w++;
            Clear(); book.PaintPose(default,false,wornMod);
            Check(wornMod.Failed && !Dyed && GUI.calls.Count>0,"partial invalid overlay");
            Press("刷新列表"); Check(Dyed,"reload failed view");
            Console.WriteLine("PASS late sleeve damage rejects the entire overlay before drawing");
            Press("试穿原装"); Press("确认卸下"); Press("返回街上"); Bind(); Frame();
            Check(!Dyed && wornMod==null && WornLook.Tone==4 && hand.Equals(Appearance.Hand) &&
                  skinMods.Selected("summoner")!=null && ProfileStamp()==before,"uninstall isolation");
            Console.WriteLine("PASS write conflict, missing frame, corrupt PNG, repair, disable/reload; unchanged profile and backup");
        }
    }
}
