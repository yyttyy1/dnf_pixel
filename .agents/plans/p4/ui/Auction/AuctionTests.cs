using System;
using System.Linq;
using DnfPixel.Adventure;

static class AuctionTests
{
    internal static void Run()
    {
        // Weighted draws are deterministic. Sweep both seat seed and round independently.
        const int n=40000;
        int[] bins=new int[3], specials=new int[4];
        for(int i=0;i<n;++i)
        {
            int chapter=1+i%4;
            long seed=20261224+i/100;
            long round=i%100;
            int target=AuctionBook.Target(seed,round);
            bins[target-6]++;
            var lots=AuctionBook.Lots(seed,round,chapter,0);
            int rare=lots.Count(x=>x.Rare);
            specials[chapter-1]+=rare;
            if (rare>1 || lots.Length!=target || lots.Any(x=>x.Stock<=0 || x.Chapter>chapter || x.Rare && x.Stock!=1))
                throw new Exception("invalid supply");
            int players=i%10;
            var filled=AuctionBook.Lots(seed,round,chapter,players,true);
            if (filled.Length!=Math.Max(0,target-players) || filled.Any(x=>x.Rare)) throw new Exception("human priority");
        }
        if (Math.Abs(bins[0]-n/4)>n/100 || Math.Abs(bins[1]-n/2)>n/100 || Math.Abs(bins[2]-n/4)>n/100 ||
            specials.Any(x=>Math.Abs(x-n/40)>n/250)) throw new Exception("distribution drift");
        Console.WriteLine($"auction passed: {n}, sizes {string.Join(",",bins)}, rare per chapter {string.Join(",",specials)}");
    }
}
