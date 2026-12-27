// P22's engine-free settings shell. The actual transport is exercised separately.
namespace DnfPixel.Expedition { enum ExpeditionDestination { Lobby, Town } }
namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        void CloseWardrobe() => throw new Exception("unexpected wardrobe");
        bool openingExpedition, HasExpedition;
        bool CanOfferExpedition => HasExpedition && !PracticeActive;
        void StopExpedition() { openingExpedition=false; LobbyBackground(false); }
        void BeginExpedition(bool host) => throw new Exception("unexpected connect");
        void ExpeditionLobby() { }
        void ReturnExpedition(Expedition.ExpeditionDestination d) => throw new Exception("unexpected leave");

        void ExpeditionMenu()
        {
            // Two clients shared the test adapter in Room(); start a new process-equivalent state.
            Application.runInBackground=false;
            HasExpedition=true;
            SetAtlas(AtlasPage.Lobby); Draw(); Release();
            openingExpedition=true; LobbyBackground(true);
            Frame(InputKey.F1); Release();
            GUI.labels.Clear(); Draw();
            Must(settingsOpen && GUI.labels.Contains("本机设置 · 不暂停"), "waiting settings");
            Frame(InputKey.Escape); Release();
            Must(openingExpedition && Application.runInBackground && !settingsOpen,"closing settings cancelled connect");
            Frame(InputKey.Escape); Release();
            Must(!openingExpedition && !Application.runInBackground && atlas==AtlasPage.Lobby,
                $"second Esc must cancel connect: {openingExpedition} {Application.runInBackground} {atlas}");
            SetAtlas(AtlasPage.Closed); Release();
            world.Party=new object();
            controls.SetPaused(true); EnterPause(); Release();
            Draw("游戏设置"); Release(); GUI.labels.Clear(); Draw();
            Must(settingsOpen && GUI.labels.Contains("本机设置 · 不暂停"), "active settings");
            Frame(InputKey.Escape); Release();
            Must(controls.Paused && !settingsOpen && world.Party!=null,"escape leaked into party");
            Frame(InputKey.Escape); Release();
            Must(!controls.Paused && world.Party!=null,"unexpected leave");
        }
    }
}
