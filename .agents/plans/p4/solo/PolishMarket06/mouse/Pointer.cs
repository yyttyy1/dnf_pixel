        // This branch only observes the running game. Windows delivers all pointer
        // events to the private Unity window. One Esc is sent via the QA key adapter.
        string prior;
        void LateUpdate()
        {
            if (stopped) return;
            try
            {
                if (ageTotal++ == 0) { Application.runInBackground=true; Application.targetFrameRate=60; }
                Require(task=="marketmouse" && QaMode && !Application.isEditor &&
                        DataFolder==Environment.GetEnvironmentVariable("P4_SOLO_DIR"), "wrong QA root");
                Require(error==null && game.P.level==35 && AuctionExchange==null, "wrong profile or service");
                if (ageTotal==5 && !focused) OnApplicationFocus(true);
                prev=sim; sim=Array.Empty<InputKey>();
                var marker=Path.Combine(TestUserRoot(),"..","escape.txt");
                if (File.Exists(marker)) { File.Delete(marker); Press(Escape); }
                int Ore(string id) => game.P.materials.Find(m=>m.itemId==id)?.quantity ?? 0;
                var row=auctionBook==null ? null : AuctionSelection;
                var lots=auctionBook==null ? "-" : string.Join(",", AuctionRows.Take(10).Select(r=>$"{r.ItemId}:{r.Unit}:{r.Limit}:{Ore(r.ItemId)}"));
                string state=$"atlas={atlas} pause={controls.Paused} gold={game.P.gold} ore={Ore("iron_ore")} " +
                    $"tab={shop?.Tab} item={shop?.Selected?.Item} quantity={shop?.Quantity} max={shop?.Maximum} dialog={shop?.Reviewing} " +
                    $"gifts={digitPage} gift={digitReview} left={DigitStyles.Remaining(game.P)} style={DigitStyles.Current(game.P)} " +
                    $"auction={auctionTab} mode={auctionFocus} idx={auctionIndex} qty={auctionCount} price={auctionPrice} " +
                    $"limit={row?.Limit} quote={auctionQuote!=null} allowed={auctionQuote?.Allowed} unit={row?.Unit} " +
                    $"lots={lots} orders={auctionBook?.Orders.Count} buy={auctionQuote?.GoldAfter} sell={auctionQuote?.WillSell}";
                if (prior!=state) { prior=state; Trace("QA_POINTER "+state); }
            }
            catch (Exception ex) { stopped=true; Debug.LogError("POINTER FAIL "+ex); Application.Quit(13); }
        }
