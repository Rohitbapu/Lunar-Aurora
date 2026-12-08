using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEngine;

namespace LunarAurora.Editor
{
    /// <summary>
    /// Ensures a fresh clone without the proprietary gitignored Sony SRDisplayUnityPlugin compiles cleanly
    /// in No-SRD simulation mode, while automatically enabling SRDISPLAY_SDK_PRESENT whenever the plugin is imported.
    /// </summary>
    [InitializeOnLoad]
    public class SRDisplayDefineGuard : AssetPostprocessor
    {
        private const string SrdDefine = "SRDISPLAY_SDK_PRESENT";

        static SRDisplayDefineGuard()
        {
            EnsureDefinesSynced();
        }

        static void OnPostprocessAllAssets(
            string[] importedAssets,
            string[] deletedAssets,
            string[] movedAssets,
            string[] movedFromAssetPaths)
        {
            EnsureDefinesSynced();
        }

        public static bool IsPluginPresent()
        {
            string v26Path = Path.Combine(Application.dataPath, "SRDisplayUnityPlugin", "Runtime", "SRDManager.cs");
            string legacyPath = Path.Combine(Application.dataPath, "SRDisplayUnityPlugin", "Runtime", "Scripts", "SRDManager.cs");
            return File.Exists(v26Path) || File.Exists(legacyPath);
        }

        [MenuItem("Lunar Aurora/Sync SRDisplay Define Guard")]
        public static void EnsureDefinesSynced()
        {
            bool pluginPresent = IsPluginPresent();
            string rawDefines = PlayerSettings.GetScriptingDefineSymbols(NamedBuildTarget.Standalone) ?? string.Empty;
            List<string> tokens = rawDefines
                .Split(';')
                .Select(t => t.Trim())
                .Where(t => !string.IsNullOrEmpty(t))
                .Distinct()
                .ToList();

            bool currentlyHas = tokens.Contains(SrdDefine);
            if (pluginPresent && !currentlyHas)
            {
                tokens.Add(SrdDefine);
                string nextDefines = string.Join(";", tokens);
                PlayerSettings.SetScriptingDefineSymbols(NamedBuildTarget.Standalone, nextDefines);
                Debug.Log($"[SRDisplayDefineGuard] Sony SRDisplay plugin detected -> added {SrdDefine} ({nextDefines}).");
            }
            else if (!pluginPresent && currentlyHas)
            {
                tokens.RemoveAll(t => t == SrdDefine);
                string nextDefines = string.Join(";", tokens);
                PlayerSettings.SetScriptingDefineSymbols(NamedBuildTarget.Standalone, nextDefines);
                Debug.Log($"[SRDisplayDefineGuard] Sony SRDisplay plugin absent -> removed {SrdDefine} ({nextDefines}).");
            }
        }
    }
}
