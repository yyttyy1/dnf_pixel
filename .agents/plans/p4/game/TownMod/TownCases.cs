// Test assembly only. Keep the real V14 controls, menus, canvas, walking pose, roster and stores.
using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using DnfPixel.SideAdventures;

namespace DnfPixel.Adventure
{
    internal sealed partial class TownCanvas
    {
        sealed class Preview { internal Texture2D[] Images; }
        Preview staging;
        readonly Dictionary<int,Texture2D> landmarks=new();
        Texture2D chapterDecor;
        void DrawFerryPointer(){}
        void DrawChapterDecorations(WorldDriver world,int x,int y,float scale){}
        void DrawLandmarks(object rumors,int x,int y,float scale){}
        void ReleaseKeepsakes(){}
    }

    public sealed partial class M4Game
    {
        void EnterTownMods()
        {
            world.Shortcut(5); SyncPanel();
            Check(tab==5,"street map entry");
            click="镇景 Mod"; StreetEntry();
            Check(click==null && atlas==AtlasPage.TownMods,"town entry");
            Frame();
        }

        static bool Tile(Texture2D t)=>Overlay(t)&&t.width==64&&t.height==32;
        static bool Resident(Texture2D t)=>Overlay(t)&&t.width==1536&&t.height==64;
        static bool Dye(Texture2D t)=>Overlay(t)&&!Tile(t)&&!Resident(t);

        void Choices(int mask)
        {
            bool clothes=(mask&1)!=0, granny=(mask&2)!=0, decor=(mask&4)!=0;
            if (clothes!=(wornMod!=null))
            {
                Press("冒险册"); Press("衣橱"); Press("皮肤 Mod");
                Press(clothes?"▶":"试穿原装"); Press(clothes?"确认穿戴":"确认卸下"); Press("返回街上");
            }
            var slot=ResidentModSlot.Find("granny","03B");
            if (granny!=(ResidentModView.Store.Selected(slot)!=null))
            {
                CameraAt(2,-8); Talk(2); Press("居民外观"); Press(granny?"启用":"恢复原版"); Press("返回街上");
            }
            var current=canvas.Scenery.Active;
            EnterTownMods();
            Check(canvas.Scenery.Active?.Id==current?.Id && GUI.draws.Count(Tile)==3,"preview isolation");
            if (decor!=(current!=null)) Press(decor?"启用这套":"恢复原街景");
            Press("返回街上");
            Check(decor==(canvas.Scenery.Active!=null),"town choice");
        }

        (string,Rect,Rect)[] Street(int mask, bool capture=false)
        {
            Clear(); canvas.Draw(world);
            int flags=(GUI.draws.Any(Dye)?1:0)|(GUI.draws.Any(Resident)?2:0)|(GUI.draws.Any(Tile)?4:0);
            Check(flags==mask,$"{game.P.classId} street {flags} vs {mask}");
            Check(GUI.draws.FindIndex(t=>t.name=="town_base")==0 &&
                  GUI.draws.FindLastIndex(Tile)<GUI.draws.FindIndex(t=>t.name=="town_clock_stopped"),"tile order");
            if (capture && (mask==0 || mask==7))
            {
                string label=game.P.classId+"-"+mask;
                using var log=new StreamWriter(label+".tsv");
                int index=0;
                foreach (var (t,r,uv) in GUI.calls)
                {
                    if (t==Texture2D.whiteTexture) continue;
                    string id=t.name;
                    if (Overlay(t))
                    {
                        id=label+"-"+(index++)+".rgba";
                        File.WriteAllBytes(id,t.pixels);
                    }
                    log.WriteLine(FormattableString.Invariant($"{id}\t{t.width}\t{t.height}\t{r.x}\t{r.y}\t{r.width}\t{r.height}\t{uv.x}\t{uv.y}\t{uv.width}\t{uv.height}"));
                }
            }
            return GUI.calls.Where(c=>!Tile(c.t)&&!Dye(c.t)).Select(c=>(Resident(c.t)?"P4/idle/03B":c.t.name,c.r,c.uv)).ToArray();
        }

        void TownCases()
        {
            foreach (var id in new[]{roster.Slots.Single(s=>s.ClassId=="summoner").Id, CharacterRoster.Original})
            {
                roster.Select(id); Bind();
                Check(canvas.Scenery.Active==null && canvas.Scenery.Packs.Count==1 && wornMod!=null,"initial selection");
                var equipped=Appearance.Hand;
                string initial=ProfileStamp();
                var lead=game.JournalLead?.Id;
                (string,Rect,Rect)[] original=null;
                foreach (var mask in new[]{0,1,3,2,6,4,5,7})
                {
                    Choices(mask); world.Nav.LandWest();
                    var current=Street(mask,true);
                    if (mask==0) original=current;
                    else Check(original.SequenceEqual(current),"coordinates, phase or UV changed");
                    foreach (var scene in new[]{LanternScene.Off,LanternScene.CopperLeaf,LanternScene.PaperKite})
                    {
                        Clear(); canvas.Overview(world,scene,true);
                        Check(GUI.draws.Count(Tile)==((mask&4)==0?0:scene==LanternScene.Off?3:4),"preview ornament");
                    }
                    Check(ProfileStamp()==initial && lead==game.JournalLead?.Id && equipped.Equals(Appearance.Hand),"cross-store write");
                }
                Bind(); world.Nav.LandWest(); Street(7);
                var settings=Path.Combine(LocalClothesRoot,"settings","town.txt");
                string saved=File.ReadAllText(settings);
                EnterTownMods();
                using(File.Open(settings+".writer",FileMode.CreateNew,FileAccess.Write,FileShare.None)) Press("恢复原街景");
                File.Delete(settings+".writer");
                Check(canvas.Scenery.Active!=null && saved==File.ReadAllText(settings),"failed town write");
                var file=Path.Combine(LocalClothesRoot,"Mods","Towns","jade-koi","sign.png");
                byte[] data=File.ReadAllBytes(file);
                File.Delete(file); Press("重新读取"); Street(3);
                File.WriteAllBytes(file,data[..30]); Press("重新读取"); Street(3);
                Check(canvas.Scenery.Issues.Count>0 && saved==File.ReadAllText(settings),"broken pack wrote preference");
                File.WriteAllBytes(file,data); Press("重新读取"); Street(7);
                Press("返回街上"); Choices(1); Bind(); world.Nav.LandWest(); Street(1);
                Check(ProfileStamp()==initial && equipped.Equals(Appearance.Hand),"disabled state");
                Console.WriteLine($"PASS {game.P.classId} 8 local combinations x 3 previews; stable draw order, UV, journal lead, weapon, save + backup; town lock, deletion, corruption, repair and disabled restart");
            }
        }
    }
}
