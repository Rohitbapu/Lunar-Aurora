# Sony Spatial Reality Display (ELF-SR1) Integration Status & Setup

**Current Repository Status (Stage 8):**
**`SRDisplay SDK v2.6.0 wired cleanly; physical ELF-SR1 hardware not connected so live eye tracking, stereoscopy, and native ELF-SR1 panel frame time remain NOT TESTED / MEASURE ON DEVICE.`**

---

## 1. Installed SDK & Git-Ignore Boundary
- **Plugin Package:** Sony **SRDisplay Unity Plugin `v2.6.0`** (`jp.co.sony.srd`, imported from `srdisplay-unity-plugin_v2.6.0.02120.unitypackage` in Unity `6000.6.9f1`).
- **Official Source URL:** https://xyn.sony.net/en/developer/setup/spatial-reality-display/download-info
- **Proprietary Exclusion (`.gitignore`):** `src/kiosk_unity/Assets/SRDisplayUnityPlugin/` and `src/kiosk_unity/Assets/SRDisplayUnityPlugin.meta` are strictly listed in `.gitignore` and verified via `git check-ignore -v` so zero proprietary Sony binaries or SDK files are ever committed.
- **License Terms:** Governed by Sony's proprietary Spatial Reality Display SDK non-commercial license (**separate commercial licensing required if deployed commercially**), plus BSD-3-Clause `LICENSE.txt` and `NOTICE.txt` (`uHomography` MIT) inside the ignored plugin directory.

---

## 2. Verified Unity Project & Sony Mandatory Settings
All mandatory Sony Spatial Reality Display requirements are enforced by [`BuildScript.cs`](../src/kiosk_unity/Assets/Editor/BuildScript.cs) and [`SRDisplayDefineGuard.cs`](../src/kiosk_unity/Assets/Editor/SRDisplayDefineGuard.cs):
1. **Fresh-Clone vs SDK-Present Scripting Define Symbols (`SRDisplayDefineGuard.cs`):**
   - **Committed Baseline (`ProjectSettings.asset`):** Stores `UNITY_POST_PROCESSING_STACK_V2` **without** `SRDISPLAY_SDK_PRESENT` so fresh Git clones (where gitignored `Assets/SRDisplayUnityPlugin/` is absent) compile on first open with `0` errors and `0` missing-prefab warnings in **`No-SRD simulation mode`**.
   - **Auto-Enable on Plugin Import (`[InitializeOnLoad]` + `AssetPostprocessor`):** When a local workstation imports `srdisplay-unity-plugin_v2.6.0.02120.unitypackage`, `SRDisplayDefineGuard.EnsureDefinesSynced()` checks for `Assets/SRDisplayUnityPlugin/Runtime/SRDManager.cs` (or `Runtime/Scripts/SRDManager.cs`), automatically appends `SRDISPLAY_SDK_PRESENT` to `Standalone` defines locally (yielding `UNITY_POST_PROCESSING_STACK_V2;SRDISPLAY_SDK_PRESENT`), and automatically strips it if the plugin folder is removed. *(Before committing local Git changes, keep `SRDISPLAY_SDK_PRESENT` out of `ProjectSettings.asset`.)*
2. **Build Target & Scripting Backend:** `BuildTarget.StandaloneWindows64` (Windows Intel 64-bit) with `ScriptingImplementation.Mono2x` (`Mono`) and `PlayerSettings.insecureHttpOption = InsecureHttpOption.AlwaysAllowed` (LAN plain HTTP).
3. **VSync Disabled (`0`) Across All Quality Levels:** Verified `vSyncCount: 0` on all 6 levels (`Very Low`, `Low`, `Medium`, `High`, `Very High`, `Ultra`) in `ProjectSettings/QualitySettings.asset`.
4. **Render Pipeline Alignment:** `ProjectSettings/GraphicsSettings.asset` uses **Built-in Render Pipeline** (`m_CustomRenderPipeline: {fileID: 0}`) with `com.unity.postprocessing` `3.5.4` (`PostProcessLayer` / `PostProcessVolume`), matching `SRDHelper.RenderPipelineType.BRP` (note: plugin `Samples/` target URP and are unused in `MainKioskScene.unity`).
5. **Graceful No-Display Behavior (`SRDProjectSettings`):** `EnsureSrdProjectSettings()` configures `Assets/SRDisplayUnityPlugin/Resources/SRDProjectSettings.asset` with `RunWithoutSpatialRealityDisplay = false` and `BehaviorWhenNoSRDisplay = BehaviorOptionWhenNoSRDisplay.RunWithDisabled`, allowing hardware auto-activation when ELF-SR1 is present and clean fallback to **`No-SRD simulation mode`** when disconnected or runtime is absent.

---

## 3. Wired Scene Architecture & Exact SDK Symbols
All Unity SDK references live behind `#if SRDISPLAY_SDK_PRESENT` using exact symbols read from `Assets/SRDisplayUnityPlugin/Runtime/`:
- **`src/kiosk_unity/Assets/Editor/PanchaRathasSceneBuilder.cs` & [`SRDisplaySceneInject.cs`](../src/kiosk_unity/Assets/Editor/SRDisplaySceneInject.cs):**
  - `MainKioskScene.unity` stores zero references to `Assets/SRDisplayUnityPlugin/Runtime/Prefabs/SRDisplayManager.prefab` on disk so clean clones have zero missing-prefab warnings. At player build or Play-mode time (`IProcessSceneWithReport`), `SRDisplaySceneInject` instantiates `SRDisplayManager.prefab` (`SRD.Core.SRDManager`) cleanly whenever `SRDISPLAY_SDK_PRESENT` is active (`IsSRRenderingActive = true`, `IsSpatialClippingActive = true`, `IsCrosstalkCorrectionActive = true`, `IsHighImageQualityMode = true`, keeping `CompoundOrbitCamera` as sole active `AudioListener`).
  - Measures compound mesh bounds against Sony `DefaultBodyBounds` (`0.3442 m x 0.1369 m x 0.1369 m`):
    - **5 Rathas + 3 Animals (`MonumentsBounds`):** `30.51 m x 11.00 m x 41.73 m` (centered `(1.43, 5.55, -12.54)`)
    - **With OSM Fence (`FenceTotalBounds`):** `89.40 m x 11.08 m x 109.77 m`
    - **Isotropic Overview Scale (`ComputedOverviewScale`):** `341.4:1` (`SRDViewSpaceScale`), scaled dynamically (`[15.0:1, 1000.0:1]`) as `KioskOrbitCameraController` orbits or flies to individual stops.
- **`src/kiosk_unity/Assets/Scripts/SRDisplayViewerController.cs`:**
  - Evaluates active hardware state in `Start()` (after `SRDManager.Awake()`), queries `SRDManager.GetRuntimeVersion(...)`, binds `Presence/WatcherAnchor` (`watcherTargetTransform`) and `KioskAvatarGuide.visitorFaceTarget`, disables Display 0 fallback `Camera.enabled` when Sony stereo rendering is active, initializes secondary display output via `SRDManager.Init2DView()` / `SRD2DView.DisplayIndex`, and keeps `-nosrd` / CLI overrides functional.
- **`src/kiosk_unity/Assets/Scripts/KioskUIManager.cs` & `KioskOperatorDisplayHUD.cs`:**
  - `KioskUIManager.OnGUI()` skips rendering on Display 0 whenever `srDisplayController.hardwareSdkActive == true` so 2D HUD overlays never contaminate the stereoscopic ELF-SR1 eye views.
  - `KioskOperatorDisplayHUD` mounts a dedicated `ScreenSpaceOverlay` `Canvas` onto secondary monitor `SRD2DView.DisplayIndex` showing live stop selection, LAN sync status, and hotkeys.

---

## 4. Physical ELF-SR1 Verification Steps Remaining (`NOT TESTED / MEASURE ON DEVICE`)
On the target kiosk PC (`Laptop A`) before finals:
1. Install Sony **Spatial Reality Display Settings** runtime from https://xyn.sony.net/en/developer/setup/spatial-reality-display/download-info.
2. Connect Sony ELF-SR1 via HDMI to the discrete NVIDIA GPU and USB 3.2 Gen 1 (or higher), extend Windows displays at **`3840x2160`** and **`100%` Windows Display Scaling**.
3. Verify eye tracking inside Sony **Spatial Reality Display Settings**, then run:
   ```powershell
   .\src\kiosk_unity\Builds\Windows_SonySRDisplay\LunarAurora_Kiosk.exe -backend http://<LAPTOP-B-IP>:8000
   ```
4. Confirm physical 3D lenticular convergence, eye-tracked camera tracking, Display 1 `KioskOperatorDisplayHUD`, and record native ELF-SR1 `3840x2160` stereo frame time (`MEASURE ON DEVICE`).
