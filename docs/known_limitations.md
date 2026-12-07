# Known Limitations

This document records every incomplete integration, placeholder/illustrative visual limit, and unmeasured hardware benchmark in **Lunar Aurora** (Pancha Rathas Stage 6 build). Nothing listed here is simulated or claimed as production-ready.

---

## 1. Sony Spatial Reality Display (ELF-SR1) Plugin Absent
- **Current behavior:** Sony's proprietary `SRDisplayUnityPlugin` is **not** installed in [`src/kiosk_unity/Packages/manifest.json`](../src/kiosk_unity/Packages/manifest.json), and `SRDISPLAY_SDK_PRESENT` is **not** defined in `src/kiosk_unity/ProjectSettings/ProjectSettings.asset`.
- **Impact:** Although [`LunarAurora_Kiosk.exe`](../src/kiosk_unity/Builds/Windows_SonySRDisplay/LunarAurora_Kiosk.exe) builds cleanly in Unity `6000.6.9f1` (`0` errors) and runs interactive orbit + LAN sync + `1.20 ms` mean frame times on desktop `RTX 5060 Ti` (`1600x900` windowed), eye-tracked lenticular stereoscopy and physical 4K ELF-SR1 rendering (`unity_frame_time_ms`) remain **`No-SRD simulation mode`** / **`MEASURE ON DEVICE`**.
- **Resolution:** Complete [`docs/sony_srd_integration_todo.md`](sony_srd_integration_todo.md) on a host connected to a physical ELF-SR1 display.

## 2. Card Classifier Retired From Active Demo UI (Untrained Prototype)
- **Current behavior:** Physical card videos (`data/cards/`) were never filmed, so `src/frontend_webxr/assets/vision_model/model.json` does not exist. In Stage 6, `#btn-scan-relic` was hidden (`display: none`) in normal WebXR UI (`index.html`), replaced by **`3D VIEW`** as the primary bottom-dock button.
- **Impact:** Active demo builds do **not** claim tabletop card classification. The schema (`carving_signatures.json`, `model_classes.json`), training script (`src/backend/train_classifier.py`), `visionEngine.js`, and card sheets (`docs/carving_cards/`) remain in the repo strictly as a documented untrained prototype (viewable only via `?vision=1`).

## 3. Honest Visual Critique & Geometry Limits of Unity 3D Scene
Based on direct visual inspection of the 4 captured Stage 6 screenshots (`docs/screenshots/kiosk_*.png`):
- **Rough Terrain Edges & Empty Horizon:** `GraniteBedrockOutcrop` uses an analytical ridge heightfield whose oval edge creates a curved rock boundary next to Dharmaraja Ratha's plinth (`kiosk_midday_overview.png`, `kiosk_midday_stop5.png`), and the surrounding `SandyCompoundGround` is an open desert plane without the Pancha Rathas compound fence (`way/103082949`), casuarina groves, or coastal trees.
- **Faceted Procedural Silhouettes on Close-Ups:** All 8 models (`5` rathas + `Lion`, `Elephant`, `Nandi?`, `53,173` total triangles) are procedural Blender reconstructions with `APPROXIMATE` proportions (`Stylised model by Team Lunar Aurora, not survey-accurate`), showing faceted roof domes and hard box seams on tight close-ups (`kiosk_midday_stop1.png`) rather than laser-scan photogrammetry.
- **Side/Rear Sculptures Hidden From Overview:** Because the overview camera frames the Western facades (`overviewYawDeg = 72°`), `Nandi? [8]` (east side) sits behind Arjuna/Dharmaraja until explicitly selected.

## 4. Unverified Monument Placements & Missing Interior OSM Paths
- **OSM Centroids Only:** Only the 5 ratha footprints (`way/576022681..688`) exist in OpenStreetMap (`way/103082949`); interior footways and standalone sculpture coordinates (`Elephant`, `Lion`, `Nandi`) are absent from OSM and use documented straight-line estimates.
- **Wikipedia Conflict & Coordinate Caveat:** Wikipedia places Nakula Sahadeva ~`1 km` NE (OSM centroid used instead), and cited Wikipedia articles disagree on Nandi's adjacent ratha (`Arjuna`/`Draupadi` vs `Dharmaraja`), so Nandi is flagged **`Placement UNVERIFIED`** in scripts, narration, and Unity panels (`Nandi? [8]`).
- **Optional 120 m Site Geofence:** Shows `"You appear to be at the Pancha Rathas (NOT FIELD-TESTED)"` inside `120.0 m`; untested on physical GPS hardware. `I'M HERE`, `NEXT`, map taps, and kiosk sync work with GPS denied.

## 5. Untested Real-Device Phone AR View, Two-Laptop Wi-Fi LAN & Live Cloud Keys
- **Phone WebXR AR Untested on Android:** Headless Chrome (`?demo=1`) verified UI layout, zero console/HTTP errors, and bidirectional LAN sync (`src/backend`), **but** real smartphone `getUserMedia` camera passthrough, WebGL alignment, `DeviceOrientationEvent` HRTF audio panning, `TA`/`HI` TTS audio output, and two-laptop Wi-Fi hotspot latency remain **`NOT TESTED` / `MEASURE ON DEVICE`** (`docs/device_test_checklist.md`).
- **PDF Travel Journal Missing EXIF GPS Geotags:** `POST /api/tour/{sid}/photo` & `/journal` embed watermarked stop snapshots with timestamps (`POST`/`GET`), without GPS latitude/longitude EXIF tags.
- **Cloud LLM & Self-Signed LAN HTTPS:** Live Groq + Edge-TTS latency is `"NOT MEASURED - no API key"` (`2.5 s` timeout hits `OFFLINE_QA_BANK` + 45 cached MP3s cleanly); LAN `:8443` displays a self-signed dev TLS prompt on phones.
