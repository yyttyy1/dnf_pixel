// The QA copy loads an existing chapter 4 save and navigates with keys only.
using System;
using System.Linq;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        int wonStyle, lot, purchasedQty, startCount, initialOre;
        long credit;
        string boughtId;
        int HeldForMovie(string id) => game.P.materials.Find(m=>m.itemId==id)?.quantity ?? 0;
        void Next(int frames, string next, InputKey key)
        {
            if(age<frames) return;
            Go(next); Press(key);
        }
        void FlowInput()
        {
            Require(!game.Defeated && !game.Pending && !controls.Paused && fightTheme==0 && AuctionExchange==null,"unexpected state");
            switch (phase)
            {
                case "BOOT":
                    Require(game.Walking && game.P.level==35 && game.P.gold==540 && HeldForMovie("iron_ore")==12 &&
                        DigitIndex==0 && DigitStyles.Remaining(game.P)==4,"wrong chapter 4 save");
                    if (age<36) return;
                    rolling=true; Go("TOWN"); return;
                case "TOWN": Next(72,"SHOP",B); return;
                case "SHOP":
                    Require(atlas==AtlasPage.HubShop && !shop.Reviewing && shop.Selected.Item=="iron_ore" && game.P.gold==540,"stock");
                    Next(135,"BASKET",Z); return;
                case "BASKET":
                    Require(shop.Reviewing && shop.Quantity==1 && shop.Maximum>=2 && game.P.gold==540,"initial quantity");
                    Next(52,"CHECKOUT",RightArrow); return;
                case "CHECKOUT":
                    Require(shop.Reviewing && shop.Quantity==2 && game.P.gold==540 && HeldForMovie("iron_ore")==12,"charged before review");
                    Next(98,"PAID",Z); return;
                case "PAID":
                    Require(!shop.Failed && shop.Note.Contains("已购买") && game.P.gold==492 && HeldForMovie("iron_ore")==14,"shop receipt");
                    Next(102,"MATERIALS",X); return;
                case "MATERIALS":
                    Require(shop.Tab==ShopCounter.Shelf.Materials,"shop materials");
                    Next(86,"GEAR",X); return;
                case "GEAR":
                    Require(shop.Tab==ShopCounter.Shelf.Equipment,"shop gear");
                    Next(76,"DESIGNS",X); return;
                case "DESIGNS":
                    Require(digitPage && DigitChoice==0,"gift shelf");
                    Next(125,"SAMPLE",DownArrow); return;
                case "SAMPLE":
                    Require(DigitChoice==3 && !DigitStyles.Owns(game.P,3),"preview");
                    Next(76,"GIFT",C); return;
                case "GIFT":
                    Require(digitReview && game.P.gold==492,"early gift charge");
                    Next(149,"WON",Z); return;
                case "WON":
                    Require(!digitReview && !digitError && DigitChoice>=2 && DigitStyles.Owns(game.P,DigitChoice) &&
                        game.P.gold==472 && DigitIndex==0 && DigitStyles.Remaining(game.P)==3,"package delivery");
                    wonStyle=DigitChoice;
                    Next(130,"EQUIPPED",Z); return;
                case "EQUIPPED":
                    Require(DigitIndex==wonStyle && game.P.gold==472,"equip");
                    if (age==16) { Trace($"AWARD {wonStyle} {DigitStyles.Name(wonStyle)}"); CheckSaved(); }
                    Next(103,"STREET",Escape); return;
                case "STREET":
                    Require(atlas==AtlasPage.Closed && game.Walking,"shop not closed");
                    Next(52,"AUCTION",O); return;
                case "AUCTION":
                    Require(atlas==AtlasPage.HubAuction && AuctionReady && auctionTab==AuctionTab.Shelf && auctionBook.Orders.Count==0,"open auction");
                    lot=Enumerable.Range(1,AuctionRows.Count-1).Where(i=>AuctionRows[i].NpcSeller && !AuctionRows[i].Equipment && AuctionRows[i].Limit>0)
                        .OrderByDescending(i=>i>=5).ThenByDescending(i=>AuctionRows[i].Limit>=2).First();
                    Next(130,"BROWSE",DownArrow); return;
                case "BROWSE":
                    Require(auctionIndex<=lot && age<260,"browse");
                    if (auctionIndex<lot) { if (age%20==0) Press(DownArrow); return; }
                    if (age<20*(lot-1)+84) return;
                    Require(auctionQuote==null && auctionFocus==AuctionFocus.List,"unexpected quote before click");
                    boughtId=AuctionSelection.ItemId; startCount=HeldForMovie(boughtId);
                    purchasedQty=Math.Min(AuctionSelection.Limit,2);
                    credit=game.P.gold-purchasedQty*AuctionSelection.Unit;
                    Go("FIRSTQUOTE"); Press(Z); return;
                case "FIRSTQUOTE":
                    Require(auctionFocus==AuctionFocus.Quantity && auctionQuote.Allowed && game.P.gold==472 && HeldForMovie(boughtId)==startCount,"initial quote");
                    Next(70,"DISMISS",Escape); return;
                case "DISMISS":
                    Require(atlas==AtlasPage.HubAuction && auctionFocus==AuctionFocus.List && auctionQuote==null && game.P.gold==472 && HeldForMovie(boughtId)==startCount,"cancelled order had side effects");
                    Next(45,"QTY",Z); return;
                case "QTY":
                    Require(auctionFocus==AuctionFocus.Quantity && auctionQuote.Allowed && game.P.gold==472 && HeldForMovie(boughtId)==startCount,"select quantity");
                    if (age==27 && purchasedQty==2) Press(RightArrow);
                    if (age>30) Require(auctionCount==purchasedQty && auctionQuote.GoldAfter==credit,"buy quote");
                    Next(137,"BOUGHT",Z); return;
                case "BOUGHT":
                    Require(!auctionError && game.P.gold==credit && HeldForMovie(boughtId)==startCount+purchasedQty && auctionNote.Contains("已买入"),"purchase");
                    initialOre=HeldForMovie("iron_ore");
                    Next(135,"CONSIGN",RightArrow); return;
                case "CONSIGN":
                    Require(auctionTab==AuctionTab.Post && AuctionSelection.ItemId=="iron_ore" && AuctionSelection.Limit>=2,"consign view");
                    Next(114,"LOTS",Z); return;
                case "LOTS":
                    Require(auctionFocus==AuctionFocus.Quantity,"order quantity");
                    if (age==20) Press(RightArrow);
                    Next(72,"PRICE",DownArrow); return;
                case "PRICE":
                    Require(auctionFocus==AuctionFocus.Price && auctionCount==2,"order price");
                    Next(32,"REPRICE",RightArrow); return;
                case "REPRICE":
                    Require(auctionPrice==10 && auctionQuote.Allowed && !auctionQuote.WillSell && auctionQuote.Net==20,"price limit");
                    Next(130,"POSTED",Z); return;
                case "POSTED":
                    Require(!auctionError && auctionTab==AuctionTab.Mine && auctionBook.Orders.Count==1 && auctionNote.Contains("已寄售") &&
                        AuctionSelection.Count==2 && AuctionSelection.Unit==10 && HeldForMovie("iron_ore")==initialOre-2 && game.P.gold==credit,"escrow");
                    if (age==16) CheckSaved();
                    Next(152,"REVIEWCANCEL",Z); return;
                case "REVIEWCANCEL":
                    Require(auctionFocus==AuctionFocus.Review && auctionQuote.OwnedAfter==initialOre,"withdraw quote");
                    Next(115,"RETURNED",Z); return;
                case "RETURNED":
                    Require(!auctionError && auctionBook.Orders.Count==0 && auctionNote.Contains("已取回") && HeldForMovie("iron_ore")==initialOre && game.P.gold==credit,"withdrawal");
                    Next(127,"STOCK",LeftArrow); return;
                case "STOCK":
                    Require(auctionTab==AuctionTab.Post && AuctionSelection.Owned==initialOre,"restored");
                    Next(87,"END",Escape); return;
                case "END":
                    Require(atlas==AtlasPage.Closed && game.Walking && DigitIndex==wonStyle && game.P.gold==credit,"close");
                    if(age<72) return;
                    rolling=false; Go("FINISH"); return;
                case "FINISH":
                    Require(finished,"capture did not close"); CheckSaved(); Go("SAVE"); return;
                default: throw new InvalidOperationException(phase);
            }
        }
    }
}
