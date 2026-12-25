// A swallowed disk read is still a violation. The test harness must see all four attempts.
using System;
using System.IO;
using DnfPixel.Progression;

public static class MemoryProbe
{
    static int attempts;
    public static void Block() { ++attempts; throw new InvalidOperationException("disk access"); }
    public static void Run(string oldPath)
    {
        try { File.Exists(oldPath); } catch (InvalidOperationException) {}
        try { File.ReadAllText(oldPath); } catch (InvalidOperationException) {}
        try { File.WriteAllText(oldPath, "bad"); } catch (InvalidOperationException) {}
        try { new ProfileStorage(oldPath); } catch (InvalidOperationException) {}
        if (attempts != 4) throw new Exception("I/O guard missed an injected access: " + attempts);
        Console.WriteLine("PASS trapped File.Exists, read, write and ProfileStorage construction, including swallowed exceptions");
    }
}
