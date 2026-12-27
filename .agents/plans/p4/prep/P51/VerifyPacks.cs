using System;
using DnfPixel.Adventure;

static class VerifyPacks
{
    static int Main(string[] args)
    {
        var store = new ResidentModStore(args[0]);
        foreach (var pack in store.Packs)
            Console.WriteLine("PASS {0} {1} {2} idle 24", pack.Id, pack.Slot.Resident, pack.Slot.Skin);
        foreach (string issue in store.Issues) Console.WriteLine("REJECT " + issue);
        Console.WriteLine("P51 accepted={0} issues={1}", store.Packs.Count, store.Issues.Count);
        return store.Packs.Count > 0 && store.Issues.Count == 0 ? 0 : 1;
    }
}
