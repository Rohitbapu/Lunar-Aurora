# Accelerator & Technical Report (`docs/ax.md`)

**Project:** Lunar Aurora — Pancha Rathas Interactive 3D Kiosk & WebXR Companion  
**Team:** Lunar Aurora — Ayyappan Ayyanan, Vikrant R M, Rohit Bapu S B (Sethu Institute of Technology)  
**Target Event:** XR Innovation Challenge 2026 (Phase 2 Deadline: Dec 25, 2026 | Finale: Jan 11, 2027)  
**Target Site:** Pancha Rathas Monolithic Complex, Mahabalipuram (`12.6089511° N, 80.1895901° E`, Tamil Nadu, India; UNESCO World Heritage site `1984`, https://whc.unesco.org/en/list/249/)

---

## 1. Current Implementation Status (Stage 8 Sony SRDisplay SDK Wiring & Audit)
1. **Sony SRDisplay SDK v2.6.0 Kiosk Integration ([`src/kiosk_unity/`](../src/kiosk_unity/)):**
   - **SRDisplay SDK v2.6.0 wired cleanly; physical ELF-SR1 hardware not connected so live eye tracking, stereoscopy, and native ELF-SR1 panel frame time remain NOT TESTED / MEASURE ON DEVICE.**
   - Imported Sony `SRDisplayUnityPlugin v2.6.0` (`jp.co.sony.srd`, downloaded from https://xyn.sony.net/en/developer/setup/spatial-reality-display/download-info) locally into `src/kiosk_unity/Assets/SRDisplayUnityPlugin/` (strictly excluded via `.gitignore` — `0` Sony binaries tracked in Git).
   - Compiled and rebuilt [`PanchaRathasSceneBuilder.cs`](../src/kiosk_unity/Assets/Editor/PanchaRathasSceneBuilder.cs) (`MainKioskScene.unity`, **`83,505` triangles** across `14` meshes `< 150,000`, `12` textures `max 2048 px`) and [`LunarAurora_Kiosk.exe`](../src/kiosk_unity/Builds/Windows_SonySRDisplay/LunarAurora_Kiosk.exe) (`138.0 MB`, `0` errors, `9` third-party Sony SDK deprecation/unreachable warnings) in Unity `6000.6.9f1` (`StandaloneWindows64`, `Mono2x`, `vSyncCount=0` across all `6` quality levels, Built-in Render Pipeline).
   - Retains unified continuous sand-and-granite heightfield terrain, OSM `way/103082949` compound perimeter fence, `22` stylised perimeter casuarina trees, 5 rathas + 3 stylised animals (`Lion`, `Elephant`, `Nandi?` `UNVERIFIED`), damped orbit (`6–76°` pitch, `4.2–85 m` zoom), `30 s` idle attract mode, `GUIDED TOUR [T]`, LAN focus sync, offline fallback, and clean `"Reference photo omitted (no standalone archive card)"` metadata on Stop 2 (`Arjuna Ratha`).
2. **Mobile WebXR Companion, Subtitle Parity & Optional Geotag ([`src/frontend_webxr/`](../src/frontend_webxr/), [`src/backend/`](../src/backend/)):**
   - Shared Tamil & Hindi narration strings ([`localized_scripts.py`](../src/backend/app/services/localized_scripts.py)) match pre-cached MP3s and runtime `SessionService` subtitles across all `5` stops + farewells verbatim.
   - [`tour.py`](../src/backend/app/routers/tour.py) & [`session_service.py`](../src/backend/app/services/session_service.py) embed optional WGS-84 **JPEG EXIF GPS IFD (`0x8825`)** metadata on snapshots when browser geolocation (or demo mode) supplies coordinates, and omit it cleanly when denied.
   - Active WebXR dock renders **`3D VIEW`** (`#btn-inspect-3d`); card vision (`SCAN RELIC`, `visionEngine.js`, `train_classifier.py`) stays behind `?vision=1` strictly as an untrained prototype.

---

## 2. XR / SDK Integration
- **Sony ELF-SR1 Spatial Display SDK `v2.6.0` (`SRDisplayViewerController.cs`, `PanchaRathasSceneBuilder.cs`, `KioskOperatorDisplayHUD.cs`, `BuildScript.cs`):**
  - Compiled cleanly with `UNITY_POST_PROCESSING_STACK_V2;SRDISPLAY_SDK_PRESENT` (`0` errors on Unity `6000.6.9f1`).
  - Instantiates Sony's verified `Runtime/Prefabs/SRDisplayManager.prefab` (`SRD.Core.SRDManager`, `Presence/WatcherAnchor`, eye cameras) with `SRDProjectSettings` set to `RunWithoutSpatialRealityDisplay = false` and `BehaviorWhenNoSRDisplay = RunWithDisabled`.
  - **Measured Scene Viewing Volume Fit:** Maps the monolith compound (`MonumentsBounds` = `30.51 m x 11.00 m x 41.73 m`, centered `(1.43, 5.55, -12.54)`; `FenceTotalBounds` = `89.40 m x 11.08 m x 109.77 m`) inside Sony `DefaultBodyBounds` (`0.3442 m x 0.1369 m x 0.1369 m`) via isotropic scale **`341.4:1`**, scaling smoothly `[15.0:1, 1000.0:1]` during orbit zoom.
  - **2D HUD Separation & Multi-Display Operator Panel:** `KioskUIManager.OnGUI()` automatically skips rendering when `hardwareSdkActive == true` so 2D UI stays off Sony stereoscopic eye cameras; `KioskOperatorDisplayHUD` mounts a dedicated `ScreenSpaceOverlay` `Canvas` onto secondary monitor `SRD2DView.DisplayIndex` via `SRDManager.Init2DView()`.
  - **Verified Host Fallback & Requirements:** Live test without ELF-SR1 (`-windowed -res 1920x1080 -backend http://127.0.0.1:8000`) confirmed clean `RunWithDisabled` fallback into `No-SRD simulation mode` + live LAN focus sync (`seq=1 -> stop 4`). Physical deployment requires **`100%` Windows Display Scaling** on extended `3840x2160` ELF-SR1 + discrete NVIDIA GPU + USB 3.2 Gen 1 + Spatial Reality Display Settings runtime (`non-commercial` SDK license; separate commercial license needed for commercial rollout).
- **Mobile Browser Passthrough (`arScene.js` & `spatialAudio.js`):** Renders transparent `THREE.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true })` over live rear `<video>` using locally vendored Three.js `r128`, `GLTFLoader`, and WASM `DRACOLoader` (`src/frontend_webxr/vendor/three/`), coupling `DeviceOrientationEvent` heading into `WebAudio API` `PannerNode` (`panningModel = 'HRTF'`).

---

## 3. MathWorks Positioning & NOAA Solar Maths (`NOT RUN` MATLAB Check)
- **Live Python & C# NOAA Implementation ([`routing_service.py`](../src/backend/app/services/routing_service.py) & [`KioskNoaaLightingController.cs`](../src/kiosk_unity/Assets/Scripts/KioskNoaaLightingController.cs)):** Evaluates solar declination, equation of time, hour angle, solar elevation, and azimuth at `12.6089511° N, 80.1895901° E` (`IST`, default `2027-01-11`):
  - `09:00 IST`: NOAA `30.75°` elev / `125.36°` azim vs Meeus `30.68°` / `125.18°` (`0.07° / 0.18°` diff)
  - `12:00 IST`: NOAA `55.23°` elev / `173.33°` azim vs Meeus `55.31°` / `173.07°` (`0.08° / 0.26°` diff)
  - `16:00 IST`: NOAA `25.23°` elev / `238.13°` azim vs Meeus `25.40°` / `238.16°` (`0.17° / 0.03°` diff)
- **MathWorks Positioning (`tools/matlab/solar_position_check.m` — `NOT RUN`):** Provided [`tools/matlab/solar_position_check.m`](../tools/matlab/solar_position_check.m) implementing identical NOAA equations for offline MathWorks MATLAB validation / future Mapping Toolbox horizon-masking extensions. Explicitly marked **`NOT RUN`** because no live MATLAB session executed it; production API requests rely purely on Python `math` with zero MATLAB runtime dependency.

---

## 4. Graphics Rendering Pipelines & Post-Processing
- **Unity 6 Built-in Render Pipeline (`GraphicsSettings.asset`: `m_CustomRenderPipeline: {fileID: 0}`):**
  - Intentionally targets Built-in RP (supported via `SRDHelper.RenderPipelineType.BRP` in Sony's `v2.6.0` runtime; note Sony's `Samples/` scenes target URP and are unused).
  - [`CompoundTerrainPBR.shader`](../src/kiosk_unity/Assets/Shaders/CompoundTerrainPBR.shader) blends `CC0 Ground097` sand and `CC0 Rock061` bedrock across a single `116x116` mesh (`26,912` tris) using dual-scale rotated sampling (`SampleAntiTile`) and vertex bedrock weights, removing terrain-outcrop seams around Dharmaraja Ratha.
  - [`GraniteCompoundPBR.shader`](../src/kiosk_unity/Assets/Shaders/GraniteCompoundPBR.shader) renders triplanar weathered granite (`CC0 Rock061`) safely across all 8 monoliths with Fresnel amber selection highlights (`pow(1 - N·V, 3.2)`).
  - Official `com.unity.postprocessing` `3.5.4` applies `Bloom` (`0.28`), `ScalableAmbientObscurance` (`0.32`), `ACES ColorGrading`, and `Vignette` (`0.16`) alongside `4`-cascade `VeryHigh` soft shadows (`120 m`).
- **WebXR Draco Pipeline:** 5 standalone Blender 5.2 `.glb` models (`1,448–9,768` tris, `< 64 KB` each per [`docs/3d_model_spec.md`](3d_model_spec.md)) with Wireframe/Solid shader cross-fade.

---

## 5. AI Workflow & Coding Assistants
- **LLM Narration + Offline Failover (`groq_service.py` & `tts_service.py`):** Wraps `llama-3.3-70b-versatile` and `edge-tts` inside a `2.5 s` async timeout falling back to EN/TA/HI `OFFLINE_QA_BANK` and `45` cached MP3s with matching runtime Tamil/Hindi subtitles.
- **Untrained Card Vision Prototype:** `train_classifier.py`, `visionEngine.js`, and `docs/carving_cards/` remain tested (`Test 7b`) as an untrained prototype behind `?vision=1` (`model.json` absent; retired from active UI).
- **Coding Assistants:** Developed by Team Lunar Aurora with assistance from **Google Antigravity** and **Claude by Anthropic** across architecture design, Blender procedural modeling, Unity C#/shader/SDK integration, verification automation, and documentation audits.

---

## 6. Verified Benchmarks & Measured Kiosk Performance (`benchmark_results_20261208_144421.json`)

| Benchmark / Measurement | Measured Mean | Measured P95 | Status |
| :--- | :---: | :---: | :--- |
| Compound straight-line sequence lookup (`20` iters) | `0.40 ms` | `0.62 ms` | MEASURED |
| NOAA solar calculation (`2027-01-11 12:00 IST`) | `0.01 ms` | `0.01 ms` | MEASURED |
| Cached-audio hit (`GET /static/audio_cache/stop_1_en.mp3`) | `3.58 ms` | `4.41 ms` | MEASURED |
| Vision metadata lookup (`POST /api/vision/identify`) | `9.15 ms` | `12.11 ms` | MEASURED |
| NOAA site telemetry (`GET /api/site/telemetry`) | `3.71 ms` | `4.35 ms` | MEASURED |
| PDF Travel Journal export (`POST /api/tour/{sid}/journal`) | `17.31 ms` | `20.63 ms` | MEASURED |
| Backend E2E, TA/HI parity, EXIF geotag & Sync (`test_suite.py`) | `11/11` (`100.0%`) in `4786.43 ms` | — | MEASURED (`exit=0`) |
| Stage 8 Rebuilt Kiosk (`LunarAurora_Kiosk.exe` `138.0 MB`, `0` errors) | Booted live (`-windowed -res 1920x1080`) | — | VERIFIED (`RunWithDisabled` fallback + `seq=1` LAN sync) |
| Stage 7 Desktop No-SRD Baseline (`RTX 5060 Ti`, `1920x1080` panel) | `2.67 ms` (`374.1 FPS`) | `2.91 ms` | MEASURED (Stage 7 baseline; re-benchmark on target ELF-SR1) |
| Stage 7 Desktop `-4k-rt` (`3840x2160` HDR + PostProc) | `9.98 ms` (`100.2 FPS`) | `9.66 ms` | MEASURED (Stage 7 baseline; `3,006` samples) |
| Online AI (`Groq + Edge-TTS`) & physical phone / Sony ELF-SR1 KPIs | — | — | `NOT MEASURED - no API key` / `NOT TESTED / MEASURE ON DEVICE` |

---

## 7. Developer Learnings
1. **Sony `SRDProjectSettings` Default vs Standalone No-Display Fallback:** Without `Assets/SRDisplayUnityPlugin/Resources/SRDProjectSettings.asset`, `BehaviorWhenNoSRDisplay` defaults to `ExitWithError` (`0`), causing `[RuntimeInitializeOnLoadMethod(BeforeSplashScreen)] CheckDisplayConfig()` to pop up a native Windows error box and quit when Sony runtime is missing. Setting `BehaviorWhenNoSRDisplay = RunWithDisabled` (`RunWithoutSpatialRealityDisplay = false`) enables clean hardware auto-detection with crash-free No-SRD fallback.
2. **Double `OnGUI()` & Duplicate `AudioListener` Pitfalls:** Unity `OnGUI()` always draws on Display 0; routing secondary operator controls requires a genuine multi-display `ScreenSpaceOverlay` `Canvas` targeting `SRD2DView.DisplayIndex` while skipping `OnGUI()` during hardware stereo output and disabling `WatcherCamera`'s duplicate `AudioListener`.
3. **Unity `InsecureHttpOption` Silently Blocks Second-IP LAN Sync:** Unity `6000.6.9f1` blocks `http://127.0.0.2:8000` or LAN IPs unless `PlayerSettings.insecureHttpOption = InsecureHttpOption.AlwaysAllowed` is set in `BuildScript.cs`.
4. **Heightfield Mesh Intersections Cause Bedrock Seams:** Replacing overlapping sand and outcrop meshes with one vertex-blended terrain mesh + dual-scale rotated shader tiling (`CompoundTerrainPBR.shader`) eliminated the Dharmaraja bedrock seam cleanly.
5. **RenderTexture Resolution vs Physical Panel Projection:** Normalized screen coordinates (`cam.pixelWidth x cam.pixelHeight`) keep 3D markers aligned in `-4k-rt` mode over `1080p` panels.

---

## 8. Limitations Table

| Component | Current State | Honest Gap / Limitation |
| :--- | :--- | :--- |
| **Sony ELF-SR1 SDK (`v2.6.0`)** | Wired (`SRDISPLAY_SDK_PRESENT`), ignored in `.gitignore` | **SRDisplay SDK v2.6.0 wired cleanly; physical ELF-SR1 hardware not connected so live eye tracking, stereoscopy, and native ELF-SR1 panel frame time remain NOT TESTED / MEASURE ON DEVICE.** Non-commercial SDK license; requires `100%` Windows Display Scaling + Sony Runtime on kiosk host. |
| **Display Panel Resolution** | Native `1920x1080` / `-4k-rt 3840x2160` | Test host physical panel maxes at `1920x1080`; native `3840x2160` stereo ELF-SR1 frame time remains `MEASURE ON DEVICE`. |
| **Card Classifier CV** | Untrained prototype (`?vision=1`) | Retired from active demo (`#btn-scan-relic` hidden); `data/cards/` videos not filmed, `model.json` absent. |
| **3D Geometry & Trees** | Procedural Blender & C# (`83,505` tris) | Monuments have **`APPROXIMATE`** proportions; close-ups show polygonal facets & triplanar seams; casuarina canopies remain stylised blobs. |
| **MATLAB Solar Script** | `tools/matlab/solar_position_check.m` | Authored for MathWorks parity and labeled **`NOT RUN`** (not executed inside MATLAB). |
| **Nandi & Compound Paths** | OSM centroids + straight-line fallback | Wikipedia disagrees on Nandi's location (`UNVERIFIED`); OSM lacks interior paths and animal sculpture nodes. |
| **Mobile Field Testing** | Headless Chrome `?demo=1` verified | Physical Android camera/TLS QR launch, `DeviceOrientationEvent` HRTF audio, `120 m` geofence, and live two-laptop Wi-Fi hotspot remain `NEEDS DEVICE TEST`. |
| **Groq Cloud API** | `2.5 s` timeout -> offline bank | Live API timing `NOT MEASURED - no API key`. |
