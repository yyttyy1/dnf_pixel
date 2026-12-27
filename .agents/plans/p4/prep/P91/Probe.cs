using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using UnityEngine;
using DnfPixel.SideAdventures;
using DnfPixel.Combat;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        static void Main(string[] args)
        {
            Resources.dir=args.Single();
            var app=new M4Game();
            app.Run();
            Check(Texture2D.live==0 && Sprite.live==0,"shutdown");
            Console.WriteLine("PASS all generated textures and sprites released");
        }

        void Press(string text,Action draw)
        {
            click=text; GUI.Clear(); draw(); click=null;
        }
        void Clothes(bool on)
        {
            CloseWardrobe(); Click("皮肤 Mod");
            if (on != (wornMod!=null))
            {
                Click(on?"▶":"试穿原装"); Click();
                Check(GUI.draws.Any(Overlay)==on && Appearance.Mod==wornMod,"isolated skin preview");
                Click(on?"确认穿戴":"确认卸下");
            }
            CloseWardrobe();
            Check((wornMod!=null)==on && Appearance.Mod==wornMod,"skin selection");
        }
        void Neighbour(int index, bool on)
        {
            residentIndex=index;
            void Panel() => DrawResidents(default);
            Press("居民外观",Panel); Press(null,Panel);
            Check(residentLooks.Count==1,"resident preview");
            var slot=residentSlot;
            if (on!=(ResidentModView.Store.Selected(slot)!=null)) Press(on?"启用":"恢复原版",Panel);
            Press("回到交谈",Panel);
            Check(!residentModsOpen && (ResidentModView.Store.Selected(slot)!=null)==on,"resident selection");
        }
        void Decor(bool on)
        {
            OpenTownMods();
            var old=canvas.Scenery.Active;
            Press(null,DrawTownMods);
            Check(canvas.Scenery.Active==old && !canvas.Sample.Failed,"preview changed scenery");
            if (on!=(old!=null)) Press(on?"启用这套":"恢复原街景",DrawTownMods);
            canvas.Sample.Dispose();
            Check((canvas.Scenery.Active!=null)==on,"scenery selection");
        }
        static bool Tile(Texture2D t)=>Overlay(t)&&t.width==64&&t.height==32;
        static bool Resident(Texture2D t)=>Overlay(t)&&t.width==1536&&t.height==64;
        static bool Dress(Texture2D t)=>Overlay(t)&&!Resident(t)&&!Tile(t);

        (string,Rect,Rect)[] View(int mask, int route, LanternScene lamps)
        {
            world.BridgeOpen=route==1;
            world.ClockRinging=route==2;
            world.StreetLamps=lamps;
            GUI.Clear(); canvas.Draw(world);
            int flags=(GUI.draws.Any(Dress)?1:0)|(GUI.draws.Any(Resident)?2:0)|(GUI.draws.Any(Tile)?4:0);
            Check(flags==mask,$"street {flags} vs {mask}");
            int baseAt=GUI.draws.FindIndex(t=>t.name=="town_base");
            int clock=GUI.draws.FindIndex(t=>t.name==(route==2?"town_clock_ringing":"town_clock_stopped"));
            Check(clock>baseAt && baseAt==0 && GUI.draws.Any(t=>t.name=="town_bridge_open")==world.BridgeOpen,"state order");
            Check(GUI.draws.FindLastIndex(Tile)<clock,"covered clock");
            if ((mask==0 || mask==7) && route==1 && lamps==LanternScene.CopperLeaf)
            {
                // Preserve issued UVs and uploaded bytes. The offline crop is not a GPU screenshot.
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
            var result=GUI.calls.Where(c=>!Tile(c.t)&&!Dress(c.t)).Select(c=>(Resident(c.t)?"P4/idle/03B":c.t.name,c.r,c.uv)).ToArray();
            GUI.Clear(); canvas.Overview(world);
            Check(GUI.draws.Count(Tile)==((mask&4)==0?0:lamps==0?3:4),"overview lamp gate");
            GUI.Clear(); canvas.Overview(world,LanternScene.Off,true);
            Check(GUI.draws.Count(Tile)==((mask&4)==0?0:3),"preview lamp gate");
            return result;
        }

        void Transit(int mask)
        {
            world.Quay=canvas.PrepareQuay();
            Check(world.Quay.FerryConnected && world.Quay.Map.sites.Length==6,"gates");
            GUI.Clear(); canvas.Draw(world);
            Check(GUI.draws.Any(Dress)==((mask&1)!=0) && !GUI.draws.Any(Tile) && !GUI.draws.Any(Resident) &&
                GUI.draws.Last().name=="Quay/bell_quay_foreground","quay layers");
            foreach (var id in new[]{FerryBoard.Mist,FerryBoard.Lantern,FerryBoard.Mirror})
            {
                world.Remote=id; GUI.Clear(); canvas.Overview(world);
                Check(!GUI.draws.Any(Overlay),"remote scene leaked "+id);
            }
            world.Remote=null;
            world.Nav=canvas.PrepareTown(false); world.Quay=null;
            Check(world.Nav.X==782 && world.Nav.Y==602,"west landing");
        }

        void Run()
        {
            wardrobeSeat=RosterId;
            canvas=new TownCanvas { Appearance=()=>Appearance };
            world.Nav=canvas.PrepareTown(false);
            Check(canvas.LoadTravelMarks(),"gate art");
            foreach (var actor in new[]{"swordsman","summoner"})
            {
                game.P.classId=actor;
                world.SummonMotion=actor=="summoner"?new WorldDriver.Staff():null;
                LoadSkinMods();
                Check(skinMods.ForActor(actor).Count==1 && ResidentModView.Store.Packs.Count>0 && canvas.Scenery.Packs.Count==1,"examples");
                var baseline=new Dictionary<(int,int),(string,Rect,Rect)[]>();
                foreach (int mask in new[]{0,1,3,2,6,4,5,7})
                {
                    Clothes((mask&1)!=0); Neighbour(2,(mask&2)!=0); Decor((mask&4)!=0);
                    Transit(mask);
                    for (int r=0;r<3;r++) for (int s=0;s<3;s++)
                    {
                        var current=View(mask,r,(LanternScene)s);
                        if (mask==0) baseline.Add((r,s),current);
                        else Check(baseline[(r,s)].SequenceEqual(current),"original draw order, positions or UV changed");
                    }
                }
                Console.WriteLine($"PASS {actor}: 8 independent selections x 3 routes x 3 lamps; 8 quay round trips; stable coordinates + UV");
                Motions(actor);
            }
            Recovery();
            ReleaseSkinMods(); ResidentModView.Release(); canvas.Dispose();
        }
        void Motions(string actor)
        {
            bool sword=actor=="swordsman";
            for (int view=0;view<5;++view)
            {
                for (int tone=0;tone<6;++tone)
                {
                    wardrobeDraft=new WardrobeLook(0,tone); Click();
                    Check(previewReady && mirror.View==view && GUI.draws.Any(Dress),"five views six tones");
                }
                Click("向右转");
            }
            CloseWardrobe();
            var cases=new List<(string clip,int slot,int face)>();
            if (sword)
            {
                foreach (int face in new[]{1,-1})
                foreach (var (id,length) in new[]{(SwordForms.Arc,25),(SwordForms.Lift,22)})
                    for (int i=0;i<length;++i) cases.Add((id,i,face));
            }
            else
            {
                foreach (int face in new[]{1,-1})
                foreach (var signal in new[]{Signal.ReturnArc,Signal.ReturnHook,Signal.StepWall})
                    for (int i=0;i<signal.Duration;++i)
                        cases.Add(("action",signal.Slot(i,face),face));
                for (int i=2048;i<2496;++i) cases.Add(("stride",i,i%2==0?1:-1));
            }
            var missing=sword?new[]{"P4/j50/swordsman/page1","P4/j51/battle/page6"}:new[]{"P4/j52/summoner/page6"};
            int exact=0,restored=0,dressed=0;
            foreach (var absent in new string[]{null}.Concat(missing))
            {
                Resources.missing=absent;
                var book=new WornBook();
                var vanilla=new WornBook();
                var fallback=new GameObject("hero").AddComponent<SpriteRenderer>();
                using var sprites=new LayeredHeroSprites(fallback.transform,fallback);
                var worn=Appearance;
                var standard=new WornAppearance(worn.Hand,worn.Look,worn.SkinId);
                var previous=sword?new[]{("X",35),("A",25),("S",29),("D",17)}:new[]{("action",376),("stride",2048)};
                foreach (var (id,length) in previous)
                    for (int i=0;i<length;++i)
                    {
                        if (id=="action" && i is 314 or 315 or 326 or 327)
                        {
                            // SummonArt hides these four authored holes during blink.
                            Check(sprites.Draw(worn,"action",i-2,1),"blink windup");
                            sprites.Conceal();
                            Check(!SpriteRenderer.list.Any(t=>t.enabled&&t.sprite),"blink cloth leak");
                            continue;
                        }
                        Check(book.Prepare(worn,id,i,1)&&book.Status==WornBook.Result.Exact,"old motion lost: "+id+" "+i);
                    }
                foreach (var (id,slot,face) in cases)
                {
                    bool disrupted=absent!=null && (!sword || id==SwordForms.Arc==absent.Contains("j50"));
                    var expected=disrupted?WornBook.Result.Standing:WornBook.Result.Exact;
                    GUI.Clear();
                    Check(book.Paint(default,worn,id,slot,face)&&book.Status==expected,"motion group "+id+" "+slot);
                    Check(vanilla.Prepare(standard,disrupted?"idle":id,disrupted?0:slot,face) && vanilla.Status==WornBook.Result.Exact &&
                        book.Id.SequenceEqual(vanilla.Id)&&book.Flip==vanilla.Flip&&book.Behind==vanilla.Behind,"native gear/occlusion");
                    Check(sprites.Draw(worn,id,slot,face),"sprite projection");
                    var overlays=SpriteRenderer.list.Where(t=>t.enabled && t.sprite && Overlay(t.sprite.source)).OrderBy(t=>t.sortingOrder);
                    Check(overlays.Select(t=>t.sprite.source).SequenceEqual(GUI.draws.Where(Dress)) &&
                        overlays.All(t=>t.flipX==book.Flip && t.sortingOrder%2==1) && !wornMod.Failed,"sprite mismatch");
                    if (absent==null) { ++exact; if (overlays.Any()) ++dressed; }
                    if (disrupted) ++restored;
                }
                sprites.Conceal();
                Check(!SpriteRenderer.list.Any(t=>t.enabled&&t.sprite),"stale cloth");
            }
            Resources.missing=null;
            Check(exact==restored && dressed>0,"incomplete motion test");
            Console.WriteLine($"PASS {actor}: 5 views x 6 tones; {exact} new samples ({dressed} dyed), {restored} full-group idle recoveries, old slots intact");
        }

        void Recovery()
        {
            // A failed save must leave every active choice and the other files intact.
            var slot=ResidentModSlot.Find("granny","03B");
            var targets=new[]{"skins.json","residents/granny-03B-idle.txt","town.txt"};
            string Pref(string file)=>Path.Combine("DnfPixel/settings",file);
            var old=targets.Select(s=>File.ReadAllBytes(Pref(s))).ToArray();
            for (int i=0;i<3;i++)
            {
                using var writer=new FileStream(Pref(targets[i])+".writer",FileMode.CreateNew,FileAccess.Write,FileShare.None,1,FileOptions.DeleteOnClose);
                bool wrote=i==0?skinMods.TrySelect("summoner","",out _):i==1?ResidentModView.Choose(slot,null,out _):canvas.Scenery.Select(null,out _);
                Check(!wrote && old.Select((b,n)=>b.SequenceEqual(File.ReadAllBytes(Pref(targets[n])))).All(v=>v),"writer collision");
                View(7,1,LanternScene.CopperLeaf);
            }
            void Restart()
            {
                ReleaseSkinMods(); ResidentModView.Release(); canvas.Dispose();
                Check(Texture2D.live==0&&Sprite.live==0,"leaked on restart");
                canvas=new TownCanvas {Appearance=()=>Appearance}; LoadSkinMods();
            }
            foreach (var (file,mask) in new[]{("Skins/lilac-orbit/skin.json",6),("Residents/ginkgo-tea/f23.png",5),("Towns/jade-koi/sign.png",3)})
            {
                string path="DnfPixel/Mods/"+file;
                byte[] bytes=File.ReadAllBytes(path);
                File.Delete(path); Restart(); View(mask,2,LanternScene.PaperKite);
                File.WriteAllBytes(path,new byte[]{0,1}); Restart(); View(mask,0,LanternScene.Off);
                File.WriteAllBytes(path,bytes); Restart(); View(7,1,LanternScene.CopperLeaf);
            }
            game.P.classId="swordsman"; world.SummonMotion=null;
            const string cutout="DnfPixel/Mods/Skins/ember-maple/angled-5.png";
            var patch=File.ReadAllBytes(cutout);
            File.Delete(cutout); Restart(); View(6,2,LanternScene.CopperLeaf);
            File.WriteAllBytes(cutout,patch); Restart(); View(7,2,LanternScene.CopperLeaf);
            game.P.classId="summoner"; world.SummonMotion=new WorldDriver.Staff(); Restart();
            Check(old.Select((b,n)=>b.SequenceEqual(File.ReadAllBytes(Pref(targets[n])))).All(v=>v),"restart wrote choices");
            Resources.missing="TownV02/Festival/paper_kite"; Restart();
            GUI.Clear(); canvas.Overview(world,LanternScene.PaperKite,true);
            Check(GUI.draws.Count(Tile)==3,"missing festival exposed ornament");
            Resources.missing=null;
            foreach (bool suit in new[]{true,false})
            {
                world.GuardInFestivalDress=suit;
                Neighbour(5,true);
                var skin=suit?"06A":"06B";
                GUI.Clear();
                Check(ResidentStreet.ShowGuard(suit,default) && GUI.draws.Single().pixels.SequenceEqual(
                        ResidentModView.Store.Selected(ResidentModSlot.Find("guard",skin)).Pixels),"guard outfit preview");
                GUI.Clear(); canvas.Draw(world);
                Check(GUI.draws.Count(Resident)==2,"guard outfit street");
                Neighbour(5,false);
                GUI.Clear(); ResidentStreet.ShowGuard(suit,default);
                Check(GUI.draws.Single().name=="P4/idle/"+skin,"restore guard outfit");
            }
            Clothes(false); Neighbour(2,false); Decor(false); Restart(); View(0,2,LanternScene.PaperKite);
            Check(skinMods.Selected("swordsman")?.Id=="ember-maple", "shared class preference lost");
            Console.WriteLine("PASS 3 writer locks, 4 missing + 3 corrupt packages, reinstalls, missing lamp, guard 06A/B, disabled restart");
        }
    }
}
