using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using ProbeUnity;

namespace Probe
{
    internal sealed partial class TownCanvas
    {
        internal WornBook ActualWalker => walker;
    }

    public sealed partial class M4Game
    {
        // Use real campaign storage, keys, movement and the production town draw path.
        WorldDriver Reopen(string actor)
        {
            RosterId="town-"+actor;
            string path=RosterSavePath();
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            var live=new Campaign(config,path,actor);
            game.Service=live.Service;
            var keys=new InputRouter(new InputSettingsStore(path+".keys"));
            byte[] Mask(string name) => File.ReadAllBytes(Path.Combine(Resources.local,"TownV02",name+".bytes"));
            var driver=new CampaignControls(live,keys).OpenWorld(Mask("broken"),Mask("repaired"));
            InitWardrobe(); driver.Look=world.Look;
            canvas.Appearance=()=>Appearance;
            Require(game.P.classId==actor && (driver.SummonMotion!=null)==(actor=="summoner"),"driver");
            return driver;
        }

        void TownChecks(string actor)
        {
            var driver=Reopen(actor);
            int count=0;
            var states=new HashSet<string>();
            var faces=new HashSet<int>();
            var reference=new WornBook();
            void Draw()
            {
                GUI.calls=0;
                canvas.DrawWalker(driver,420,300);
                var actual=canvas.ActualWalker;
                var mage=driver.SummonMotion;
                var blade=driver.Motion.Frame;
                int face=mage?.Face ?? blade.Face;
                int slot=mage?.Slot ?? TownMotion.Look(blade.FrameId,driver.Look).Slot;
                string clip=mage?.Page ?? "town";
                if(mage==null && slot>=38 && slot<=43) { clip="idle"; slot-=38; }
                Require(GUI.calls>0 && actual.Status==WornBook.Result.Exact && reference.Prepare(Appearance,clip,slot,face)
                    && reference.Id.SequenceEqual(actual.Id) && reference.Flip==actual.Flip,"town mismatch "+clip+slot);
                states.Add(mage?.State ?? blade.State); faces.Add(face); count++;
            }
            Draw();
            foreach(var (dx,run,n) in new[]{(1,false,25),(1,true,40),(-1,true,55),(-1,false,10),(0,false,18)})
            for(int i=0;i<n;i++)
            {
                driver.Running=run;
                UnityKeyboardAdapter.Set(dx,0,InputKey.None);
                driver.Frame(25,false); Draw();
            }
            driver.Frame(25,true); Draw();
            Require(states.IsSupersetOf(new[]{"idle","walk","run"}) && faces.Count==2,"town states "+string.Join(",",states));
            Console.WriteLine($"PASS {actor} town: {count} draws, both directions, freeze, {string.Join(",",states)}");
        }

        void CrossChecks()
        {
            foreach(var actor in new[]{"swordsman","summoner"}) TownChecks(actor);
            foreach(var actor in new[]{"swordsman","summoner"})
            {
                var seat=Reopen(actor);
                for(int t=1;t<=6;t++)
                {
                    int tone=t%6;
                    var before=Appearance;
                    string raw=ProfileCodec.Encode(game.P);
                    Click(WardrobeLook.Names[tone]);
                    Require(wardrobeDraft.Tone==tone && before.Equals(Appearance),"preview published");
                    Click("确认穿戴");
                    Require(wardrobeWorn.Tone==tone && File.Exists(RosterSavePath()+".wardrobe"),"tone write");
                    string saved=File.ReadAllText(RosterSavePath()+".wardrobe");
                    Reopen(actor=="swordsman" ? "summoner" : "swordsman");
                    Require(Appearance.Look.Tone==0,"tone leaked to sibling");
                    seat=Reopen(actor);
                    Require(File.ReadAllText(RosterSavePath()+".wardrobe")==saved && Appearance.Look.Tone==tone &&
                        Appearance.SkinId==WardrobeLook.Ids[tone] && Appearance.Hand.Visual==before.Hand.Visual &&
                        ProfileCodec.Encode(game.P)==raw,"tone reload "+actor+tone);
                    canvas.DrawWalker(seat,420,300);
                    Require(canvas.ActualWalker.Status==WornBook.Result.Exact,"reloaded pose");
                }
                Console.WriteLine("PASS "+actor+": six confirmed tones, sibling round trips and same equipment after full reload");
            }
            FourDraws();
        }

        void FourDraws()
        {
            using var catalog=JsonDocument.Parse(File.ReadAllBytes(Path.Combine(Resources.local,"P4/j56/lab/summoner/index.json")));
            var lab=catalog.RootElement.GetProperty("clips").EnumerateArray().ToDictionary(c=>c.GetProperty("id").GetString());
            var body=new GameObject("fixture").AddComponent<SpriteRenderer>();
            var shade=new GameObject("shade").AddComponent<SpriteRenderer>();
            int at=GameObject.Created.Count;
            using var view=new LayeredHeroSprites(body.transform,body);
            var parts=GameObject.Created.Skip(at+1).Cast<SpriteRenderer>().ToArray();
            var art=new SummonArt(body.transform);
            int frames=0, cuts=0;
            foreach(var (skill,caption) in new[]{("drive","齐驱"),("recall","回哨"),("feather","落羽"),("shelter","镇场")})
            foreach(int face in new[]{1,-1})
            {
                string id="summoner_"+skill;
                var samples=lab[caption+" · "+(face==1?"右":"左")].GetProperty("frames").EnumerateArray().ToArray();
                var b=Room(id);
                void Cast()
                {
                    b.Tick(new CombatCommand(horizontal:face,chase:true,@break:true,guard:true));
                    if(skill=="feather")
                    {
                        foreach(var target in b.Enemies) target.X=b.X-50*face;
                        var last=b.PoseReceipt;
                        b.Tick(new CombatCommand(equippedSkillId:id));
                        Require(b.PoseReceipt.Equals(last) && b.Summon.Feather==0,"backward target accepted");
                    }
                    foreach(var target in b.Enemies) target.X=b.X+50*face;
                    b.Tick(new CombatCommand(equippedSkillId:id));
                    Require(b.Facing==face && b.PoseReceipt.Kind=="summon.command."+skill,"command "+id);
                }
                void Paint()
                {
                    rendered=default;
                    art.Draw(b,body.transform,body,shade,view,Appearance);
                    Require(view.Issue==null && parts[3].enabled && parts[3].sprite!=null && !parts[3].flipX,"missing staff "+id);
                }
                Cast();
                for(int t=0;t<60;t++)
                {
                    Paint();
                    int wanted=samples.Last(f=>Math.Round(f.GetProperty("ms").GetDouble()*.12)<=t).GetProperty("summonCell").GetInt32()-1;
                    Require(rendered==("action",wanted),$"{caption} {face} {t} expected {wanted}, saw {rendered}");
                    frames++; b.Tick(default);
                }
                Paint(); Require(rendered.clip!="action","late action "+id);
                b=Room(id); Cast(); Wait(b,18); b.HitProbe(); Paint();
                Require(rendered.clip=="action" && rendered.slot>=334 && rendered.slot<358,"hurt "+id);
                b.RetryRoom(); Paint(); Require(rendered.clip!="action","retry "+id); cuts++;
            }
            art.Dispose();
            Console.WriteLine($"PASS four equipped orders vs lab: {frames} sprite draws, {cuts} hurt/retry interruptions");
        }
    }
}
