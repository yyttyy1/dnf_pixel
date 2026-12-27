using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text.Json;
using DnfPixel.Combat;
using DnfPixel.Progression;
using M4.SoloTrial;

namespace DnfPixel.Adventure
{
    internal static class J32FixProbe
    {
        public static void Main(string[] args)
        {
            if (args.Length==0) J32Probe.Main(); // the sealed six-route test, unchanged
            else if (args.Length==1 && args[0]=="--restart") M4Game.CheckRestart();
            else throw new ArgumentException("unexpected mode");
        }
    }

    public sealed partial class M4Game
    {
        // Runs only after the six-route process exits. Do not initialise or repair a missing profile.
        internal static void CheckRestart()
        {
            var raw=File.ReadAllBytes(Root+"Data/Campaign.json");
            var common=JsonSerializer.Deserialize<CombatConfig>(raw,json);
            var history=File.ReadAllLines("saves.csv").Skip(1).Select(s=>s.Split(',')).ToArray();
            using var log=new StreamWriter("restart.csv");
            log.WriteLine("pair,slot,job,preset,level,ending,lastPage,current,active,saveUnchanged");
            for (int pair=0; pair<3; pair++)
            {
                string batch="pair"+pair, dir=Path.GetFullPath(batch);
                var r=new CharacterRoster(dir);
                if (r.Locked || r.Count!=3 || r.Get(r.Selected).Name!="初行") throw new Exception("roster at restart");
                foreach (var slot in r.Slots.Reverse())
                {
                    var prior=history.Single(a=>a[0]==batch && a[1]==slot.Name && a[5]=="final-switch");
                    var file=r.SavePath(slot.Id);
                    var before=File.ReadAllBytes(file);
                    bool end=slot.Name!="初行";
                    if (end && Convert.ToHexString(SHA256.HashData(before))!=prior[slot.ClassId=="swordsman"?13:14])
                        throw new Exception("save changed across process boundary");
                    var read=new ProfileStorage(file).WithCatalog(r.CatalogFor(slot.Id,common)).Load();
                    if (read.Status!=ProfileLoadStatus.Current || read.Profile==null) throw new Exception("expected current file");
                    if (r.Selected!=slot.Id) r.Select(slot.Id);
                    var selected=new CharacterRoster(dir);
                    var p=new M4Game { config=common, path=selected.SavePath(selected.Selected) };
                    p.Host(); p.ConfigureExpedition(dir,raw);
                    string title=p.ReadStory().Pages.Last().title;
                    if (p.path!=file || p.P.classId!=prior[2] || p.P.activePresetId!=prior[3] || p.P.level!=(end?50:1) ||
                        p.game.Ended!=end || title!=prior[12] || p.game.Service.ActiveAdventures!=0 || p.game.Pending ||
                        p.game.Trial.State!=TrialState.Town || p.game.Trial.PendingEndingId!=null || p.world.AtQuay ||
                        p.game.ReadSummit().Ready!=end || p.world.Party!=null || p.expedition.Active || p.expedition.Seat!=null ||
                        !before.SequenceEqual(File.ReadAllBytes(file)) || ProfileCodec.Encode(read.Profile)!=ProfileCodec.Encode(p.P))
                        throw new Exception("reload mismatch: "+batch+"/"+slot.Name);
                    log.WriteLine($"{batch},{slot.Name},{p.P.classId},{p.P.activePresetId},{p.P.level},{p.game.Ended},{title},{read.Status},{p.game.Service.ActiveAdventures},True");
                    p.canvas.Dispose();
                }
            }
            Console.WriteLine("PASS J32/Fix fresh process: 6 current endings, 3 untouched beginners, no save changes");
        }
    }
}
