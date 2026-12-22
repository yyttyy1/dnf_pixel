using System;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

namespace DnfPixel.EditorTools
{
    [InitializeOnLoad]
    public static class ConfigureHeroAnimator
    {
        const string Root = "Assets/Art/Characters/Swordsman/";
        const string Target = "CompositePreview_NotSeparated";
        static ConfigureHeroAnimator() { EditorApplication.update += TryInstall; }

        static void TryInstall()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling || EditorApplication.isUpdating) return;
            if (AssetDatabase.LoadAssetAtPath<GameObject>(Root + "Hero.prefab") == null) return;
            EditorApplication.update -= TryInstall;
            var existing = AssetDatabase.LoadAssetAtPath<AnimationClip>(Root + "HeroIdle.anim");
            var controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(Root + "Hero.controller");
            if (controller != null && controller.layers.Length > 0 && existing != null &&
                AnimationUtility.GetObjectReferenceCurveBindings(existing).Length > 0) return;
            try { Install(); }
            catch (Exception exception) { Debug.LogException(exception); }
        }

        static Sprite Frame(string name)
        {
            var path = Root + "IdleV2/" + name + ".png";
            var sprite = AssetDatabase.LoadAssetAtPath<Sprite>(path);
            if (sprite == null) throw new Exception("Missing idle sprite: " + path);
            return sprite;
        }

        [MenuItem("DNF Pixel/Install hero Animator")]
        public static void Install()
        {
            // Original shoulder breathing plus a brief synchronized blink.
            float[] times = { 0f, 0.7f, 0.88f, 1.28f, 1.35f, 1.46f, 1.68f };
            var keys = new ObjectReferenceKeyframe[times.Length];
            for (int i = 0; i < keys.Length; i++)
                keys[i] = new ObjectReferenceKeyframe { time = times[i], value = Frame($"hero_idle_{i % 6}") };
            var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(Root + "HeroIdle.anim");
            if (clip == null) { clip = new AnimationClip(); AssetDatabase.CreateAsset(clip, Root + "HeroIdle.anim"); }
            clip.frameRate = 100;
            var binding = EditorCurveBinding.PPtrCurve(Target, typeof(SpriteRenderer), "m_Sprite");
            AnimationUtility.SetObjectReferenceCurve(clip, binding, keys);
            var settings = AnimationUtility.GetAnimationClipSettings(clip);
            settings.stopTime = 1.68f;
            settings.loopTime = true;
            AnimationUtility.SetAnimationClipSettings(clip, settings);
            var controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(Root + "Hero.controller");
            if (controller == null) controller = AnimatorController.CreateAnimatorControllerAtPath(Root + "Hero.controller");
            if (controller.layers.Length == 0) controller.AddLayer("Base Layer");
            var machine = controller.layers[0].stateMachine;
            AnimatorState idle = null;
            foreach (var child in machine.states)
                if (child.state.name == "Idle") { idle = child.state; break; }
            if (idle == null) idle = machine.AddState("Idle");
            idle.motion = clip;
            machine.defaultState = idle;
            EditorUtility.SetDirty(idle);
            EditorUtility.SetDirty(machine);
            EditorUtility.SetDirty(clip);
            EditorUtility.SetDirty(controller);
            var hero = PrefabUtility.LoadPrefabContents(Root + "Hero.prefab");
            try
            {
                var old = hero.GetComponent<DnfPixel.Characters.HeroIdle>();
                if (old != null) UnityEngine.Object.DestroyImmediate(old);
                var animator = hero.GetComponent<Animator>() ?? hero.AddComponent<Animator>();
                animator.runtimeAnimatorController = controller;
                PrefabUtility.SaveAsPrefabAsset(hero, Root + "Hero.prefab");
            }
            finally { PrefabUtility.UnloadPrefabContents(hero); }
            foreach (var old in UnityEngine.Object.FindObjectsOfType<DnfPixel.Characters.HeroIdle>())
            {
                var go = old.gameObject;
                if (go.transform.Find(Target) == null) continue;
                UnityEngine.Object.DestroyImmediate(old);
                var animator = go.GetComponent<Animator>() ?? go.AddComponent<Animator>();
                animator.runtimeAnimatorController = controller;
                UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(go.scene);
            }
            AssetDatabase.SaveAssets();
            Debug.Log("Hero Idle: six-frame shoulder breathing and blink, 1.68s loop. Scene not auto-saved.");
        }
    }
}
