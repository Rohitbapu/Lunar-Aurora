# Known Limitations

This document records every incomplete integration, placeholder/illustrative asset, and unmeasured benchmark in **Lunar Aurora** (Pancha Rathas single-site build). Nothing listed here is simulated or claimed as production-ready.

---

## 1. Sony Spatial Reality Display (ELF-SR1) Plugin Absent
- **Current behavior:** Sony's proprietary `SRDisplayUnityPlugin` is **not** installed in [`src/kiosk_unity/Packages/manifest.json`](../src/kiosk_unity/Packages/manifest.json), and `SRDISPLAY_SDK_PRESENT` is **not** defined in `src/kiosk_unity/ProjectSettings/ProjectSettings.asset`.
- **Impact:** The Unity kiosk runs strictly in **`No-SRD simulation mode`** using `KioskSimulationCameraRig` on standard monitors, with operator telemetry routed to **`Operator HUD (second display)`** (`KioskOperatorDisplayHUD`). Stereoscopic lenticular output and eye-tracking are **not** active yet.
- **Resolution:** Complete [`docs/sony_srd_integration_todo.md`](sony_srd_integration_todo.md) on a licensed machine with the Sony plugin and ELF-SR1 display.

## 2. Unity Standalone `.exe` Build Blocked by Host Editor License
- **Current behavior:** All 6 Unity C# scripts compiled cleanly against Unity `6000.6.9f1` assemblies (`CSC_DOTNET_EXIT=0`, `0` errors), and [`MainKioskScene.unity`](../src/kiosk_unity/Assets/Scenes/MainKioskScene.unity) was left intact. However, running `Unity.exe -batchmode ... BuildScript.BuildStandaloneWindows` on this machine exited with code `198` (`No valid Unity Editor license found. Please activate your license.`).
- **Impact:** Any pre-existing local `.exe` is out of date relative to the updated Pancha Rathas C# scripts until rebuilt in an activated Unity `6000.6.9f1` Editor session.
- **Resolution:** Open `src/kiosk_unity` in an activated Unity `6000.6.9f1` Editor (`Lunar Aurora -> Build Kiosk Standalone EXE`).

## 3. Vision Classifier Untrained (`Vision model not installed`)
- **Current behavior:** Physical card videos (`data/cards/`) have not been filmed yet, so `src/frontend_webxr/assets/vision_model/model.json` does not exist.
- **Impact:** Tapping **`[SCAN RELIC]`** in mobile WebXR displays **`"Vision model not installed"`** and refuses to guess.
- **Resolution:** Print [`docs/carving_cards/print_carving_cards.html`](carving_cards/print_carving_cards.html), film `<class>__session_01..04.mp4` + `heldout` + `background` (blank cardstock & card backs), extract frames via `tools/extract_frames.py`, and run `src/backend/train_classifier.py` per [`docs/training_guide.md`](training_guide.md).

## 4. Stylised Procedural 3D Models & Hidden Placeholder (`Grand_Solstice_Sun_Temple.glb`)
- **WebXR 3D Models:** `draupadi_ratha.glb`, `elephant.glb`, `bhima_ratha.glb`, and `dharmaraja_ratha.glb` are team-authored stylised procedural reconstructions from Blender 5.2. While outer footprints anchor to OSM building centroids and overall widths/heights to Wikipedia, **all intermediate proportions and the standalone Elephant dimensions are `APPROXIMATE`** (determined visually from Commons reference photos, not laser scans). Every loaded model renders with `"Model by Team Lunar Aurora - stylised"` / `"Not a survey-accurate reconstruction."`
- **Draupadi Ratha Minor Visual Artifact:** In Draupadi's Pass-3 3/4 preview, two small corner hip-finial tabs sit slightly outward past the roof eave corner trim.
- **Non-Model Stops & Hidden Placeholder:** Stops without a WebXR model (`Arjuna Ratha` — whose model sits only in `tools/blender/exports/` and `exports_unity/` — and `Nakula Sahadeva Ratha`) display sourced Wikipedia/UNESCO facts panels. Legacy `Grand_Solstice_Sun_Temple.glb`, `Celestial_Airavata_Sculpture.glb`, and `Solstitial_Lotus_Gnomon.glb` are permanently hidden in every UI path.
- **Unity Kiosk Shapes:** Renders 5 simple primitive procedural shapes labeled **`"Illustrative model: ... (procedural)"`**; runtime `.fbx` import testing in Unity `6000.6.9f1` is **`NOT TESTED`** (`exit=198`), though binary FBX 7400 integrity was verified via Blender roundtrip.

## 5. Unverified Compound Coordinates, Sculptural Placements & Optional Geofence
- **OSM Centroids & Missing Interior Paths:** Only the 5 ratha footprints are mapped in OpenStreetMap (`way/103082949`); no interior footpaths or individual animal sculpture coordinates (Elephant beside Nakula-Sahadeva, Lion in Draupadi's courtyard, Nandi bull) exist in OSM. Edges are **straight-line Haversine estimates**.
- **Wikipedia Coordinate & Placement Caveats:** Wikipedia's summary coordinates for Nakula Sahadeva Ratha (~`1 km` NE) are incorrect (OSM `way/576022679` is used instead). Wikipedia articles disagree on Nandi's location (Arjuna/Draupadi vs Dharmaraja), so Nandi placement is marked **`UNVERIFIED`** in scripts and narration.
- **Optional 120 m Site Check:** Compound proximity (`"You appear to be at the Pancha Rathas"`) is **`NOT FIELD-TESTED`** on mobile GPS hardware. Manual `I'M HERE`, `NEXT`, map taps, and card scans never depend on GPS.

## 6. Illustrative Solar Indicator & Unmeasured Device Benchmarks
- **Illustrative Sun Indicator Only:** `routing_service.py` computes accurate NOAA elevation & azimuth for `12.6089511° N, 80.1895901° E`, displayed strictly as an **illustrative sun-position indicator** (no route heat-savings percentages or empirical pyranometer claims).
- **Unmeasured KPIs:** Groq + Edge-TTS live latency is **`"NOT MEASURED - no API key"`** without `GROQ_API_KEY`; `mobile_fps`, `qr_to_ar_launch_ms`, `vision_on_device_ms`, and `unity_frame_time_ms` remain **`"MEASURE ON DEVICE"`** ([`docs/device_test_checklist.md`](device_test_checklist.md)).
- **Self-Signed LAN HTTPS Prompt:** `https://<LAN-IP>:8443` uses a local self-signed dev certificate from `generate_ssl_certs.py` requiring one-time browser trust on Android Chrome.
