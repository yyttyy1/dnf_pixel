        // Test input and assertions for the disposable QA copy only.
        int gateTrips, leaveCount;
        long gateWallet;
        bool GateInside()
        {
            double x=(world.Nav.X-720)/46d, y=(world.Nav.Y-764)/18d;
            return x*x+y*y<=1.00001;
        }

        void CheckArrival(string reason)
        {
            Require(!game.SiteMenu && game.Walking && world.Near!="gate" && !GateInside(),reason+" opened gate");
            Require(Math.Abs(world.Nav.X-720)<1 && Math.Abs(world.Nav.Y-716)<1,reason+" front of gate");
            Trace($"QA_ARRIVE {reason} x={world.Nav.X} y={world.Nav.Y} balance={game.P.gold}");
        }

        void GateMouse()
        {
            prev=sim; sim=Array.Empty<InputKey>();
            string signal=Path.Combine(TestUserRoot(),"move.txt");
            string move=File.Exists(signal) ? File.ReadAllText(signal).Trim() : "NONE";
            if (move=="DOWN") sim=new[]{DownArrow};
            if (move=="UP") sim=new[]{UpArrow};
        }

        bool GateTest()
        {
            switch (phase)
            {
                case "PAUSE" when task=="fresh":
                    Require(controls.Paused && pauseRow==0,"pause menu not at first item");
                    QaPhoto("pause"); Go("QA_PAUSE_SETTINGS"); Press(DownArrow); return true;
                case "QA_PAUSE_SETTINGS":
                    Require(pauseRow==1,"settings row not selected");
                    Go("QA_SOUND"); Press(Z); return true;
                case "QA_SOUND":
                    Require(settingsOpen && section==0,"sound tab not opened");
                    QaPhoto("sound"); Go("QA_KEYS_TAB"); Press(LeftArrow); return true;
                case "QA_KEYS_TAB":
                    Require(settingsOpen && section==2,"key tab not opened");
                    Go("QA_KEYS_ROW"); Press(DownArrow); return true;
                case "QA_KEYS_ROW":
                    Require(selected==1,"key settings launcher not selected");
                    QaPhoto("key-tab"); Go("QA_BINDINGS"); Press(Z); return true;
                case "QA_BINDINGS":
                    Require(bindings.IsOpen,"key settings did not open");
                    var interact=InputActionCatalog.All.Single(d=>d.Listed && keys.Profile.GetKey(d.Id)==Z);
                    Require(interact.Id==InputActionId.Interact && interact.DisplayName=="交互 / 确认 / 拾取","wrong binding row");
                    QaPhoto("bindings"); Go("QA_KEYS_RETURN"); Press(Escape); return true;
                case "QA_KEYS_RETURN":
                    if (openKeys && age<10) return true;
                    Require(!bindings.IsOpen && !openKeys && settingsOpen && section==2,"key overlay failed to return");
                    Go("QA_PAUSE_RETURN"); Press(Escape); return true;
                case "QA_PAUSE_RETURN":
                    Require(!settingsOpen && controls.Paused,"settings failed to return");
                    Go("RESUME"); Press(Escape); return true;
                case "GATE":
                    Require(game.Walking && !game.SiteMenu && world.Near!="gate", "unexpected gate while idle");
                    if (age<20) return true;
                    if (GateInside()) { Go("WALK_OUT"); Press(UpArrow); return true; }
                    Go("WALK_IN"); Press(DownArrow); return true;
                case "WALK_OUT":
                    Require(game.Walking && !game.SiteMenu && age<360,"cannot leave gate");
                    if (world.Nav.Y>710) { Press(UpArrow); return true; }
                    Require(!GateInside(),"still in gate");
                    ++leaveCount;
                    Trace($"QA_LEAVE x={world.Nav.X} y={world.Nav.Y}");
                    Go("WALK_IN"); Press(DownArrow); return true;
                case "WALK_IN":
                    Require(age<700 && world.Near!="gate","not triggered automatically "+Snapshot());
                    if (!game.SiteMenu)
                    {
                        Require(world.Nav.Y<750 && game.Walking,"missed gate");
                        if (world.Nav.Y>=737) QaPhoto("approach");
                        Press(DownArrow); return true;
                    }
                    Require(game.ActiveSite=="gate" && game.SiteRoutes && GateInside(),"wrong trigger "+Snapshot());
                    ++gateTrips;
                    Trace($"QA_ENTER trip={gateTrips} x={world.Nav.X} y={world.Nav.Y} rows={game.SiteCount}");
                    Go("GATE_TEST"); return true;
                case "GATE_TEST":
                    Require(game.SiteRoutes && game.ActiveSite=="gate","gate self-closed");
                    if (age<20) return true;
                    if (task=="fresh" && gateTrips==1)
                    {
                        QaPhoto("cancel-before"); Go("CANCEL_GATE"); Press(Escape); return true;
                    }
                    gateWallet=game.P.gold;
                    Go("ROUTE"); return true;
                case "CANCEL_GATE":
                    Require(game.Walking && !game.SiteMenu && !controls.Paused && GateInside() && world.Near!="gate","reopened inside gate");
                    if (age==20) Press(Z);
                    if (age<64) return true;
                    Trace($"QA_CANCEL idle={age} x={world.Nav.X} y={world.Nav.Y} noRetrigger=true");
                    QaPhoto("cancel-after"); Go("WALK_OUT"); Press(UpArrow); return true;
                case "RESULT_TEST":
                    Require(game.Cleared && game.P.gold==gateWallet+60,"reward repeated or missing "+Snapshot());
                    if (age<46) return true;
                    Trace($"QA_GOLD room={game.Battle.EncounterId} before={gateWallet} after={game.P.gold} amount={GoldText.Format(game.P.gold-gateWallet)}");
                    Require(GoldText.Format(game.P.gold-gateWallet)=="6,000","wrong displayed amount");
                    QaPhoto(task=="fresh" ? "clear" : game.Battle.EncounterId+"-clear");
                    ++wins; Go("TOWN"); Press(Z); return true;
            }
            return false;
        }
