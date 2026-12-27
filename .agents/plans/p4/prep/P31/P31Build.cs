// Installed only in a fresh P31 workspace. No menu hook or automatic build.
using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.PackageManager;
using UnityEngine;

public static class P31Build
{
    [Serializable] sealed class Receipt
    {
        public string input, unity, target, backend, guid, result, raw;
        public int options, errors;
    }

    static string Digest(string path)
    {
        using var stream = File.OpenRead(path);
        using var h = SHA256.Create();
        return BitConverter.ToString(h.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
    }

    static void Require(bool ok, string message)
    {
        if (!ok) throw new InvalidDataException(message);
    }

    static void Verify(string root, string manifest)
    {
        foreach (string line in File.ReadLines(manifest))
        {
            var name = line.Substring(66);
            Require(Digest(Path.Combine(root, name)) == line.Substring(0, 64), "Input changed: " + name);
        }
    }

    public static void Build()
    {
        var project = Directory.GetParent(Application.dataPath);
        var run = project.Parent;
        var input = Path.Combine(run.FullName, "prepared.sha256");
        var raw = Path.Combine(run.FullName, "raw");
        var exe = Path.Combine(raw, "Campaign.exe");
        var output = Path.Combine(run.FullName, "editor.json");
        Require(Application.isBatchMode && project.Name == "Project" && run.Name.StartsWith("run-") &&
                run.Parent.Name == "p4-prep-p31" && run.Parent.Parent.Name == "tmp" &&
                run.Parent.Parent.Parent.Name == ".agents" && File.Exists(input), "Use the P31 isolated copy");
        Require(!Directory.Exists(raw) && !File.Exists(output), "Output already exists");
        Require(Application.unityVersion == "2022.3.62f3", "Unexpected Editor version");
        var backend = PlayerSettings.GetScriptingBackend(BuildTargetGroup.Standalone);
        Require(backend == ScriptingImplementation.Mono2x, "Expected Mono");
        Require(!EditorUserBuildSettings.development && !EditorUserBuildSettings.allowDebugging &&
                !EditorUserBuildSettings.connectProfiler && !EditorUserBuildSettings.buildWithDeepProfilingSupport,
                "Development, debugging or profiling enabled");
        foreach (var package in UnityEditor.PackageManager.PackageInfo.GetAllRegisteredPackages())
            Require(package.name != "com.coplaydev.unity-mcp" && package.name != "com.unity.collab-proxy" &&
                    !package.name.StartsWith("com.unity.ide.") && package.source != PackageSource.Embedded &&
                    package.source != PackageSource.Local, "Unexpected editor dependency: " + package.name);
        Require(!AppDomain.CurrentDomain.GetAssemblies().Any(a => a.GetName().Name.StartsWith("MCPForUnity")),
                "MCP still loaded");
        string key = Digest(input);
        Verify(project.FullName, input);
        BuildCampaign.P31ValidateAudio();
        Directory.CreateDirectory(raw);
        var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions {
            scenes = new[] { "Assets/Scenes/Campaign.unity" }, locationPathName = exe,
            target = BuildTarget.StandaloneWindows64, options = BuildOptions.None
        });
        var s = report.summary;
        Require(s.result == BuildResult.Succeeded && s.totalErrors == 0 && s.options == BuildOptions.None &&
                s.platform == BuildTarget.StandaloneWindows64 && Path.GetFullPath(s.outputPath) == exe && File.Exists(exe),
                "Expected a successful non-development Win64 build");
        Verify(project.FullName, input);
        Require(key == Digest(input), "Manifest changed");
        var list = Path.Combine(run.FullName, "raw.sha256");
        var paths = Directory.GetFiles(raw, "*", SearchOption.AllDirectories)
            .Select(p => p.Substring(raw.Length + 1).Replace('\\', '/')).OrderBy(p => p, StringComparer.Ordinal);
        using (var writer = new StreamWriter(list, false, new UTF8Encoding(false)))
            foreach (var p in paths) writer.Write(Digest(Path.Combine(raw, p)) + "  " + p + "\n");
        var receipt = new Receipt { input = key, unity = Application.unityVersion, target = s.platform.ToString(),
            backend = backend.ToString(), guid = s.guid.ToString(), result = s.result.ToString(),
            options = (int)s.options, errors = (int)s.totalErrors, raw = Digest(list) };
        File.WriteAllText(output, JsonUtility.ToJson(receipt, true), new UTF8Encoding(false));
        Debug.Log("P31 Editor receipt SHA-256: " + Digest(output));
    }
}
