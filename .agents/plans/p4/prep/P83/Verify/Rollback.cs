using System;
using System.IO;
using System.Linq;
using System.Text.Json;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Progression;

// This assembly is compiled from the V12 sources only. No V13 codecs or types.
static class InspectPrevious
{
    public static void Main()
    {
        var config=JsonSerializer.Deserialize<CombatConfig>(File.ReadAllBytes("Assets/Data/Campaign.json"),
            new JsonSerializerOptions { IncludeFields=true });
        int count=0;
        foreach(string root in Directory.GetDirectories("copies","trip-*"))
        {
            var slots=new CharacterRoster(root);
            var seat=slots.Selected;
            var old=new Campaign(config,slots.SavePath(seat),slots.Get(seat).ClassId);
            var expected=File.ReadAllText(root+".txt");
            if(slots.Locked || !EchoLedger.Open(old.P) || old.Pending || !old.Walking ||
                old.SkillChoices.Length!=6 || old.P.skillLoadout.Snapshot(old.Service.CreateBuild()).Any(x=>x==null) ||
                ProfileCodec.Encode(old.P)!=expected || File.Exists(Path.Combine(root,"adventures.version")))
                throw new Exception("V12 rollback mismatch: "+root);
            ++count;
        }
        if(count!=8) throw new Exception("incomplete V12 copies");
        Console.WriteLine("PASS V12-only assembly reopened 8 independent migration backups, exact profiles and saved slots");
    }
}
