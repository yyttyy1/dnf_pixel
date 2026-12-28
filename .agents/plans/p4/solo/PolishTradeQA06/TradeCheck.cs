// Input-only in a disposable test player. No state injection, inventory edits or grant calls.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using DnfPixel.Input;
using DnfPixel.Progression;
using static DnfPixel.Input.InputKey;

namespace DnfPixel.Adventure
{
    public sealed partial class M4Game
    {
        IEnumerator<InputKey> checks;
        int events;
        string pendingPointer;
        int Ore => game.P.materials.Find(x=>x.itemId=="iron_ore").quantity;
        string SnapshotFile => Path.Combine(TestUserRoot(),"../traded-profile.txt");

        void DriveTrade()
        {
            if (pendingPointer!=null)
            {
                if (!File.Exists(pendingPointer)) return;
                pendingPointer=null;
                age=0;
                return;
            }
            if (checks==null) checks=RunTrade().GetEnumerator();
            if (checks.MoveNext())
            {
                age=0;
                if (checks.Current!=None) Press(checks.Current);
            }
            else Finish(task);
        }
        InputKey Pointer(int x,int y)
        {
            pendingPointer=Path.Combine(TestUserRoot(),$"../click-{++events}");
            Trace($"CLICK {events} {x} {y}");
            return None;
        }
        void Verify(bool valid,string message)
        {
            Require(valid,message+" atlas="+atlas+" balance="+game.P.gold+" ore="+Ore+" shop="+shop?.Note+" auction="+auctionNote+" gift="+digitNote);
            Trace("TRADE_PASS "+message);
        }
        IEnumerable<InputKey> RunTrade()
        {
            Verify(game.Walking && game.P.level==35 && !controls.Paused && AuctionExchange==null,"synthetic chapter four, offline");
            CheckSaved();
            if(task=="readtrade")
            {
                Verify(File.ReadAllText(SnapshotFile)==ProfileCodec.Encode(game.P),"restart persisted entire traded profile");
                Verify(DigitStyles.Remaining(game.P)==0,"collection persisted");
                yield break;
            }
            Verify(GoldText.Format(long.MaxValue)=="922,337,203,685,477,580,700" && GoldText.Signed(long.MinValue)=="-922,337,203,685,477,580,800" && GoldText.Signed(0)=="0","Int64 coin boundaries");
            Verify(GoldText.Format(game.P.gold)=="54,000" && Ore==12 && DigitStyles.Remaining(game.P)==4,"old funds denominated x100");
            Verify(new[]{"C1-01","C2-02","C3-03","C4-04","echo","bogus"}.Select(s=>GoldText.Format(MarketEconomy.WinGold(s))).SequenceEqual(new[]{"6,000","9,000","12,000","15,000","8,000","0"}),"battle payouts");
            var original=ProfileCodec.Encode(game.P);
            yield return B;
            Verify(atlas==AtlasPage.HubShop && !ShopDialogOpen && shop.Maximum==3 && shop.Selected.Item=="iron_ore","shop opens to catalog");
            yield return RightArrow;
            Verify(!ShopDialogOpen && shop.Index==1,"browse without purchase");
            yield return LeftArrow;
            yield return Z;
            Verify(ShopDialogOpen && shop.Quantity==1 && shop.After.gold==516,"first activation is preview only");
            yield return Pointer(1110,95);
            Verify(atlas==AtlasPage.HubShop && ShopDialogOpen,"back button masked");
            yield return Pointer(170,427);
            Verify(atlas==AtlasPage.HubShop && ShopDialogOpen,"left menu masked");
            yield return Pointer(476,228);
            Verify(shop.Tab==ShopCounter.Shelf.Goods && ShopDialogOpen,"goods tab masked");
            yield return UpArrow;
            yield return RightArrow;
            Verify(shop.Quantity==3 && shop.After.gold==468 && game.P.gold==540,"stock maximum, quote only");
            yield return Escape;
            Verify(!ShopDialogOpen && atlas==AtlasPage.HubShop && original==ProfileCodec.Encode(game.P),"cancel unchanged");
            CheckSaved();
            yield return Pointer(470,286);
            Verify(ShopDialogOpen && shop.Quantity==1 && game.P.gold==540,"mouse first click reopens quantity 1");
            yield return Pointer(925,311);
            Verify(shop.Quantity==3 && shop.After.gold==468 && game.P.gold==540,"mouse maximum");
            yield return Pointer(888,482);
            Verify(!ShopDialogOpen && game.P.gold==468 && Ore==15 && shop.Note.Contains("7,200") && shop.Maximum==0,"mouse confirm exactly once");
            yield return Z;
            Verify(!ShopDialogOpen && game.P.gold==468 && Ore==15,"sold out cannot resubmit");
            yield return X;
            Verify(shop.Tab==ShopCounter.Shelf.Materials && shop.Selected.Item=="iron_ore" && shop.Maximum==4,"sellable excludes reserved materials");
            yield return Z;
            yield return UpArrow;
            Verify(shop.Reviewing && shop.Quantity==4 && shop.After.gold==484 && game.P.gold==468,"max sell quantity");
            yield return DownArrow;
            yield return Z;
            Verify(!shop.Reviewing && game.P.gold==472 && Ore==14 && shop.Note.Contains("400"),"sell one material");
            yield return X;
            Verify(shop.Tab==ShopCounter.Shelf.Equipment && shop.Selected.Locked!=null,"locked equipment");
            yield return Z;
            Verify(!ShopDialogOpen && game.P.gold==472,"locked equipment refused");
            int target=Enumerable.Range(0,shop.Rows.Count).First(i=>shop.Rows[i].Item=="windstep_boots" && shop.Rows[i].Locked==null);
            for(int i=0;i<target;i++)yield return RightArrow;
            string instance=shop.Selected.Instance;
            yield return Z;
            Verify(shop.Reviewing && shop.Maximum==1 && shop.After.gold==484,"single equipment preview");
            yield return Z;
            Verify(!shop.Reviewing && game.P.gold==484 && game.P.inventory.Count==7 && !game.P.inventory.Any(x=>x.instanceId==instance),"sell exact equipment instance");
            yield return X;
            Verify(digitPage && !digitReview,"gift shelf");
            yield return C;
            yield return Pointer(1110,95);
            Verify(digitReview && atlas==AtlasPage.HubShop && game.P.gold==484,"gift back button masked");
            yield return Pointer(640,482);
            Verify(!digitReview && game.P.gold==484 && DigitStyles.Remaining(game.P)==4,"cancel gift");
            var styles=new HashSet<int>();
            for(int i=0;i<4;i++)
            {
                yield return C;
                Verify(digitReview && game.P.gold==484-i*20,"gift review "+i);
                yield return Z;
                Verify(!digitReview && game.P.gold==464-i*20 && styles.Add(digitChoice) && DigitStyles.Owns(game.P,digitChoice) && DigitStyles.Remaining(game.P)==3-i,"gain distinct style "+i);
            }
            yield return C;
            yield return Pointer(764,495);
            Verify(!digitReview && game.P.gold==404 && DigitStyles.Remaining(game.P)==0,"all owned: hotkey and click refused");
            CheckSaved();
            yield return Escape;
            yield return O;
            Verify(AuctionReady && !AuctionDialogOpen && auctionBook.Orders.Count==0 && auctionQuote==null,"auction opens without order");
            int row=Enumerable.Range(0,AuctionRows.Count).First(i=>AuctionRows[i].ItemId=="iron_ore" && AuctionRows[i].Limit>=2);
            for(int i=0;i<row;i++)yield return DownArrow;
            Verify(!AuctionDialogOpen && auctionIndex==row && auctionQuote==null && game.P.gold==404,"browsing creates no draft");
            var before=ProfileCodec.Encode(game.P);
            yield return Pointer(764,248+54*(row%5));
            Verify(AuctionDialogOpen && auctionFocus==AuctionFocus.Quantity && auctionCount==1,"mouse first click quantity only");
            yield return Pointer(1110,95);
            yield return Pointer(488,156);
            Verify(AuctionDialogOpen && auctionTab==AuctionTab.Shelf && atlas==AtlasPage.HubAuction,"auction parent and tab masked");
            yield return Pointer(925,311);
            Verify(auctionCount==AuctionSelection.Limit && auctionQuote.Allowed && game.P.gold==404,"auction maximum");
            yield return Escape;
            Verify(!AuctionDialogOpen && auctionQuote==null && before==ProfileCodec.Encode(game.P),"cancel auction unchanged");
            yield return Z;
            yield return RightArrow;
            Verify(auctionCount==2 && auctionQuote.GoldAfter==368 && game.P.gold==404,"auction quantity and total");
            yield return Z;
            Verify(!AuctionDialogOpen && game.P.gold==368 && Ore==16 && auctionNote.Contains("3,600"),"auction paid once");
            yield return RightArrow;
            yield return Z;
            yield return RightArrow;
            yield return DownArrow;
            yield return RightArrow;
            Verify(auctionTab==AuctionTab.Post && auctionFocus==AuctionFocus.Price && auctionCount==2 && auctionPrice==10 && auctionQuote.Net==20 && !auctionQuote.WillSell,"consignment repriced");
            yield return Z;
            Verify(auctionTab==AuctionTab.Mine && auctionBook.Orders.Count==1 && Ore==14 && game.P.gold==368,"escrow stored");
            CheckSaved();
            yield return Z;
            yield return Escape;
            Verify(!AuctionDialogOpen && auctionBook.Orders.Count==1 && Ore==14,"withdrawal cancel");
            yield return Z;
            yield return Z;
            Verify(!AuctionDialogOpen && auctionBook.Orders.Count==0 && Ore==16 && game.P.gold==368,"withdrawal restores item count");
            yield return Escape;
            yield return B;
            foreach(var id in new[]{"watchman_blade","scout_jacket","watch_charm","pit_shoulders"})
            {
                var targetIndex=Enumerable.Range(0,shop.Rows.Count).First(i=>shop.Rows[i].Item==id);
                for(int i=shop.Index;i<targetIndex;i++)yield return RightArrow;
                yield return Z;
                Verify(shop.Reviewing && shop.Selected.Item==id,"buy equipment "+id);
                yield return Z;
            }
            yield return Escape;
            yield return B;
            yield return RightArrow;
            Verify(game.P.gold==49 && shop.Maximum==2 && shop.Selected.Available==3,"budget tighter than stock");
            yield return Z;
            yield return UpArrow;
            Verify(shop.Quantity==2 && shop.After.gold==9 && game.P.gold==49,"maximum limited by funds");
            yield return Z;
            yield return Z;
            Verify(!ShopDialogOpen && game.P.gold==9 && shop.Selected.Available==1 && shop.Maximum==0,"insufficient funds refused");
            yield return Escape;
            CheckSaved();
            File.WriteAllText(SnapshotFile,ProfileCodec.Encode(game.P));
        }
    }
}
