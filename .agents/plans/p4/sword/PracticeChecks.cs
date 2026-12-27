using System;
using System.Linq;
using DnfPixel.Adventure;

class PracticeChecks
{
    static void Check(bool valid, string reason)
    {
        if (!valid) throw new Exception(reason);
    }

    static void Wait(SwordYard r, int ms, int axis = 0)
    {
        while (ms > 0)
        {
            int n = Math.Min(ms, 25);
            r.Advance(n / 1000f, axis);
            ms -= n;
        }
    }

    public static void Main()
    {
        for (int i = 0; i < SwordYard.Book.Length; ++i)
        {
            var r = new SwordYard { Focus = 100 };
            r.Equip(1, i);
            Check(r.Slots[0] == 0 && r.Slots.Distinct().Count() == 7, "duplicate slot");
            r.Request(i == 0 ? 0 : 1);
            Wait(r, 1050);
            Check(r.Best == SwordYard.Book[i].Hits && r.Active == -1, "bad hit count: " + i);
            Check(r.Focus == (i == 9 ? 50 : 100), "cost: " + i);
        }
        var yard = new SwordYard();
        yard.Request(6);
        Wait(yard, 250);
        Check(yard.Active == -1 && yard.Focus == 25 && yard.Cool[9] == 0, "empty sword charge");
        yard.Request(2);
        Wait(yard, 175);
        Check(yard.Launch > 0, "lift");
        yard.Request(4);
        Wait(yard, 345);
        Check(yard.Last == 60 && yard.Combo == 3, "queued air hit");
        yard.Request(3);
        Wait(yard, 410);
        Check(yard.Launch == 0 && yard.Last == 150, "descending finisher");
        yard.Request(1);
        Wait(yard, 425);
        yard.Request(6);
        Wait(yard, 800);
        yard.Request(0);
        Wait(yard, 260);
        Check(yard.Combo == 12 && yard.Medal, "12-hit route");
        Console.WriteLine("S F D A H X: " + yard.Combo + " hits / " + yard.Damage + " damage");
        Wait(yard, 1400);
        Check(yard.Combo == 0 && yard.Best == 12 && yard.Medal, "chain timeout");
        var distance = new SwordYard();
        Wait(distance, 1100, -1);
        distance.Request(0);
        Wait(distance, 500);
        Check(distance.Damage == 0 && distance.Focus == 25, "missed slash");
        distance.Request(5);
        Wait(distance, 450);
        Check(distance.Active == -1 && distance.Wave > 0 && distance.Damage == 0, "projectile persists");
        Wait(distance, 250);
        Check(distance.Best == 1 && distance.Wave == 0, "projectile hit");
        distance.Request(5);
        Wait(distance, 700);
        Check(distance.Damage == 85, "cooldown bypass");
        Wait(distance, 2100, 1);
        distance.Request(1);
        Wait(distance, 550);
        Check(distance.Facing == -1 && distance.Damage == 171, "cross behind, dash back");
        Console.WriteLine("PASS: all 10 skills / slot swap / cost / air / cancel / release / timeout / retreat / cooldown");
    }
}
