using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace LunarAurora.Editor
{
    /// <summary>
    /// Builds the standalone Windows Kiosk executable from MainKioskScene.unity without regenerating it.
    /// Scene generation is explicitly triggered via PanchaRathasSceneBuilder.BuildCompoundScene.
    /// Runs in "No-SRD simulation mode" unless SRDisplayUnityPlugin is installed & SRDISPLAY_SDK_PRESENT defined.
    /// </summary>
    public class BuildScript
    {
        private const string SRD_DEFINE = "SRDISPLAY_SDK_PRESENT";
        private const string SCENE_PATH = "Assets/Scenes/MainKioskScene.unity";

        [MenuItem("Lunar Aurora/Check SRDisplay Define Status")]
        public static void CheckSrdDefineStatus()
        {
            string currentDefines = PlayerSettings.GetScriptingDefineSymbols(NamedBuildTarget.Standalone);
            bool hasDefine = currentDefines.Split(';').Contains(SRD_DEFINE);
            Debug.Log(hasDefine
                ? "[BuildScript] SRDISPLAY_SDK_PRESENT is currently defined in Player Settings."
                : "[BuildScript] No-SRD simulation mode: SRDISPLAY_SDK_PRESENT is NOT defined. See docs/sony_srd_integration_todo.md.");
        }

        [MenuItem("Lunar Aurora/Build Kiosk Standalone EXE")]
        public static void BuildStandaloneWindows()
        {
            Debug.Log("[BuildScript] Starting Standalone Windows Build (opening existing scene; No-SRD simulation mode)...");
            CheckSrdDefineStatus();

            string fullScenePath = Path.Combine(Application.dataPath, "Scenes", "MainKioskScene.unity");
            if (!File.Exists(fullScenePath))
            {
                throw new FileNotFoundException(
                    $"Missing {SCENE_PATH}. Run PanchaRathasSceneBuilder.BuildCompoundScene first."
                );
            }

            UnityEditor.SceneManagement.EditorSceneManager.OpenScene(
                SCENE_PATH,
                UnityEditor.SceneManagement.OpenSceneMode.Single
            );
            Debug.Log($"[BuildScript] Opened existing scene without regenerating: {SCENE_PATH}");

            string buildDir = Path.Combine(Application.dataPath, "..", "Builds", "Windows_SonySRDisplay");
            if (Directory.Exists(buildDir))
            {
                Directory.Delete(buildDir, true);
            }
            Directory.CreateDirectory(buildDir);

            string exePath = Path.Combine(buildDir, "LunarAurora_Kiosk.exe");

            QualitySettings.vSyncCount = 0;
            PlayerSettings.defaultScreenWidth = 3840;
            PlayerSettings.defaultScreenHeight = 2160;
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            PlayerSettings.resizableWindow = true;
            PlayerSettings.runInBackground = true;
            PlayerSettings.productName = "Lunar Aurora - Pancha Rathas Kiosk";
            PlayerSettings.companyName = "Team Lunar Aurora";
            PlayerSettings.insecureHttpOption = InsecureHttpOption.AlwaysAllowed;

            BuildPlayerOptions buildPlayerOptions = new BuildPlayerOptions
            {
                scenes = new string[] { SCENE_PATH },
                locationPathName = exePath,
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.CleanBuildCache
            };

            BuildReport report = BuildPipeline.BuildPlayer(buildPlayerOptions);
            BuildSummary summary = report.summary;

            if (summary.result == BuildResult.Succeeded)
            {
                Debug.Log($"[BuildScript] Build SUCCESS! Output: {exePath} ({summary.totalSize / (1024 * 1024):F1} MB, errors={summary.totalErrors}, warnings={summary.totalWarnings})");
            }
            else
            {
                Debug.LogError($"[BuildScript] Build FAILED ({summary.result}) with {summary.totalErrors} errors.");
                if (Application.isBatchMode) EditorApplication.Exit(1);
            }
        }
    }
}
