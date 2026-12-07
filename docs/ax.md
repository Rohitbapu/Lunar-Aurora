# Accelerator & Technical Report (`docs/ax.md`)

**Project:** Lunar Aurora — Pancha Rathas Interactive 3D Kiosk & WebXR Companion  
**Team:** Lunar Aurora — Ayyappan Ayyanan, Vikrant R M, Rohit Bapu S B (Sethu Institute of Technology)  
**Target Event:** XR Innovation Challenge 2026 (Phase 2 Deadline: Dec 25, 2026 | Finale: Jan 11, 2027)  
**Target Site:** Pancha Rathas Monolithic Complex, Mahabalipuram (`12.6089511° N, 80.1895901° E`, Tamil Nadu, India; UNESCO World Heritage site `1984`, https://whc.unesco.org/en/list/249/)

---

## 1. Current Implementation Status (Honest Stage 6 Audit)
1. **Interactive Unity 6 Compound Kiosk ([`src/kiosk_unity/`](../src/kiosk_unity/)):**
   - Reproducibly built in Unity `6000.6.9f1` (`PanchaRathasSceneBuilder.BuildCompoundScene` -> `MainKioskScene.unity`, then `BuildScript.BuildStandaloneWindows` -> `LunarAurora_Kiosk.exe`, `131.0 MB`, `0` build errors).
   - Places all **5 rathas + 3 stylised animal sculptures (`Lion`, `Elephant`, `Nandi?`)** from SQLite OSM building centroids (`x, y`) and straight-line fallbacks over a rippled coastal sand plane + central granite bedrock outcrop.
   - Features damped orbit camera (`6–76°` pitch, `4.2–68 m` zoom, click raycast selection, no free walking), fly-to stop buttons, NOAA date/hour lighting slider with soft shadows, sourced fact + Wikimedia photo side panel, **bidirectional LAN focus sync** (`GET`/`POST /api/site/focus`), `-backend <url>` / `-windowed` CLI args, and `SERVER OFFLINE (LOCAL MODE)` resilience.
   - Explicitly labeled **`"No-SRD simulation mode"`** and **`"Stylised model by Team Lunar Aurora, not survey-accurate"`**.
2. **Mobile WebXR Companion & Bidirectional Focus Sync ([`src/frontend_webxr/`](../src/frontend_webxr/)):**
   - Zero-CDN vendor bundle over `:8000`/`:8443`: QR ticketing (`/ticket`, `/qr` in EN/TA/HI), 5-stop tour sequence, `I'M HERE`/`NEXT`/map taps syncing to the kiosk every `1.5 s` with monotonic sequence echo suppression, **`3D VIEW`** primary dock button loading 5 Draco `.glb` models, SVG map with NOAA solar indicator, binaural WebAudio `HRTF` panner, `+45 XP` riddles, watermarked JPEG snapshots (no EXIF GPS geotags), and `fpdf2` PDF journals.
   - **Card Vision Retired From Active Demo:** `SCAN RELIC` is hidden by default (`#btn-scan-relic` `display: none`; `?vision=1` reveals it), while [`visionEngine.js`](../src/frontend_webxr/js/visionEngine.js), [`train_classifier.py`](../src/backend/train_classifier.py), `carving_signatures.json`, `model_classes.json`, and `docs/carving_cards/` remain in the repo strictly as an **untrained prototype** (`model.json` absent).

---

## 2. XR / SDK Integration
- **Mobile Browser Passthrough (`arScene.js` & `spatialAudio.js`):** Renders transparent `THREE.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true })` over live rear `<video>` (`getUserMedia`) using locally vendored Three.js `r128`, `GLTFLoader`, and WASM `DRACOLoader` (`src/frontend_webxr/vendor/three/`). Couples `DeviceOrientationEvent` compass heading (`alpha`) into `WebAudio API` `PannerNode` (`panningModel = 'HRTF'`) so Luna's corner avatar audio aligns toward the active monument (`docs/device_test_checklist.md` tracks on-phone verification).
- **Desktop Spatial Display SDK Boundary (`SRDisplayViewerController.cs`):** Guards `Sony.SRDisplay.*` hooks behind `#if SRDISPLAY_SDK_PRESENT`. Because `SRDisplayUnityPlugin` is not installed, builds compile cleanly in **`No-SRD simulation mode`**, disable `OperatorHUDSecondDisplay` during `-windowed` single-screen runs (`KioskOperatorDisplayHUD.cs`), and await final drop-in per [`docs/sony_srd_integration_todo.md`](sony_srd_integration_todo.md).

---

## 3. MathWorks Toolkit Positioning & NOAA Solar Maths
- **Current Implementation (`routing_service.py` & `KioskNoaaLightingController.cs`):** Pure-Python (backend) and C# (Unity offline parity) implementations of the **NOAA General Solar Position Equations** at `12.6089511° N, 80.1895901° E` (`IST`, default `2027-01-11`), computing fractional year, equation of time, solar declination, true solar time, hour angle, zenith/elevation, and azimuth:
  - `09:00 IST`: Elevation `30.75°` vs Meeus `30.68°` (`0.07°` diff) | Azimuth `125.36°` vs `125.18°` (`0.18°` diff)
  - `12:00 IST`: Elevation `55.23°` vs Meeus `55.31°` (`0.08°` diff) | Azimuth `173.33°` vs `173.07°` (`0.26°` diff)
  - `16:00 IST`: Elevation `25.23°` vs Meeus `25.40°` (`0.17°` diff) | Azimuth `238.13°` vs `238.16°` (`0.03°` diff)
- **MathWorks Positioning (Future Hook, Not Yet Integrated):** The NOAA equations cleanly isolate solar irradiance / shadow-geometry modeling as a standalone numerical kernel suited for **MATLAB** / **Mapping Toolbox** validation (`solarPosition` / DEM horizon shading) if extended to terrain horizon profiles later. Currently, **zero MATLAB Engine or MathWorks runtime code is linked** in the repository (`routing_service.py` uses Python `math` only), and solar telemetry acts strictly as an **illustrative sun-position indicator** (shaded-vs-sunny route comparisons and heat-savings claims retired).

---

## 4. Graphics Rendering Pipelines & Asset Budgets
- **Unity 6 Built-in RP Custom Triplanar Granite Pipeline (`GraniteCompoundPBR.shader`):**
  - Uses world-space triplanar sampling of AmbientCG **CC0** `Rock061` (`2048x2048` Color, NormalGL, Roughness, AmbientOcclusion) blended over Blender sculptural vertex colors (with an explicit warm Pallava granite fallback when FBX color channels are absent/white) and a Fresnel-only amber rim (`pow(1 - N·V, 3.2)`) for active selection without washing out relief detail.
  - Compound sand (`SandyCompoundGround`) tiles AmbientCG **CC0** `Ground097` (`2048x2048`) tuned (`_Color` warm sand, directional sun intensity capped at `1.24`, `ExponentialSquared` fog `0.0024`) above a dynamic `Skybox/Procedural` horizon (`_SkyTint = 0.50`, `_AtmosphereThickness` interpolated cleanly by solar elevation).
  - Enforced build audit (`unity_scene_build6.log`): **`53,173` total triangles** across 10 meshes (`< 150,000` cap) and **`12` textures** (`max = 2048 px <= 2048 px` cap).
- **WebXR Draco Pipeline:** 5 standalone Blender 5.2 GLBs (`1,448–9,768` tris, `11.7–63.5 KB` each, `< 15,000` tris / `< 1.5 MB` spec per [`docs/3d_model_spec.md`](3d_model_spec.md)) with Wireframe/Solid shader cross-fade (`#era-slider-input`).

---

## 5. AI Workflow & Tooling Disclosure
- **LLM Narration + Offline Failover (`groq_service.py` & `tts_service.py`):** Wraps `llama-3.3-70b-versatile` (Groq SDK) and `edge-tts` (`en-IN-NeerjaNeural`, `ta-IN-PallaviNeural`, `hi-IN-SwaraNeural`) inside a strict `2.5 s` asyncio timeout (`AI_TIMEOUT_SECONDS = 2.5`) feeding Pancha Rathas `OFFLINE_QA_BANK` (EN/TA/HI) and **`45` pre-synthesized MP3 clips** in [`src/backend/static/audio_cache/`](../src/backend/static/audio_cache/).
- **Untrained Card Classifier Prototype:** `train_classifier.py`, `tools/extract_frames.py`, and `docs/carving_cards/` (`12` Wikimedia JPEGs) establish a 5-class transfer-learning pipeline with class-order mismatch checks and dual held-out session vs held-out card reporting. Because card captures (`data/cards/`) were not filmed, card scanning stays retired in the active demo UI.
- **Coding Assistant Disclosure:** **Antigravity** was used as an AI coding assistant for architecture refactoring, NOAA/Meeus math checks, Blender 5.2 procedural modeling (`tools/blender/build_*.py`), Unity scene/shader authoring, and automated verification.

---

## 6. Verified Benchmarks & Measured Kiosk Performance (`benchmark_results_20261207_143413.json`)

| Measurement | Mean | P95 | Context / Status |
| :--- | :---: | :---: | :--- |
| Compound straight-line sequence lookup (`20` iters) | `0.69 ms` | `0.91 ms` | MEASURED (`benchmark_kpis.py`) |
| NOAA solar calculation (`2027-01-11 12:00 IST`) | `0.02 ms` | `0.02 ms` | MEASURED |
| Cached-audio hit (`GET /static/audio_cache/stop_1_en.mp3`) | `7.94 ms` | `18.58 ms` | MEASURED |
| Vision metadata lookup (`POST /api/vision/identify`) | `11.38 ms` | `12.90 ms` | MEASURED |
| NOAA site telemetry (`GET /api/site/telemetry`) | `6.90 ms` | `7.33 ms` | MEASURED |
| PDF Travel Journal export (`POST /api/tour/{sid}/journal`) | `42.31 ms` | `58.46 ms` | MEASURED |
| Backend E2E, NOAA & Focus Sync suite (`test_suite.py`) | `11/11` (`100.0%`) in `4554.01 ms` | — | MEASURED (`exit=0`) |
| **Unity 6 Kiosk (`LunarAurora_Kiosk.exe`, 30s live run)** | **`1.20 ms` (`832.8 FPS`)** | **`1.53 ms`** | **MEASURED** (`RTX 5060 Ti`, `1600x900` No-SRD windowed, `24,985` frames) |
| Phone WebXR Focus Sync (`chrome.exe --headless=new` `?demo=1`) | `CONSOLE_ERRORS=0` | `HTTP_ERRORS=0` | VERIFIED (`POST stop 4` synced, zero echo, `NEXT -> stop 5`) |
| Online AI latency (`Groq + Edge-TTS`) & physical phone/ELF-SR1 KPIs | — | — | `NOT MEASURED - no API key` / **`MEASURE ON DEVICE`** |

*(Live kiosk visual validation screenshots: `docs/screenshots/kiosk_midday_overview.png`, `kiosk_midday_stop1.png`, `kiosk_midday_stop5.png`, `kiosk_sunset_overview.png`.)*

---

## 7. Developer Learnings
1. **Unity Serialization Discipline (1 Class Per File):** Placing `KioskOperatorDisplayHUD` inside `KioskUIManager.cs` caused Unity `6000.6.9f1` to serialize a local transient `fileID` instead of a MonoScript asset GUID, producing a missing-script component in `MainKioskScene.unity` and crashing `LunarAurora_Kiosk.exe` on startup with `level0 [Position out of bounds!]`. Moving it to its own `KioskOperatorDisplayHUD.cs` and calling `AssetDatabase.SaveAssets()` before `SaveScene` completely eliminated the crash (`warnings=2`, `0` errors).
2. **Multi-Display Virtual Adapters Leak IMGUI Across Monitors:** Windows hosts running virtual display drivers (`Display.displays.Length > 1`) triggered the secondary `OperatorHUDSecondDisplay` `OnGUI()` box right on top of the primary `-windowed` title bar until explicitly gated on `!windowedModeArg && hardwareSdkActive`.
3. **Shader Fallback Trap for Missing Vertex Colors:** When a procedural FBX lacks exported color attributes (`attrs: 0`), Unity supplies `(1, 1, 1)` white rather than `(0, 0, 0)`, turning `Sculpture_lion` pure silver until `GraniteCompoundPBR.shader` detected near-white `vColor` and re-mapped it to weathered granite alongside explicit Blender `mesh.update()`.
4. **Monotonic Sequence Numbers Prevent Sync Loops:** Pairing `source` (`"phone"` vs `"kiosk"`) with a strictly monotonic server-assigned `seq` stopped polling echo loops (`seq=1` stayed unchanged over subsequent `1.5 s` polls while updating phone HUD state cleanly).
5. **Visual Coordinate Validation Matters:** OpenStreetMap building centroids (`way/576022679`) exposed a ~`1 km` coordinate error on Wikipedia for Nakula Sahadeva Ratha and conflicting Wikipedia placement claims for the Nandi monolith, reinforcing our strict `UNVERIFIED` labeling rule rather than fabricating certainty.
