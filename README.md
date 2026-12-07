# Lunar Aurora — Pancha Rathas Interactive 3D Kiosk & WebXR Companion

[![License: MIT](https://img.shields.io/badge/License-MIT-00e5ff.svg)](LICENSE)
[![UNESCO Site: Pancha Rathas](https://img.shields.io/badge/UNESCO%20Site-Pancha%20Rathas%2012.6090%C2%B0N-f4c430.svg)](docs/architecture.md)
[![Unity Mode: No-SRD Sim](https://img.shields.io/badge/Unity%20Kiosk-No--SRD%20Simulation%20Mode-ffca28.svg)](docs/sony_srd_integration_todo.md)

**Team Lunar Aurora** — *Ayyappan Ayyanan, Vikrant R M, Rohit Bapu S B* (Sethu Institute of Technology)  
**Target Milestone:** XR Innovation Challenge 2026 (Phase 2: Dec 25, 2026 | Finale: Jan 11, 2027)

---

## Single-Site Scope & Two-Laptop LAN Setup
Lunar Aurora is a one-ticket, single-site guide exclusively for the **Pancha Rathas** 7th-century Pallava monolithic granite complex at Mahabalipuram (UNESCO World Heritage inscription `1984`, https://whc.unesco.org/en/list/249/). Because the compound is small and walkable, stop progression (`Draupadi -> Arjuna -> Nakula-Sahadeva -> Bhima -> Dharmaraja`) uses **`I'M HERE`**, **`NEXT`**, SVG map taps, or synced kiosk selections on a **two-laptop LAN topology**:

- **Laptop A (Kiosk Display):** Runs `LunarAurora_Kiosk.exe -windowed -backend http://<LAPTOP-B-IP>:8000` (or `3840x2160` fullscreen on a standard monitor / Spatial Reality Display in `No-SRD simulation mode`).
- **Laptop B (Backend + Phone WebXR):** Hosts FastAPI (`HTTP :8000` for kiosk LAN sync + self-signed `HTTPS :8443` for mobile browser camera/orientation access) paired with mobile phones over the same Wi-Fi/hotspot. Both apps run independently if the LAN drops (cached audio + offline Q&A bank + local NOAA solar math + offline Unity fly-to/inspection).

---

## What Currently Works in This Repository
1. **Interactive Unity 6 Compound Scene & LAN Focus Sync (`src/kiosk_unity/`):**
   - Explicitly built from `lunar_aurora.db` via [`Assets/Editor/PanchaRathasSceneBuilder.cs`](src/kiosk_unity/Assets/Editor/PanchaRathasSceneBuilder.cs) and [`tools/unity/prepare_kiosk_assets.py`](tools/unity/prepare_kiosk_assets.py) (not hand-placed) using OpenStreetMap building centroids (`x, y` offsets per stop), all **5 ratha FBX models**, and **3 stylised animal monoliths** (`Lion` in Draupadi's prakara, `Elephant` beside Nakula-Sahadeva, `Nandi?` marked placement `UNVERIFIED`), totaling **`53,173` triangles** (`< 150,000` limit) and **`12` textures (`max 2048 px`)** with CC0 PBR textures (`Rock061`, `Ground097`).
   - Built reproducibly for standalone Windows x64 (`LunarAurora_Kiosk.exe`, `131.0 MB`, `0` build errors; opens existing `MainKioskScene.unity` without regenerating it). Supports damped orbit + zoom, click/fly-to for all 5 stops + 3 animals, NOAA sun lighting & soft shadows (`-date` / `-hour` + live UI slider), side fact/Wikimedia photo panel, `-backend <url>` / `-windowed` flags, explicit `SERVER OFFLINE (LOCAL MODE)` fallback badge, and bidirectional LAN sync (`GET`/`POST /api/site/focus`).
   - Runs strictly in **`No-SRD simulation mode`** (`SRDISPLAY_SDK_PRESENT` undefined) with every exhibit labeled `"Stylised model by Team Lunar Aurora, not survey-accurate"`.
   - Measured live over a 30s profiler window on **`NVIDIA GeForce RTX 5060 Ti`** (`1600x900` windowed): **`1.20 ms` mean frame time (`832.8 FPS`), `1.53 ms` P95**.
2. **Zero-CDN Mobile WebXR & Bidirectional Sync (`src/frontend_webxr/` + `src/backend/`):**
   - Counter ticket portal (`/ticket`, `/qr`) generates URL-encoded QR launch links in **`EN`**, **`TA`**, or **`HI`** over `:8443`. Runtime vendor libraries (`three.min.js`, `GLTFLoader.js`, `DRACOLoader.js` + local WASM decoder, `tf.min.js`, `qrcode.min.js`, Font Awesome `6.5.1`) live inside [`src/frontend_webxr/vendor/`](src/frontend_webxr/vendor/).
   - Phone actions (`NEXT`, `I'M HERE`, Demo buttons, map taps) `POST /api/site/focus` (`source="phone"`) and poll `GET /api/site/focus` every `1.5 s` to move smoothly to kiosk-selected stops (`source="kiosk"`) with monotonic sequence echo suppression.
   - Active primary bottom-dock button is **`3D VIEW`** (`#btn-inspect-3d`) displaying **5 procedural Draco `.glb` models** in [`src/frontend_webxr/assets/models/`](src/frontend_webxr/assets/models/) (`draupadi_ratha.glb`, `arjuna_ratha.glb`, `elephant.glb` at Nakula-Sahadeva with placement note, `bhima_ratha.glb`, `dharmaraja_ratha.glb`) labeled `"Model by Team Lunar Aurora - stylised"` / `"Not a survey-accurate reconstruction."`
   - Card recognition UI (`SCAN RELIC`) is **retired from the active demo interface** (`style="display: none;"`, accessible only with `?vision=1`); [`visionEngine.js`](src/frontend_webxr/js/visionEngine.js), [`train_classifier.py`](src/backend/train_classifier.py), and [`docs/carving_cards/`](docs/carving_cards/) remain in the repository strictly as a documented **untrained prototype**.
   - Single optional `120 m` compound geofence check (`"You appear to be at the Pancha Rathas (NOT FIELD-TESTED)"`), `45` pre-cached EN/TA/HI MP3 clips, `2.5 s` Groq timeout -> offline Q&A bank, binaural WebAudio panner, watermarked snapshots, and `fpdf2` PDF Travel Journals.
3. **Illustrative NOAA Solar Position Indicator (`routing_service.py` + `KioskNoaaLightingController.cs`):**
   - Computes exact solar elevation & azimuth for **`12.6089511° N, 80.1895901° E` (IST)** via the **NOAA General Solar Position Equations** (`09:00`: `30.75° / 125.36°`; `12:00`: `55.23° / 173.33°`; `16:00`: `25.23° / 238.13°` — within `<= 0.26°` of Meeus). Labelled purely illustrative; shaded-vs-sunny route comparisons and heat-savings claims are retired.

---

## Verified Backend Benchmarks (`benchmark_results_20261207_143413.json`, 20 Iterations)

| Operation | Measured Mean | Measured P95 | Status |
| :--- | :---: | :---: | :--- |
| Compound straight-line sequence lookup | `0.69 ms` | `0.91 ms` | MEASURED |
| NOAA solar calculation (`2027-01-11 12:00 IST`) | `0.02 ms` | `0.02 ms` | MEASURED |
| Cached-audio hit (`GET /static/audio_cache/stop_1_en.mp3`) | `7.94 ms` | `18.58 ms` | MEASURED |
| Online AI latency (`Groq + Edge-TTS`) | — | — | `NOT MEASURED - no API key` |
| Vision metadata lookup (`POST /api/vision/identify`) | `11.38 ms` | `12.90 ms` | MEASURED |
| NOAA site telemetry (`GET /api/site/telemetry`) | `6.90 ms` | `7.33 ms` | MEASURED |
| PDF Travel Journal export (`POST /api/tour/{sid}/journal`) | `42.31 ms` | `58.46 ms` | MEASURED |
| Backend E2E, NOAA & Sync tests (`test_suite.py`) | `11/11` (`100.0%`) in `4554.01 ms` | — | MEASURED |
| Unity 6 Kiosk (`RTX 5060 Ti`, `1600x900` No-SRD windowed, 30s) | `1.20 ms` (`832.8 FPS`) | `1.53 ms` | MEASURED (`No-SRD` desktop) |

Physical smartphone & Sony hardware measurements (`mobile_fps`, `qr_to_ar_launch_ms`, `vision_on_device_ms`, and `unity_frame_time_ms` at `3840x2160` on physical Sony ELF-SR1) remain **`MEASURE ON DEVICE`**.

---

## Known Limitations & Phase 1 Deviations
See **[docs/known_limitations.md](docs/known_limitations.md)** and **[docs/phase1_deviation_note.md](docs/phase1_deviation_note.md)**:
- **Sony ELF-SR1 Plugin Absent (`No-SRD simulation mode`):** `SRDisplayUnityPlugin` is absent (`SRDISPLAY_SDK_PRESENT` undefined); eye-tracked lenticular stereoscopy is inactive.
- **Card Classifier Untrained & Retired From Active UI:** Physical `data/cards/` videos were not recorded (`model.json` absent), so `SCAN RELIC` is hidden in the active demo (`?vision=1` only) and `3D VIEW` serves as the primary button.
- **Stylised Procedural Assets:** All 8 Blender FBX/GLB models use **`APPROXIMATE`** visual proportions with rough procedural terrain (`GraniteBedrockOutcrop`, empty sand horizon without casuarina trees/fencing).
- **Untested Phone Hardware & Partial Geotagging:** Phone AR view (`getUserMedia`, `DeviceOrientationEvent`, `TA`/`HI` TTS, `120 m` geofence) is untested on physical Android phones (`chrome` headless `?demo=1` only); PDF photos store stop metadata/timestamps without GPS EXIF geotags; Groq API requires a runtime key.

---

## Live Kiosk Screenshots (`docs/screenshots/`)
- **[Midday Compound Overview (`2027-01-11 12:00 IST`)](docs/screenshots/kiosk_midday_overview.png)**
- **[Stop 1 Close-Up: Draupadi Ratha + Lion (Phone-Synced)](docs/screenshots/kiosk_midday_stop1.png)**
- **[Stop 5 Close-Up: Dharmaraja Ratha (Phone-Synced)](docs/screenshots/kiosk_midday_stop5.png)**
- **[Sunset Overview (`2027-01-11 17:15 IST`, Elev 9.1°, Azim 245.0°)](docs/screenshots/kiosk_sunset_overview.png)**

---

## Documentation Index
- **[Phase 1 Deviation Note (`docs/phase1_deviation_note.md`)](docs/phase1_deviation_note.md)**
- **[Requirements Traceability Matrix (`docs/requirements_traceability.md`)](docs/requirements_traceability.md)**
- **[Known Limitations (`docs/known_limitations.md`)](docs/known_limitations.md)**
- **[Accelerator & Technical Report (`docs/ax.md`)](docs/ax.md)**
- **[System Architecture (`docs/architecture.md`)](docs/architecture.md)**
- **[Open-Source Software, CC0 PBR, OSM & Media Attribution (`docs/oss_attribution.md`)](docs/oss_attribution.md)**
- **[Android Phone & Field Check (`docs/device_test_checklist.md`)](docs/device_test_checklist.md)**
- **[3-Minute Jury Demo Script & 60s Backup Plan (`docs/demo_script.md`)](docs/demo_script.md)**
- **[Sony SRDisplay Integration TODO (`docs/sony_srd_integration_todo.md`)](docs/sony_srd_integration_todo.md)**
- **[3D Model Spec (`docs/3d_model_spec.md`)](docs/3d_model_spec.md)** | **[Training Guide (`docs/training_guide.md`)](docs/training_guide.md)** | **[Setup & User Guide (`docs/setup_and_user_guide.md`)](docs/setup_and_user_guide.md)**

---

## Quick Start
```powershell
# Laptop B (Backend + Phone WebXR)
cd src/backend
python init_db.py
python test_suite.py
python start_servers.py

# Laptop A (Unity Kiosk, pointing to Laptop B LAN IP)
.\src\kiosk_unity\Builds\Windows_SonySRDisplay\LunarAurora_Kiosk.exe -windowed -backend http://<LAPTOP-B-IP>:8000
```
Open `http://localhost:8000/ticket` or `http://localhost:8000/app/?demo=1`. Repository code is MIT licensed (Team Lunar Aurora, 2026); **Antigravity** was used as an AI coding assistant during development.
