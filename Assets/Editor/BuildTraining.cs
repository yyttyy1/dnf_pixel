using System;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace DnfPixel.EditorTools
{
    public static class BuildTraining
    {
        [MenuItem("DNF Pixel/Build training (Windows x64)")]
        public static void Windows()
        {
            const string path = "Builds/Training/DuskDojo.exe";
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions {
                scenes = new[] { "Assets/Scenes/Main.unity" },
                locationPathName = path,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.None
            });
            if (report.summary.result != BuildResult.Succeeded)
                throw new InvalidOperationException($"Training build: {report.summary.result}");
            Debug.Log($"Training ready: {path} ({report.summary.totalSize} bytes)");
        }
    }
}
