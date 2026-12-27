// Offline only. Read assembly metadata without executing any player's code.
using System;
using System.IO;
using System.Linq;
using Mono.Cecil;

static class ReadRefs
{
    static void Main(string[] args)
    {
        foreach (var path in Directory.GetFiles(args.Single(), "*.dll").OrderBy(x => x))
        using (var file = AssemblyDefinition.ReadAssembly(path))
        {
            if (Path.GetFileName(path) != file.Name.Name + ".dll")
                throw new InvalidDataException("Assembly identity does not match: " + path);
            Console.WriteLine(file.Name.Name + "\t" + string.Join("\t",
                file.MainModule.AssemblyReferences.Select(r => r.Name).OrderBy(x => x)));
        }
    }
}
