using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

public static class BuildCampaign
{
    static void Audio(string id, int channels, int frames)
    {
        var path = "Assets/Resources/CampaignSounds/" + id + ".wav";
        var clip = AssetDatabase.LoadAssetAtPath<AudioClip>(path);
        if (!clip || clip.frequency != 48000 || clip.channels != channels || clip.samples != frames)
            throw new InvalidOperationException("Unexpected import: " + path);
        Debug.Log("M4 imported: " + id + " " + clip.channels + " " + clip.samples + " " + clip.frequency);
    }

    [MenuItem("DnfPixel/Build Campaign (Windows)")]
    public static void Build()
    {
        var project = Directory.GetParent(Application.dataPath);
        var output = Path.Combine(project.FullName, "Builds", "Campaign", "Campaign.exe");
        Directory.CreateDirectory(Path.GetDirectoryName(output));
        P31ValidateAudio();
        var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions {
            scenes = new[] { "Assets/Scenes/Campaign.unity" }, locationPathName = output,
            target = BuildTarget.StandaloneWindows64, options = BuildOptions.None
        });
        if (report.summary.result != BuildResult.Succeeded) throw new Exception("Build: " + report.summary.result);
        Debug.Log("M4 player ready: " + output);
    }
    public static void P31ValidateAudio()
    {
        Audio("Ascended", 1, 22800);
        Audio("Bell", 1, 22032);
        Audio("boss", 2, 3456000);
        Audio("BreakFailed", 1, 10944);
        Audio("BreakSuccess", 1, 16608);
        Audio("CraftSuccess", 1, 17328);
        Audio("Defeat", 1, 25632);
        Audio("DeliverySuccess", 1, 12048);
        Audio("EnemyShieldBlock", 1, 9264);
        Audio("Evade", 1, 7008);
        Audio("field", 2, 3840000);
        Audio("Hit", 1, 8256);
        Audio("Hurt", 1, 11376);
        Audio("Loadout", 1, 8352);
        Audio("Perfect", 1, 15504);
        Audio("Phase", 1, 13632);
        Audio("PlayerBlock", 1, 8256);
        Audio("PracticeMiss", 1, 6096);
        Audio("PracticePass", 1, 7728);
        Audio("RepairBridge", 1, 14736);
        Audio("RepairClock", 1, 20016);
        Audio("RepairSuccess", 1, 11472);
        Audio("Rescue", 1, 20976);
        Audio("Resolved", 1, 10368);
        Audio("Rest", 1, 16416);
        Audio("RoomClear", 1, 24624);
        Audio("Saved", 1, 6816);
        Audio("Swing", 1, 7776);
        Audio("town", 2, 4608000);
        Audio("TrialFailure", 1, 24528);
        Audio("TrialMark", 1, 7824);
        Audio("TrialOpen", 1, 9024);
        Audio("TrialPulseWarning", 1, 11952);
        Audio("TrialStage", 1, 9936);
        Audio("TrialVictory", 1, 29712);
        Audio("UiCancel", 1, 4896);
        Audio("UiConfirm", 1, 3744);
        Audio("UiError", 1, 9024);
        Audio("UiPreview", 1, 7536);
        Audio("WallStun", 1, 11616);
        Audio("Warning", 1, 9312);
        Audio("WarningArc", 1, 9504);
        Audio("WarningFlash", 1, 5568);
        Audio("WarningHeavy", 1, 10560);
        Audio("WarningRing", 1, 12576);
        Audio("WarningShot", 1, 7872);
        Audio("WarningWall", 1, 10128);
    }
}
