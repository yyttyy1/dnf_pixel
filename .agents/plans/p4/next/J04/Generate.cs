using System.IO;
using System.Web.Script.Serialization;
using DnfPixel.Combat;

// Run separately: M3 and Campaign have their own types and save codecs.
static class Generate
{
    static void Main(string[] args)
    {
        var config = new JavaScriptSerializer().Deserialize<CombatConfig>(File.ReadAllText(args[0]));
        WriteLegacy.Run(config, args[1]);
    }
}
