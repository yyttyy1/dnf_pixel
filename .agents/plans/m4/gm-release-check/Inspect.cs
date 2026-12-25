using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

public static class Inspect
{
    const string Town = "DnfPixel.Adventure.M4Game", Campaign = "DnfPixel.Adventure.Campaign";
    const string Gm = "DnfPixel.Adventure.CampaignGm", Memory = "DnfPixel.Progression.GmMemoryStore";
    const string Disk = "DnfPixel.Progression.ProfileStorage";

    static void Check(bool ok, string reason)
    {
        if (!ok) throw new InvalidOperationException(reason);
    }

    static bool Protected(MethodReference call)
    {
        string owner = call.DeclaringType.FullName;
        return owner == Disk && call.Name == ".ctor" || owner == "UnityEngine.PlayerPrefs" ||
            owner == "UnityEngine.Application" && call.Name.EndsWith("Path") ||
            owner == "System.Environment" && (call.Name == "GetFolderPath" || call.Name == "GetCommandLineArgs") ||
            owner == "System.IO.File" || owner == "System.IO.FileInfo" || owner == "System.IO.Directory" ||
            owner == "System.IO.DirectoryInfo" || owner == "System.IO.FileStream" ||
            owner == "System.IO.StreamReader" || owner == "System.IO.StreamWriter";
    }

    public static void Assembly(string file, bool dev)
    {
        using var dll = AssemblyDefinition.ReadAssembly(file);
        var module = dll.MainModule;
        var town = module.GetType(Town);
        var campaign = module.GetType(Campaign);
        Check(town != null && campaign != null, "Not the campaign runtime");
        bool Calls(TypeDefinition owner, string name, string target, string method)
        {
            return owner.Methods.Where(m => m.Name == name && m.HasBody).SelectMany(m => m.Body.Instructions)
                .Any(i => i.Operand is MethodReference c && c.DeclaringType.FullName == target && c.Name == method);
        }
        Check(Calls(campaign, ".ctor", Disk, ".ctor") != dev, "Campaign disk constructor mismatch");
        Check(Calls(campaign, ".ctor", Memory, ".ctor") == dev, "Campaign memory constructor mismatch");
        foreach (string name in new[]{Gm, Memory, "DnfPixel.Adventure.GmPreview"})
            Check((module.GetType(name) != null) == dev, name + " presence mismatch");
        Check(Calls(town, "Awake", Gm, ".ctor") == dev, "Awake -> GM");
        Check(Calls(town, "OnGUI", Town, "DrawGm") == dev, "OnGUI -> DrawGm");
        Check(Calls(town, "Update", Town, "GmFrame") == dev, "Update -> GmFrame");
        Check(Calls(town, "TownHud", Town, "OpenGm") == dev, "TownHud -> OpenGm");
        Check(Calls(town, "DrawGm", Town, "DrawGmActions") == dev, "DrawGm -> DrawGmActions");
        if (dev)
        {
            // Include compiler-generated nested delegates used by the confirmation buttons.
            var commands = module.GetTypes().Where(t => t == town || t.FullName.StartsWith(Town + "/"))
                .SelectMany(t => t.Methods).Where(m => m.HasBody).SelectMany(m => m.Body.Instructions)
                .Select(i => i.Operand).OfType<MethodReference>().Where(c => c.DeclaringType.FullName == Gm)
                .Select(c => c.Name).ToArray();
            foreach (var action in new[]{"Jump", "Preview", "SetLevel", "Give", "ToggleDiscovery", "Reset"})
                Check(commands.Contains(action), "Unwired HUD command: " + action);
            foreach (var type in module.GetTypes().Where(t => t.FullName != Disk && t.FullName != "DnfPixel.Input.InputSettingsStore"))
            foreach (var method in type.Methods.Where(m => m.HasBody))
            foreach (var i in method.Body.Instructions)
            {
                if (!(i.Operand is MethodReference call)) continue;
                if (call.DeclaringType.FullName == Town && call.Name == "get_DataFolder" ||
                    type == town && call.DeclaringType.FullName == "DnfPixel.Input.InputSettingsStore" ||
                    Protected(call) && !(type == town && method.Name == "get_DataFolder"))
                    throw new InvalidOperationException($"Unexpected I/O edge {method.FullName} -> {call.FullName}");
            }
            Console.WriteLine("PASS six HUD commands present; no direct profile or keybinding path from M4Game");
        }
        Console.WriteLine($"PASS IL {file}: GM and memory store {(dev ? "present" : "absent")}; Awake, Update, OnGUI, Campaign.ctor");
    }

    // Replace each direct disk operation with a stack-compatible, throwing method in the TEST DLL only.
    // Preserves instruction size and branch targets; no real storage API gets called by the probe.
    public static void Instrument(string source, string target)
    {
        using var dll = AssemblyDefinition.ReadAssembly(source);
        var module = dll.MainModule;
        var probe = module.GetType("MemoryProbe");
        var block = probe.Methods.Single(m => m.Name == "Block");
        int count = 0;
        foreach (var method in module.GetTypes().SelectMany(t => t.Methods).Where(m => m.HasBody).ToArray())
        foreach (var op in method.Body.Instructions)
        {
            if (!(op.Operand is MethodReference call) || !Protected(call)) continue;
            bool ctor = op.OpCode == OpCodes.Newobj;
            Check(ctor || op.OpCode == OpCodes.Call || op.OpCode == OpCodes.Callvirt, "Unexpected I/O instruction " + op);
            var stub = new MethodDefinition("Trap" + ++count, MethodAttributes.Public | MethodAttributes.Static,
                ctor ? call.DeclaringType : call.ReturnType);
            if (!ctor && call.HasThis) stub.Parameters.Add(new ParameterDefinition(call.DeclaringType));
            foreach (var arg in call.Parameters) stub.Parameters.Add(new ParameterDefinition(arg.ParameterType));
            probe.Methods.Add(stub);
            var il = stub.Body.GetILProcessor();
            il.Emit(OpCodes.Call, block);
            il.Emit(OpCodes.Ldnull);
            il.Emit(OpCodes.Throw);
            op.OpCode = OpCodes.Call;
            op.Operand = stub;
        }
        Check(count > 0, "No storage operations found");
        dll.Write(target);
        Console.WriteLine("Guarded external I/O call sites in test DLL: " + count);
    }
}
