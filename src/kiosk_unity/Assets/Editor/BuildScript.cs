using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
#if SRDISPLAY_SDK_PRESENT
using SRD.Utils;
#endif

namespace LunarAurora.Editor
{
    /// <summary>
    /// Builds the standalone Windows Kiosk executable from MainKioskScene.unity without regenerating it.
    /// Scene generation is explicitly triggered via PanchaRathasSceneBuilder.BuildCompoundScene.
    /// When SRDISPLAY_SDK_PRESENT is defined with SRDisplayUnityPlugin v2.6.0, builds with Sony hardware
    /// hooks active and BehaviorWhenNoSRDisplay=RunWithDisabled fallback to No-SRD simulation mode.
    /// </summary>
    public class BuildScript
    {
        private const string SRD_DEFINE = "SRDISPLAY_SDK_PRESENT";
        private const string SCENE_PATH = "Assets/Scenes/MainKioskScene.unity";
        private const string SRD_SETTINGS_ASSET_PATH = "Assets/SRDisplayUnityPlugin/Resources/SRDProjectSettings.asset";

        [MenuItem("Lunar Aurora/Check SRDisplay Define Status")]
        public static void CheckSrdDefineStatus()
        {
            SRDisplayDefineGuard.EnsureDefinesSynced();
            string currentDefines = PlayerSettings.GetScriptingDefineSymbols(NamedBuildTarget.Standalone);
            bool hasDefine = currentDefines.Split(';').Contains(SRD_DEFINE);
            var backend = PlayerSettings.GetScriptingBackend(NamedBuildTarget.Standalone);
            var arch = PlayerSettings.GetArchitecture(NamedBuildTarget.Standalone);
            Debug.Log(hasDefine
                ? $"[BuildScript] SRDISPLAY_SDK_PRESENT is defined | Defines={currentDefines} | Backend={backend} | Arch={arch}"
                : $"[BuildScript] No-SRD simulation mode: SRDISPLAY_SDK_PRESENT is NOT defined | Backend={backend} | Arch={arch}. See docs/sony_srd_integration_todo.md.");
            ConfigureSrdAndPlayerSettings();
        }

        public static void ConfigureSrdAndPlayerSettings()
        {
            // Sony mandatory Player / Quality settings
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Standalone, ScriptingImplementation.Mono2x);

            int savedLevel = QualitySettings.GetQualityLevel();
            string[] names = QualitySettings.names;
            bool allVsyncZero = true;
            for (int i = 0; i < names.Length; i++)
            {
                QualitySettings.SetQualityLevel(i, false);
                if (QualitySettings.vSyncCount != 0)
                {
                    QualitySettings.vSyncCount = 0;
                }
                allVsyncZero &= (QualitySettings.vSyncCount == 0);
            }
            QualitySettings.SetQualityLevel(savedLevel, false);

#if SRDISPLAY_SDK_PRESENT
            string dir = Path.GetDirectoryName(SRD_SETTINGS_ASSET_PATH);
            if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);

            SRDProjectSettings srdSettings = AssetDatabase.LoadAssetAtPath<SRDProjectSettings>(SRD_SETTINGS_ASSET_PATH);
            if (srdSettings == null)
            {
                srdSettings = ScriptableObject.CreateInstance<SRDProjectSettings>();
                srdSettings.RunWithoutSpatialRealityDisplay = false;
                srdSettings.BehaviorWhenNoSRDisplay = SRDProjectSettings.BehaviorOptionWhenNoSRDisplay.RunWithDisabled;
                srdSettings.MultiDisplayMode = SRDProjectSettings.MultiSRDMode.SingleDisplay;
                srdSettings.NumberOfDisplays = 1;
                srdSettings.PositionChangeTime = 3f;
                AssetDatabase.CreateAsset(srdSettings, SRD_SETTINGS_ASSET_PATH);
            }
            else
            {
                srdSettings.RunWithoutSpatialRealityDisplay = false;
                srdSettings.BehaviorWhenNoSRDisplay = SRDProjectSettings.BehaviorOptionWhenNoSRDisplay.RunWithDisabled;
                srdSettings.MultiDisplayMode = SRDProjectSettings.MultiSRDMode.SingleDisplay;
                EditorUtility.SetDirty(srdSettings);
            }
            AssetDatabase.SaveAssets();
            Debug.Log(
                $"[BuildScript] Sony Requirements Check: ActiveBuildTarget={EditorUserBuildSettings.activeBuildTarget} | " +
                $"ScriptingBackend={PlayerSettings.GetScriptingBackend(NamedBuildTarget.Standalone)} | " +
                $"VSyncCountAllLevelsZero={allVsyncZero} ({names.Length} levels) | " +
                $"RunWithoutSRD={srdSettings.RunWithoutSpatialRealityDisplay} | " +
                $"NoSRDBehavior={srdSettings.BehaviorWhenNoSRDisplay}"
            );
#else
            Debug.Log($"[BuildScript] Quality/Player audit: Backend={PlayerSettings.GetScriptingBackend(NamedBuildTarget.Standalone)}, VSyncCountAllLevelsZero={allVsyncZero}");
#endif
        }

        [MenuItem("Lunar Aurora/Build Kiosk Standalone EXE")]
        public static void BuildStandaloneWindows()
        {
#if SRDISPLAY_SDK_PRESENT
            Debug.Log("[BuildScript] Starting Standalone Windows Build (SRDISPLAY_SDK_PRESENT defined; Sony SRDisplay v2.6.0 wired with No-SRD RunWithDisabled fallback)...");
#else
            Debug.Log("[BuildScript] Starting Standalone Windows Build (opening existing scene; No-SRD simulation mode)...");
#endif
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
