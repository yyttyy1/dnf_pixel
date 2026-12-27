// Empty metadata tables only. No Unity files, executable code or Editor evidence.
using System;
using System.IO;
using Mono.Cecil;

static class Fixture
{
    static void Main(string[] paths)
    {
        foreach (string path in paths)
        {
            var name = Path.GetFileNameWithoutExtension(path);
            var version = new Version(0, 0, 0, 0);
            using (var file = AssemblyDefinition.CreateAssembly(new AssemblyNameDefinition(name, version),
                       name + ".dll", ModuleKind.Dll))
            {
                if (name == "DnfPixel.Campaign")
                    file.MainModule.AssemblyReferences.Add(new AssemblyNameReference("DnfPixel.Characters", version));
                file.Write(path);
            }
        }
    }
}
