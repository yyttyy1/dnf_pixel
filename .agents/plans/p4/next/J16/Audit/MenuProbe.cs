using System;
using System.Linq;
using System.Collections.Generic;
using DnfPixel.Adventure;
using DnfPixel.Combat;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputActionId;

// Headless shell. audit.py inserts the exact candidate method bodies into this partial type.
// No input device, scene, rendering, player storage, or real battle is used here.
sealed partial class MenuProbe
{
    Campaign game;
    CombatConfig config;
    InputRouter keys;
    CampaignControls controls;
    enum AtlasPage { Closed, Forge, Residents, EchoHunt }
    AtlasPage atlas;
    void SetAtlas(AtlasPage page) => atlas = page;
    void Fence() => controls.Flush();
    string Key(InputActionId k) => keys.KeyLabel(k);
    void SyncPanel() => throw new Exception("unexpected scene");
    void Shortcut(int n) => throw new Exception("unexpected shortcut");
    void OpenHomecoming(bool first) => throw new Exception("unexpected homecoming");
    void StartFromSummit() => throw new Exception("unexpected trial");
    bool settingsOpen;
    enum VisitPage { Closed, Summit, Rumors }
    VisitPage visitPage;
    int visitIndex, echoRow, echoColumn;
    string visitNote, echoReview, echoNote;
    SummitPass visitPass;
    readonly List<(string text, Action choose)> visitChoices = new List<(string, Action)>();
    partial void OpenEchoHunt();
    partial void TryRailCopperMap(ref bool opened);
    sealed class Craft { internal int Index; internal string Request; }
    Craft craft;
    ForgeBook forgeBook;
    ForgeBook.Entry forgeRow;
    int forgeCopy, forgeMaterial, trailPage, trailLinePage;
    string forgeTicket, forgeNote, trailSource;
    string[] forgeGains, forgeLosses;
    ForgeRoute forgeRoute;
    ForgeTrail trail;
    ForgeTrail.Goal trailGoal;
    ForgeTrail.Line[] trailLines;
    readonly HashSet<string> trailPins = new HashSet<string>();
    bool trailCraftOpen, trailGearOpen;

    public static void Run(Campaign c,CombatConfig cfg)
    {
        var ui = new MenuProbe { game=c, config=cfg, keys=new InputRouter(new InputSettingsStore(System.IO.Path.GetFullPath("synthetic-keys.json"))) };
        ui.controls = new CampaignControls(c,ui.keys);
        ui.Check();
    }
    void Check()
    {
        var before = ProfileCodec.Encode(game.P);
        forgeTicket = "pending";
        if (OpenForgeMaterialMap("rail_copper")) throw new Exception("pending ticket ignored");
        forgeTicket = null;
        ShowRailCopper();
        if (atlas!=AtlasPage.Forge || !trailGearOpen || forgeRoute==null || trailSource!="rail_copper" ||
            !forgeRoute.Parts.Any(p=>p.Item=="rail_copper" && p.Rooms.Length>0)) throw new Exception("rail link lost");
        Console.WriteLine("PASS J09 -> J10; pending ticket rejected, rail_copper -> " + trailGoal.Key);
        OpenSummit();
        visitChoices.Single(x=>x.text=="回镇补遗").choose();
        visitChoices.Single(x=>x.text.Contains("第七班")).choose();
        if (game.TrackedSite!="shift_board" || visitPage!=VisitPage.Closed) throw new Exception("rumor tracking lost");
        OpenSummit();
        visitChoices.Single(x=>x.text=="回响追件").choose();
        if (atlas!=AtlasPage.EchoHunt || visitPage!=VisitPage.Closed || before!=ProfileCodec.Encode(game.P))
            throw new Exception("summit handoff lost or profile changed");
        Console.WriteLine("PASS J15 -> J09 shift_board / G05 echo hunt, menu-only dispatch leaves profile intact");
    }
}
