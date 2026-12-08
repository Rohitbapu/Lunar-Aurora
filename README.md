# Lunar Aurora — Pancha Rathas Interactive 3D Kiosk & WebXR Companion

[![License: MIT](https://img.shields.io/badge/License-MIT-00e5ff.svg)](LICENSE)
[![UNESCO Site: Pancha Rathas](https://img.shields.io/badge/UNESCO%20Site-Pancha%20Rathas%2012.6090%C2%B0N-f4c430.svg)](docs/architecture.md)
[![Unity Mode: No-SRD Sim](https://img.shields.io/badge/Unity%20Kiosk-No--SRD%20Simulation%20Mode-ffca28.svg)](docs/sony_srd_integration_todo.md)

**Team Lunar Aurora** — *Ayyappan Ayyanan, Vikrant R M, Rohit Bapu S B* (Sethu Institute of Technology)  
**Target Milestone:** XR Innovation Challenge 2026 (Phase 2: Dec 25, 2026 | Finale: Jan 11, 2027)

---

## Single-Site Scope & Two-Laptop LAN Setup
Lunar Aurora is a one-ticket, single-site guide exclusively for the **Pancha Rathas** 7th-century Pallava monolithic granite complex at Mahabalipuram (UNESCO World Heritage inscription `1984`, https://whc.unesco.org/en/list/249/). Because the compound is small and walkable, stop progression (`Draupadi -> Arjuna -> Nakula-Sahadeva -> Bhima -> Dharmaraja`) uses **`I'M HERE`**, **`NEXT`**, SVG map taps, or synced kiosk selections on a **two-laptop LAN topology**:

- **Laptop A (Kiosk Display):** Runs `LunarAurora_Kiosk.exe -backend http://<LAPTOP-B-IP>:8000` (`No-SRD simulation mode`, `3840x2160` fullscreen target with `-windowed` / `-res WxH` / `-4k-rt` options; `PlayerSettings.insecureHttpOption = AlwaysAllowed` verified on `http://127.0.0.2:8000`).
- **Laptop B (Backend + Phone WebXR):** Hosts FastAPI (`HTTP :8000` for kiosk LAN sync + self-signed `HTTPS :8443` for mobile browser camera/orientation access). Both sides operate independently offline (`LAN SYNC: OFFLINE` Local Mode badge in Unity, `45` cached EN/TA/HI MP3s + `OFFLINE_QA_BANK` on mobile).

---

## What Currently Works in This Repository
1. **Interactive Unity 6 Compound Scene & Guided Kiosk (`src/kiosk_unity/`):**
   - Deterministically built from `lunar_aurora.db` & OpenStreetMap via [`PanchaRathasSceneBuilder.cs`](src/kiosk_unity/Assets/Editor/PanchaRathasSceneBuilder.cs) and [`prepare_kiosk_assets.py`](tools/unity/prepare_kiosk_assets.py) (**`83,505` triangles** across `14` meshes `< 150,000` limit, **`12` textures `max 2048 px`**):
     - Unified seamless terrain mesh ([`CompoundTerrainPBR.shader`](src/kiosk_unity/Assets/Shaders/CompoundTerrainPBR.shader)) blending **CC0 `Ground097`** coastal sand (anti-tiled dual-scale UVs + far low dunes) with **CC0 `Rock061`** granite ridge — eliminating bedrock cutout seams around Dharmaraja Ratha.
     - Authentic perimeter **compound fence from OpenStreetMap `way/103082949`**, scattered weathered granite cobbles/boulders, coastal horizon haze, `22` stylised perimeter casuarina trees, and `com.unity.postprocessing` (`Bloom`, `AmbientOcclusion`, `ACES ColorGrading`, `Vignette`) + `VeryHigh` soft shadows.
     - All **5 rathas + 3 stylised animal monoliths** (`Lion`, `Elephant`, `Nandi?` marked `UNVERIFIED`) visible from overview with non-overlapping clickable viewport pins (`[M]`).
     - **`GUIDED TOUR [T]`** sequences Stops `1 -> 5` cleanly with per-stop pauses and `POST /api/site/focus` phone audio sync (`Escape` or any click cancels); **`30 s` Idle Attract Mode** auto-orbits overview until user input; explicit **`LAN SYNC`** status + last-update timestamp in Top Bar; readable UI across `1920x1080` and `3840x2160`.
2. **Mobile WebXR, Tamil/Hindi Subtitle Parity, Optional Snapshot Geotag & Sync (`src/frontend_webxr/` + `src/backend/`):**
   - Counter ticketing (`/ticket`, `/qr`) in **`EN`**, **`TA`**, or **`HI`** with zero-CDN local vendor assets ([`src/frontend_webxr/vendor/`](src/frontend_webxr/vendor/)).
   - Runtime subtitles for all `5` stops + farewell in [`localized_scripts.py`](src/backend/app/services/localized_scripts.py) match the `45` pre-cached MP3 clips word-for-word.
   - `SNAP` writes optional WGS-84 **JPEG EXIF GPS IFD (`0x8825`)** metadata when GPS or demo fix is active (never fabricated when GPS is denied).
   - Bidirectional focus sync (`GET`/`POST /api/site/focus`, `1.5 s` phone poll, echo-suppressed); **`3D VIEW`** serves 5 procedural Draco `.glb` models while card vision (`SCAN RELIC`, `visionEngine.js`, `train_classifier.py`) stays hidden (`?vision=1`) as an untrained prototype.
3. **Illustrative NOAA Solar Position & MATLAB Parity Check (`routing_service.py` + `tools/matlab/solar_position_check.m`):**
   - Pure-Python & C# **NOAA General Solar Position Equations** at `12.6089511° N, 80.1895901° E` (`<= 0.26°` vs Meeus at `09:00`, `12:00`, `16:00` IST), explicitly labelled illustrative. Reference check [`tools/matlab/solar_position_check.m`](tools/matlab/solar_position_check.m) added cleanly and labelled **`NOT RUN`**.

---

## Verified Backend Benchmarks (`benchmark_results_20261208_141005.json`, 20 Iterations)

| Operation | Measured Mean | Measured P95 | Status |
| :--- | :---: | :---: | :--- |
| Compound straight-line sequence lookup | `0.63 ms` | `0.83 ms` | MEASURED |
| NOAA solar calculation (`2027-01-11 12:00 IST`) | `0.02 ms` | `0.02 ms` | MEASURED |
| Cached-audio hit (`GET /static/audio_cache/stop_1_en.mp3`) | `7.79 ms` | `18.66 ms` | MEASURED |
| Online AI latency (`Groq + Edge-TTS`) | — | — | `NOT MEASURED - no API key` |
| Vision metadata lookup (`POST /api/vision/identify`) | `11.33 ms` | `13.81 ms` | MEASURED |
| NOAA site telemetry (`GET /api/site/telemetry`) | `6.36 ms` | `6.69 ms` | MEASURED |
| PDF Travel Journal export (`POST /api/tour/{sid}/journal`) | `19.73 ms` | `24.87 ms` | MEASURED |
| Backend E2E, TA/HI Parity, EXIF Geotag & Sync (`test_suite.py`) | `11/11` (`100.0%`) in `5824.10 ms` | — | MEASURED |
| Unity 6 Kiosk (`RTX 5060 Ti`, Fullscreen `1920x1080` panel cap, 30s) | `2.67 ms` (`374.1 FPS`) | `2.91 ms` | MEASURED (`No-SRD` desktop) |
| Unity 6 Kiosk (`RTX 5060 Ti`, `-4k-rt` `3840x2160` HDR + PostProc, 30s) | `9.98 ms` (`100.2 FPS`) | `9.66 ms` | MEASURED (`4K-RT` over `1080p` panel) |

Physical smartphone & Sony ELF-SR1 (`3840x2160` native stereo panel) KPIs (`mobile_fps`, `qr_to_ar_launch_ms`, `vision_on_device_ms`, `unity_frame_time_ms`) remain **`MEASURE ON DEVICE`**.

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

# Laptop A (Unity Kiosk, pointing to Laptop B LAN IP; add -windowed for window or -4k-rt on 1080p displays)
.\src\kiosk_unity\Builds\Windows_SonySRDisplay\LunarAurora_Kiosk.exe -backend http://<LAPTOP-B-IP>:8000
```
Repository code is MIT licensed (Team Lunar Aurora, 2026); developed using **Google Antigravity** and **Claude by Anthropic** as coding assistants. See [`docs/known_limitations.md`](docs/known_limitations.md) & [`docs/ax.md`](docs/ax.md) for full technical and limitation disclosures.
