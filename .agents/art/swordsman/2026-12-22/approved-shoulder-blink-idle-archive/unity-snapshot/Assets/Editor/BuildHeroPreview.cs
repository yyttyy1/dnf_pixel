using System;
using DnfPixel.Characters;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DnfPixel.EditorTools
{
    public static class BuildHeroPreview
    {
        [MenuItem("DNF Pixel/Build hero idle preview")]
        public static void Build()
        {
            AssetDatabase.Refresh();
            var frames = new Sprite[6];
            for (int i = 0; i < frames.Length; i++)
            {
                string path = $"Assets/Art/Characters/Swordsman/IdleV2/hero_idle_{i}.png";
                var importer = AssetImporter.GetAtPath(path) as TextureImporter;
                if (importer == null) throw new Exception("Missing texture: " + path);
                var settings = new TextureImporterSettings();
                importer.ReadTextureSettings(settings);
                settings.spriteAlignment = (int)SpriteAlignment.BottomCenter;
                settings.spritePivot = new Vector2(0.5f, 0f);
                importer.SetTextureSettings(settings);
                importer.SaveAndReimport();
                frames[i] = AssetDatabase.LoadAssetAtPath<Sprite>(path);
                if (frames[i] == null) throw new Exception("Missing sprite: " + path);
            }
            EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            var camera = new GameObject("Main Camera", typeof(Camera), typeof(AudioListener)).GetComponent<Camera>();
            camera.tag = "MainCamera";
            camera.orthographic = true;
            camera.orthographicSize = 10.5f;
            camera.transform.position = new Vector3(0f, 1.4f, -10f);
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color32(27, 32, 44, 255);
            var hero = new GameObject("Hero");
            string[] slots = { "Head", "Expression", "UpperBody", "LowerBody", "Weapon" };
            foreach (string slot in slots)
            {
                var child = new GameObject(slot);
                child.transform.SetParent(hero.transform, false);
                child.AddComponent<SpriteRenderer>().enabled = false;
            }
            var composite = new GameObject("CompositePreview_NotSeparated");
            composite.transform.SetParent(hero.transform, false);
            var renderer = composite.AddComponent<SpriteRenderer>();
            renderer.sprite = frames[0];
            hero.AddComponent<HeroIdle>().Configure(renderer, frames, new[] { 0.7f, 0.18f, 0.4f, 0.07f, 0.11f, 0.22f });
            const string prefabPath = "Assets/Art/Characters/Swordsman/Hero.prefab";
            PrefabUtility.SaveAsPrefabAsset(hero, prefabPath);
            const string scenePath = "Assets/Scenes/HeroPreview.unity";
            if (!EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), scenePath))
                throw new Exception("Cannot save hero scene");
            AssetDatabase.SaveAssets();
            ConfigureHeroAnimator.Install();
            EditorSceneManager.SaveScene(EditorSceneManager.GetActiveScene(), scenePath);
            Debug.Log("HERO_PREVIEW_OK: six sprites, five reserved slots, shoulder-blink idle, prefab and scene saved");
        }
    }
}
