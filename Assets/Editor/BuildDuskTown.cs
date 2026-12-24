using System;
using System.Collections.Generic;
using DnfPixel.Adventure;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DnfPixel.EditorTools
{
    public static class BuildDuskTown
    {
        private const string ScenePath = "Assets/Scenes/DuskTown.unity";
        private const string BuildPath = "Builds/DuskTown/DnfPixelM3.exe";
        private const string Art = "Assets/Art/World/DuskTown/";

        [MenuItem("DNF Pixel/Create dusk town scene")]
        public static void CreateScene()
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var cameraObject = new GameObject("Dusk Town Camera");
            cameraObject.tag = "MainCamera";
            cameraObject.transform.position = new Vector3(0, 0, -10);
            var camera = cameraObject.AddComponent<Camera>();
            camera.orthographic = true;
            camera.orthographicSize = 5.625f;
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color32(30, 50, 49, 255);
            cameraObject.AddComponent<AudioListener>();
            var game = cameraObject.AddComponent<M3TownGame>();
            game.Configure(
                LoadAsset<TextAsset>("Assets/Data/CombatConfig.json"),
                LoadAsset<GameObject>("Assets/Art/Characters/Swordsman/Hero.prefab"),
                LoadAsset<Sprite>("Assets/Art/Training/TrainingDummy.png"),
                LoadAsset<Sprite>(Art + "town_base.png"),
                LoadAsset<Sprite>(Art + "town_bridge_open.png"),
                LoadAsset<Sprite>(Art + "town_clock_stopped.png"),
                LoadAsset<Sprite>(Art + "town_clock_ringing.png"),
                LoadAsset<Sprite>(Art + "town_lamp_gate_on.png"),
                LoadAsset<Sprite>(Art + "town_lamps_all_on.png"),
                LoadAsset<Sprite>(Art + "town_inn_open.png"),
                LoadAsset<Sprite>(Art + "town_lamplighter_rescued.png"),
                LoadAsset<Sprite>(Art + "battle_mountain.png"),
                LoadAsset<Sprite>(Art + "battle_tower.png"));
            EditorSceneManager.SaveScene(scene, ScenePath);
            EnsureInBuildSettings();
            AssetDatabase.SaveAssets();
            Debug.Log("Dusk town scene ready: " + ScenePath);
        }

        private static T LoadAsset<T>(string path) where T : UnityEngine.Object
        {
            var asset = AssetDatabase.LoadAssetAtPath<T>(path);
            if (asset == null) throw new InvalidOperationException("Missing M3 asset: " + path);
            return asset;
        }

        [MenuItem("DNF Pixel/Build dusk town M3 (Windows x64)")]
        public static void Windows()
        {
            if (!AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath)) CreateScene();
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions {
                scenes = new[] { ScenePath },
                locationPathName = BuildPath,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.None,
            });
            if (report.summary.result != BuildResult.Succeeded)
                throw new InvalidOperationException("Dusk town build: " + report.summary.result);
            Debug.Log("Dusk town ready: " + BuildPath + " (" + report.summary.totalSize + " bytes)");
        }

        private static void EnsureInBuildSettings()
        {
            var scenes = new List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);
            if (!scenes.Exists(item => item.path == ScenePath))
                scenes.Insert(0, new EditorBuildSettingsScene(ScenePath, true));
            EditorBuildSettings.scenes = scenes.ToArray();
        }
    }
}
