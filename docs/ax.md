# Accelerator & Technical Report (`docs/ax.md`)

**Project:** Lunar Aurora — Pancha Rathas Interactive 3D Kiosk & WebXR Companion  
**Team:** Lunar Aurora — Ayyappan Ayyanan, Vikrant R M, Rohit Bapu S B (Sethu Institute of Technology)  
**Target Event:** XR Innovation Challenge 2026 (Phase 2 Deadline: Dec 25, 2026 | Finale: Jan 11, 2027)  
**Target Site:** Pancha Rathas Monolithic Complex, Mahabalipuram (`12.6089511° N, 80.1895901° E`, Tamil Nadu, India; UNESCO World Heritage site `1984`, https://whc.unesco.org/en/list/249/)

---

## 1. Current Implementation Status (Stage 7 Visual Polish & Demo Readiness)
1. **Interactive Unity 6 Compound Kiosk ([`src/kiosk_unity/`](../src/kiosk_unity/)):**
   - Built reproducibly from SQLite & OSM data in Unity `6000.6.9f1` (`PanchaRathasSceneBuilder.BuildCompoundScene` -> `MainKioskScene.unity`, then `BuildScript.BuildStandaloneWindows` -> `LunarAurora_Kiosk.exe`, `137.0 MB`, `0` build errors, `PlayerSettings.insecureHttpOption = AlwaysAllowed` for LAN plain HTTP).
   - Places all **5 rathas + 3 stylised animals (`Lion`, `Elephant`, `Nandi?`)** over a unified continuous granite-and-sand heightfield surrounded by an authentic **OpenStreetMap `way/103082949` compound perimeter fence**, weathered granite boulder scatter, distant undulating dunes, coastal haze, and `22` stylised perimeter casuarina trees (`83,505` total scene triangles across `14` meshes, `< 150,000` budget; `12` textures `max 2048 px`).
   - Features damped orbit camera (`6–76°` pitch, `4.2–85 m` zoom), **`30 s` idle auto-orbit attract mode**, **`GUIDED TOUR [T]`** button stepping Stops `1 -> 5` with synced backend posts (cancelled immediately on `Escape` or viewport click), clickable overview pins (`Lion`, `Elephant`, `NANDI? (UNVERIFIED)`, Stops `1..5`), responsive typography readable across `1920x1080` and `3840x2160`, **`LAN SYNC`** status + timestamp, offline local mode fallback, and official Unity `PostProcessLayer` / `PostProcessVolume` (`Bloom`, `AmbientOcclusion`, `ACES ColorGrading`, `Vignette`).
2. **Mobile WebXR Companion, Subtitle Parity & Optional Geotag ([`src/frontend_webxr/`](../src/frontend_webxr/), [`src/backend/`](../src/backend/)):**
   - Shared Tamil & Hindi narration strings ([`localized_scripts.py`](../src/backend/app/services/localized_scripts.py)) drive both pre-cached MP3s and runtime `SessionService` subtitles for all `5` stops + farewells word-for-word.
   - [`tour.py`](../src/backend/app/routers/tour.py) & [`session_service.py`](../src/backend/app/services/session_service.py) embed optional WGS-84 **JPEG EXIF GPS IFD (`0x8825`)** metadata on snapshots when browser geolocation (or explicit demo mode) provides coordinates, and omit it cleanly when GPS is denied.
   - Active WebXR dock displays **`3D VIEW`** (`#btn-inspect-3d`); card vision (`SCAN RELIC`, `visionEngine.js`, `train_classifier.py`) stays hidden behind `?vision=1` strictly as an **untrained prototype**.

---

## 2. XR / SDK Integration
- **Mobile Browser Passthrough (`arScene.js` & `spatialAudio.js`):** Renders transparent `THREE.WebGLRenderer({ alpha: true, antialias: true, preserveDrawingBuffer: true })` over live rear `<video>` (`getUserMedia`) using locally vendored Three.js `r128`, `GLTFLoader`, and WASM `DRACOLoader` (`src/frontend_webxr/vendor/three/`). Couples `DeviceOrientationEvent` compass heading (`alpha`) into `WebAudio API` `PannerNode` (`panningModel = 'HRTF'`) toward active monument azimuth (`docs/device_test_checklist.md` tracks on-phone verification).
- **Desktop Spatial Display SDK Boundary (`SRDisplayViewerController.cs`):** Guards `Sony.SRDisplay.*` hooks behind `#if SRDISPLAY_SDK_PRESENT`. Because `SRDisplayUnityPlugin` is absent, builds compile cleanly in **`No-SRD simulation mode`** (`insecureHttpOption = AlwaysAllowed`), disable secondary display HUD unless real multi-screen hardware SDK is active, support `-windowed`, `-res WxH`, `-4k-rt`, and `-backend <url>`, and await final SDK integration per [`docs/sony_srd_integration_todo.md`](sony_srd_integration_todo.md).

---

## 3. MathWorks Positioning & NOAA Solar Maths (`NOT RUN` MATLAB Check)
- **Live Python & C# NOAA Implementation ([`routing_service.py`](../src/backend/app/services/routing_service.py) & [`KioskNoaaLightingController.cs`](../src/kiosk_unity/Assets/Scripts/KioskNoaaLightingController.cs)):** Evaluates solar declination, equation of time, hour angle, solar elevation, and azimuth at `12.6089511° N, 80.1895901° E` (`IST`, default `2027-01-11`):
  - `09:00 IST`: NOAA `30.75°` elev / `125.36°` azim vs Meeus `30.68°` / `125.18°` (`0.07° / 0.18°` diff)
  - `12:00 IST`: NOAA `55.23°` elev / `173.33°` azim vs Meeus `55.31°` / `173.07°` (`0.08° / 0.26°` diff)
  - `16:00 IST`: NOAA `25.23°` elev / `238.13°` azim vs Meeus `25.40°` / `238.16°` (`0.17° / 0.03°` diff)
- **MathWorks Positioning (`tools/matlab/solar_position_check.m` — `NOT RUN`):** Provided [`tools/matlab/solar_position_check.m`](../tools/matlab/solar_position_check.m) implementing identical NOAA equations for offline MathWorks MATLAB validation / future Mapping Toolbox horizon-masking extensions. Explicitly marked **`NOT RUN`** because no live MATLAB session executed it; production API requests rely purely on Python `math` with zero MATLAB runtime dependency. Solar values serve strictly as an **illustrative sun-position indicator** (zero shaded-route percentage claims).

---

## 4. Graphics Rendering Pipelines & Post-Processing
- **Unity 6 Built-in RP Terrain & Granite Pipeline:**
  - [`CompoundTerrainPBR.shader`](../src/kiosk_unity/Assets/Shaders/CompoundTerrainPBR.shader) unifies the sand floor (`CC0 Ground097`) and bedrock ridge (`CC0 Rock061`) onto one `116x116` warped mesh (`26,912` tris) using dual-scale rotated sampling (`SampleAntiTile`) and vertex bedrock weights, removing polygon cut seams around Dharmaraja Ratha.
  - [`GraniteCompoundPBR.shader`](../src/kiosk_unity/Assets/Shaders/GraniteCompoundPBR.shader) renders triplanar weathered granite (`CC0 Rock061`), handles missing FBX color channels safely, and applies Fresnel-only amber rim highlights (`pow(1 - N·V, 3.2)`).
  - Official `com.unity.postprocessing` `3.5.4` applies `Bloom` (`0.28`), `ScalableAmbientObscurance` AO (`0.32`), `ACES` `ColorGrading`, and `Vignette` (`0.16`) alongside 4-cascade `VeryHigh` soft shadows (`120 m`).
- **WebXR Draco Pipeline:** 5 standalone Blender 5.2 `.glb` models (`1,448–9,768` tris, `< 64 KB` each per [`docs/3d_model_spec.md`](3d_model_spec.md)) with Wireframe/Solid shader cross-fade.

---

## 5. AI Workflow & Coding Assistants
- **LLM Narration + Offline Failover (`groq_service.py` & `tts_service.py`):** Wraps `llama-3.3-70b-versatile` and `edge-tts` inside a `2.5 s` async timeout falling back to EN/TA/HI `OFFLINE_QA_BANK` and `45` cached MP3s with matching runtime Tamil/Hindi stop & farewell subtitles.
- **Untrained Card Vision Prototype:** `train_classifier.py`, `visionEngine.js`, and `docs/carving_cards/` remain tested (`Test 7b`) as an untrained prototype behind `?vision=1` (`model.json` absent; retired from active UI).
- **Coding Assistants:** Developed by Team Lunar Aurora with assistance from **Google Antigravity** and **Claude by Anthropic** across architecture design, Blender procedural modeling, Unity C#/shader engineering, verification automation, and documentation audits.

---

## 6. Verified Benchmarks & Measured Kiosk Performance (`benchmark_results_20261208_141005.json`)

| Benchmark / Measurement | Measured Mean | Measured P95 | Status |
| :--- | :---: | :---: | :--- |
| Compound straight-line sequence lookup (`20` iters) | `0.63 ms` | `0.83 ms` | MEASURED |
| NOAA solar calculation (`2027-01-11 12:00 IST`) | `0.02 ms` | `0.02 ms` | MEASURED |
| Cached-audio hit (`GET /static/audio_cache/stop_1_en.mp3`) | `7.79 ms` | `18.66 ms` | MEASURED |
| Vision metadata lookup (`POST /api/vision/identify`) | `11.33 ms` | `13.81 ms` | MEASURED |
| NOAA site telemetry (`GET /api/site/telemetry`) | `6.36 ms` | `6.69 ms` | MEASURED |
| PDF Travel Journal export (`POST /api/tour/{sid}/journal`) | `19.73 ms` | `24.87 ms` | MEASURED |
| Backend E2E, TA/HI parity, EXIF geotag & Sync (`test_suite.py`) | `11/11` (`100.0%`) in `5824.10 ms` | — | MEASURED (`exit=0`) |
| **Unity 6 Kiosk (`RTX 5060 Ti`, Fullscreen `1920x1080` panel cap)** | **`2.67 ms` (`374.1 FPS`)** | **`2.91 ms`** | **MEASURED** (`11,222` samples, `83,505` tris) |
| **Unity 6 Kiosk (`RTX 5060 Ti`, `-4k-rt` `3840x2160` HDR + PostProc)** | **`9.98 ms` (`100.2 FPS`)** | **`9.66 ms`** | **MEASURED** (`3,006` samples over `1080p` panel) |
| Phone WebXR Sync (`chrome.exe --headless=new` `?demo=1`) | `CONSOLE_ERRORS=0` | `HTTP_ERRORS=0` | VERIFIED (`stop 4 -> NEXT stop 5`, zero echo) |
| Online AI (`Groq + Edge-TTS`) & physical phone / Sony ELF-SR1 KPIs | — | — | `NOT MEASURED - no API key` / `MEASURE ON DEVICE` |

---

## 7. Developer Learnings
1. **Unity `InsecureHttpOption` Silently Blocks Second-IP LAN Sync:** Unity `6000.6.9f1` allows `http://localhost`/`127.0.0.1` by default while throwing `InvalidOperationException: Insecure connection not allowed` on `-backend http://127.0.0.2:8000` or LAN IPs until `PlayerSettings.insecureHttpOption = InsecureHttpOption.AlwaysAllowed` is set in `BuildScript.cs`.
2. **Heightfield Mesh Intersections Cause Bedrock Seams:** Replacing overlapping sand and outcrop meshes with a single vertex-blended terrain mesh + dual-scale rotated shader tiling (`CompoundTerrainPBR.shader`) eliminated the curved cutout seam around Dharmaraja Ratha cleanly.
3. **RenderTexture Resolution vs Physical Panel Projection:** When `MainCamera` renders to a `3840x2160` `RenderTexture` (`-4k-rt`) on a `1920x1080` monitor, `WorldToScreenPoint` returns pixel coords in `cam.pixelWidth x cam.pixelHeight` (`3840x2160`) rather than `Screen.width x Screen.height`, requiring normalized scaling into virtual HUD space so overview pins stay aligned.
4. **Shared Localization Dictionary Enforces Audio/Subtitle Parity:** Moving Tamil & Hindi scripts into `localized_scripts.py` guaranteed runtime WebXR subtitles match pre-cached MP3 narration verbatim across all 5 stops + farewell.
5. **Unity Serialization Discipline:** Keeping every `MonoBehaviour` (such as `KioskOperatorDisplayHUD` and `Kiosk4KBlitRelay`) in a matching `.cs` filename prevents missing-script `fileID` errors and standalone `level0` corruption crashes.

---

## 8. Limitations Table

| Component | Current State | Honest Gap / Limitation |
| :--- | :--- | :--- |
| **Sony ELF-SR1 SDK** | `No-SRD simulation mode` | Proprietary `SRDisplayUnityPlugin` missing; eye-tracked stereoscopy & native `3840x2160` ELF-SR1 panel frame time remain `MEASURE ON DEVICE`. |
| **Display Panel Resolution** | Native `1920x1080` / `-4k-rt 3840x2160` | Test host physical panel maxes at `1920x1080`; true `3840x2160` workload verified via HDR `RenderTexture` (`9.98 ms` mean / `9.66 ms` P95) & `superSize=2` captures. |
| **Card Classifier CV** | Untrained prototype (`?vision=1`) | Retired from active demo (`#btn-scan-relic` hidden); `data/cards/` videos not filmed, `model.json` absent. |
| **3D Geometry & Trees** | Procedural Blender & C# (`83,505` tris) | Monuments have **`APPROXIMATE`** proportions; close-ups show polygonal facets & triplanar seams; casuarina canopies remain stylised blobs. |
| **MATLAB Solar Script** | `tools/matlab/solar_position_check.m` | Authored for MathWorks parity and labeled **`NOT RUN`** (not executed inside MATLAB). |
| **Nandi & Compound Paths** | OSM centroids + straight-line fallback | Wikipedia disagrees on Nandi's location (`UNVERIFIED`); OSM lacks interior paths and animal sculpture nodes. |
| **Mobile Field Testing** | Headless Chrome `?demo=1` verified | Physical Android camera/TLS QR launch, `DeviceOrientationEvent` HRTF audio, `120 m` geofence, and live two-laptop Wi-Fi hotspot remain `NEEDS DEVICE TEST`. |
| **Groq Cloud API** | `2.5 s` timeout -> offline bank | Live API timing `NOT MEASURED - no API key`. |
