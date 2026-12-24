using System;
using DnfPixel.Adventure;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace DnfPixel.EditorTools
{
    // Batchmode Play Mode gate used by M3 delivery; normal editing is unaffected.
    [InitializeOnLoad]
    public static class M3PlayModeSmoke
    {
        private const string EnabledKey = "DnfPixel.M3PlayMode.Enabled";
        private const string FailedKey = "DnfPixel.M3PlayMode.Failed";
        private const string FramesKey = "DnfPixel.M3PlayMode.Frames";

        static M3PlayModeSmoke()
        {
            EditorApplication.update += Tick;
            Application.logMessageReceived += OnLog;
        }

        public static void Run()
        {
            SessionState.SetBool(EnabledKey, true);
            SessionState.SetBool(FailedKey, false);
            SessionState.SetInt(FramesKey, 0);
            EditorSceneManager.OpenScene("Assets/Scenes/DuskTown.unity", OpenSceneMode.Single);
            EditorApplication.EnterPlaymode();
        }

        private static void OnLog(string condition, string stackTrace, LogType type)
        {
            if (!SessionState.GetBool(EnabledKey, false)) return;
            if (type == LogType.Error || type == LogType.Exception || type == LogType.Assert)
                SessionState.SetBool(FailedKey, true);
        }

        private static void Tick()
        {
            if (!SessionState.GetBool(EnabledKey, false) || !EditorApplication.isPlaying) return;
            int frames = SessionState.GetInt(FramesKey, 0) + 1;
            SessionState.SetInt(FramesKey, frames);
            if (frames < 180) return;
            var game = UnityEngine.Object.FindObjectOfType<M3TownGame>();
            bool failed = SessionState.GetBool(FailedKey, false);
            SessionState.SetBool(EnabledKey, false);
            if (game == null || failed)
            {
                Debug.LogError("M3_PLAY_MODE_FAIL game=" + (game != null) + " logError=" + failed);
                EditorApplication.Exit(1);
                return;
            }
            Debug.Log("M3_PLAY_MODE_PASS scene=DuskTown mode=" + game.Mode + " profile=" + game.Service.Profile.level);
            EditorApplication.Exit(0);
        }
    }
}
