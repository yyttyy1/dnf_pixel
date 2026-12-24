using System;
using System.Collections.Generic;
using DnfPixel.Adventure;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace DnfPixel.EditorTools
{
    public static class BuildCombatSlice
    {
        private const string ScenePath = "Assets/Scenes/CombatSlice.unity";
        private const string BuildPath = "Builds/CombatSlice/TrialMountain.exe";

        [MenuItem("DNF Pixel/Create combat slice scene")]
        public static void CreateScene()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var cameraObject = new GameObject("Combat Slice Camera");
            cameraObject.tag = "MainCamera";
            cameraObject.transform.position = new Vector3(0, 0, -10);
            var camera = cameraObject.AddComponent<Camera>();
            camera.orthographic = true;
            camera.orthographicSize = 10.5f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color32(21, 20, 32, 255);
            cameraObject.AddComponent<AudioListener>();

            var game = cameraObject.AddComponent<CombatSliceGame>();
            game.Configure(
                AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Data/CombatConfig.json"),
                AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Art/Characters/Swordsman/Hero.prefab"),
                AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Art/Training/DuskDojo.png"),
                AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Art/Training/TrainingDummy.png"));

            EditorSceneManager.SaveScene(scene, ScenePath);
            EnsureInBuildSettings();
            AssetDatabase.SaveAssets();
            Debug.Log($"Combat slice scene ready: {ScenePath}");
        }

        [MenuItem("DNF Pixel/Build combat slice (Windows x64)")]
        public static void Windows()
        {
            if (!AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath)) CreateScene();
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { ScenePath },
                locationPathName = BuildPath,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.None
            });
            if (report.summary.result != BuildResult.Succeeded)
                throw new InvalidOperationException($"Combat slice build: {report.summary.result}");
            Debug.Log($"Combat slice ready: {BuildPath} ({report.summary.totalSize} bytes)");
        }

        private static void EnsureInBuildSettings()
        {
            var scenes = new List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);
            if (scenes.Exists(item => item.path == ScenePath)) return;
            scenes.Insert(0, new EditorBuildSettingsScene(ScenePath, true));
            EditorBuildSettings.scenes = scenes.ToArray();
        }
    }
}
