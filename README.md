# Lunar Aurora — Pancha Rathas Interactive 3D Kiosk & WebXR Companion

[![License: MIT](https://img.shields.io/badge/License-MIT-00e5ff.svg)](LICENSE)
[![UNESCO Site: Pancha Rathas](https://img.shields.io/badge/UNESCO%20Site-Pancha%20Rathas%2012.6090%C2%B0N-f4c430.svg)](docs/architecture.md)
[![Unity SDK: Sony SRDisplay v2.6.0](https://img.shields.io/badge/Unity%20Kiosk-Sony%20SRDisplay%20v2.6.0%20Wired-00e676.svg)](docs/sony_srd_integration_todo.md)

**Team Lunar Aurora** — *Ayyappan Ayyanan, Vikrant R M, Rohit Bapu S B* (Sethu Institute of Technology)  
**Target Milestone:** XR Innovation Challenge 2026 (Phase 2: Dec 25, 2026 | Finale: Jan 11, 2027)

---

## Single-Site Scope & Two-Laptop LAN Setup
Lunar Aurora is a one-ticket, single-site guide exclusively for the **Pancha Rathas** 7th-century Pallava monolithic granite complex at Mahabalipuram (UNESCO World Heritage inscription `1984`, https://whc.unesco.org/en/list/249/). Because the compound is small and walkable, stop progression (`Draupadi -> Arjuna -> Nakula-Sahadeva -> Bhima -> Dharmaraja`) uses **`I'M HERE`**, **`NEXT`**, SVG map taps, or synced kiosk selections on a **two-laptop LAN topology**:

- **Laptop A (Kiosk Display):** Runs `LunarAurora_Kiosk.exe -backend http://<LAPTOP-B-IP>:8000` (`Unity 6000.6.9f1`, **Built-in Render Pipeline** + `com.unity.postprocessing 3.5.4`, `StandaloneWindows64`, `Mono2x`, `vSyncCount=0` across all 6 levels, `insecureHttpOption=AlwaysAllowed`). Sony **SRDisplay Unity Plugin `v2.6.0`** (`SRDISPLAY_SDK_PRESENT`, downloaded from https://xyn.sony.net/en/developer/setup/spatial-reality-display/download-info; ignored in `.gitignore`) is wired with automatic `No-SRD simulation mode` fallback (`BehaviorWhenNoSRDisplay=RunWithDisabled`).
- **Laptop B (Backend + Phone WebXR):** Hosts FastAPI (`HTTP :8000` for kiosk LAN sync + self-signed `HTTPS :8443` for mobile browser camera/orientation access). Both sides operate independently offline (`LAN SYNC: OFFLINE` Local Mode badge in Unity, `45` cached EN/TA/HI MP3s + `OFFLINE_QA_BANK` on mobile).

> **Sony Hardware Status:** **SRDisplay SDK v2.6.0 wired cleanly; physical ELF-SR1 hardware not connected so live eye tracking, stereoscopy, and native ELF-SR1 panel frame time remain NOT TESTED / MEASURE ON DEVICE.** On the target ELF-SR1 PC, Windows Display Scaling must be **`100%`** (`3840x2160` Extended + Sony Spatial Reality Display Settings runtime). Non-commercial Sony SDK license; separate commercial license required for commercial deployment.

---

## What Currently Works in This Repository
1. **Interactive Unity 6 Compound Scene & Sony SRDisplay v2.6.0 Kiosk (`src/kiosk_unity/`):**
   - Deterministically built from `lunar_aurora.db` & OpenStreetMap via [`PanchaRathasSceneBuilder.cs`](src/kiosk_unity/Assets/Editor/PanchaRathasSceneBuilder.cs) and [`prepare_kiosk_assets.py`](tools/unity/prepare_kiosk_assets.py) (**`83,505` triangles** across `14` meshes `< 150,000` limit, **`12` textures `max 2048 px`**; rebuilt EXE **`138.0 MB`**, `0` errors):
     - Wires Sony `SRDisplayManager.prefab` (`SRDManager`, `WatcherAnchor`, `SRD2DView`) mapping `MonumentsBounds` (`30.51 x 11.00 x 41.73 m`) / `FenceTotalBounds` (`89.40 x 11.08 x 109.77 m`) inside `DefaultBodyBounds` (`0.3442 x 0.1369 x 0.1369 m`) at `341.4:1` overview scale, keeps 2D HUD strictly off stereoscopic cameras (`KioskOperatorDisplayHUD` Canvas on Display 1), and auto-falls back cleanly when ELF-SR1 hardware/runtime is absent.
     - Unified seamless terrain mesh ([`CompoundTerrainPBR.shader`](src/kiosk_unity/Assets/Shaders/CompoundTerrainPBR.shader)) blending **CC0 `Ground097`** coastal sand with **CC0 `Rock061`** granite ridge, perimeter **OSM `way/103082949` compound fence**, weathered granite cobbles/boulders, `22` stylised casuarina trees, and `PostProcessVolume` (`Bloom`, `AO`, `ACES`, `Vignette`).
     - **`GUIDED TOUR [T]`** sequences Stops `1 -> 5` cleanly with synced backend focus posts (`Escape` or click cancels); **`30 s` Idle Attract Mode** auto-orbits overview until input.
2. **Mobile WebXR, Tamil/Hindi Subtitle Parity, Optional Snapshot Geotag & Sync (`src/frontend_webxr/` + `src/backend/`):**
   - Counter ticketing (`/ticket`, `/qr`) in **`EN`**, **`TA`**, or **`HI`** with zero-CDN local vendor assets ([`src/frontend_webxr/vendor/`](src/frontend_webxr/vendor/)).
   - Runtime subtitles in [`localized_scripts.py`](src/backend/app/services/localized_scripts.py) match the `45` pre-cached MP3 clips word-for-word; `SNAP` writes optional WGS-84 **JPEG EXIF GPS IFD (`0x8825`)** metadata only when GPS or demo fix is active.
   - Bidirectional focus sync (`GET`/`POST /api/site/focus`, `1.5 s` phone poll, echo-suppressed); **`3D VIEW`** serves 5 procedural Draco `.glb` models while card vision (`?vision=1`) remains an untrained prototype.
3. **Illustrative NOAA Solar Position & MATLAB Parity Check (`routing_service.py` + `tools/matlab/solar_position_check.m`):**
   - Pure-Python & C# **NOAA General Solar Position Equations** at `12.6089511° N, 80.1895901° E` (`<= 0.26°` vs Meeus at `09:00`, `12:00`, `16:00` IST). [`tools/matlab/solar_position_check.m`](tools/matlab/solar_position_check.m) is labeled **`NOT RUN`**.

---

## Verified Backend Benchmarks (`benchmark_results_20261208_144421.json`, 20 Iterations)

| Operation | Measured Mean | Measured P95 | Status |
| :--- | :---: | :---: | :--- |
| Compound straight-line sequence lookup | `0.40 ms` | `0.62 ms` | MEASURED |
| NOAA solar calculation (`2027-01-11 12:00 IST`) | `0.01 ms` | `0.01 ms` | MEASURED |
| Cached-audio hit (`GET /static/audio_cache/stop_1_en.mp3`) | `3.58 ms` | `4.41 ms` | MEASURED |
| Online AI latency (`Groq + Edge-TTS`) | — | — | `NOT MEASURED - no API key` |
| Vision metadata lookup (`POST /api/vision/identify`) | `9.15 ms` | `12.11 ms` | MEASURED |
| NOAA site telemetry (`GET /api/site/telemetry`) | `3.71 ms` | `4.35 ms` | MEASURED |
| PDF Travel Journal export (`POST /api/tour/{sid}/journal`) | `17.31 ms` | `20.63 ms` | MEASURED |
| Backend E2E, TA/HI Parity, EXIF Geotag & Sync (`test_suite.py`) | `11/11` (`100.0%`) in `4786.43 ms` | — | MEASURED |
| Stage 8 Rebuilt Kiosk (`LunarAurora_Kiosk.exe` `138.0 MB`, `0` errors) | Booted live (`-windowed -res 1920x1080`) | — | VERIFIED (`No-SRD` fallback + `seq=1` LAN sync) |
| Stage 7 Desktop Baseline (`RTX 5060 Ti`, `1080p` / `-4k-rt 2160p`) | `2.67 ms` / `9.98 ms` | `2.91 ms` / `9.66 ms` | MEASURED (Stage 7 desktop No-SRD baseline) |

Physical smartphone & Sony ELF-SR1 (`3840x2160` native stereo panel) KPIs (`mobile_fps`, `qr_to_ar_launch_ms`, `vision_on_device_ms`, `unity_frame_time_ms`) remain **`NOT TESTED / MEASURE ON DEVICE`**.

---

## Stage 7 4K Kiosk Screenshots (`3840x2160` in `docs/screenshots/`)
- **[Compound Overview (`2027-01-11 12:00 IST`, OSM fence, pins, terrain)](docs/screenshots/kiosk_4k_overview.png)**
- **[Close-Up 1: Draupadi Ratha + Lion (`seq=1` synced)](docs/screenshots/kiosk_4k_stop1.png)**
- **[Close-Up 2: Bhima Ratha (`seq=2` synced)](docs/screenshots/kiosk_4k_stop4.png)**
- **[Close-Up 3: Dharmaraja Ratha (`seq=3` synced, seamless bedrock)](docs/screenshots/kiosk_4k_stop5.png)**
- **[Sunset Overview (`2027-01-11 17:15 IST`, Elev 9.1°, Azim 245.0°)](docs/screenshots/kiosk_4k_sunset_overview.png)**
- **[Guided Tour Mid-Flight (`Stop 2/5: Arjuna Ratha`, `seq=2` kiosk-synced)](docs/screenshots/kiosk_4k_guided_midflight.png)**

---

## Quick Start
```powershell
# Laptop B (Backend + Phone WebXR)
cd src/backend
python init_db.py
python test_suite.py
python start_servers.py

# Laptop A (Unity Kiosk with Sony ELF-SR1 or automatic No-SRD fallback; install plugin locally before Unity Editor edits)
.\src\kiosk_unity\Builds\Windows_SonySRDisplay\LunarAurora_Kiosk.exe -backend http://<LAPTOP-B-IP>:8000
```
Repository code is MIT licensed (Team Lunar Aurora, 2026); developed using **Google Antigravity** and **Claude by Anthropic** as coding assistants. Sony `SRDisplayUnityPlugin` (`v2.6.0`) is proprietary/non-commercial and excluded from Git via `.gitignore`. See [`docs/known_limitations.md`](docs/known_limitations.md), [`docs/sony_srd_integration_todo.md`](docs/sony_srd_integration_todo.md), [`docs/oss_attribution.md`](docs/oss_attribution.md), & [`docs/ax.md`](docs/ax.md).
