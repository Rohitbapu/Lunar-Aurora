# Known Limitations

This document records every incomplete integration, placeholder/illustrative visual limit, and unmeasured hardware benchmark in **Lunar Aurora** (Pancha Rathas Stage 8 build). Nothing listed here is simulated or claimed as production-ready.

---

## 1. Sony Spatial Reality Display (ELF-SR1) Physical Hardware Not Connected
- **Current state:** **SRDisplay SDK v2.6.0 wired cleanly; physical ELF-SR1 hardware not connected so live eye tracking, stereoscopy, and native ELF-SR1 panel frame time remain NOT TESTED / MEASURE ON DEVICE.**
- **What is verified in Stage 8:** `SRDisplayUnityPlugin v2.6.0` (`jp.co.sony.srd`, downloaded from https://xyn.sony.net/en/developer/setup/spatial-reality-display/download-info) was imported into Unity `6000.6.9f1` (excluded from Git via `.gitignore`), `SRDISPLAY_SDK_PRESENT` is defined alongside `UNITY_POST_PROCESSING_STACK_V2`, mandatory settings (`StandaloneWindows64`, `Mono2x`, `vSyncCount: 0` across all 6 Quality levels, Built-in RP) are enforced, [`LunarAurora_Kiosk.exe`](../src/kiosk_unity/Builds/Windows_SonySRDisplay/LunarAurora_Kiosk.exe) (`138.0 MB`, `0` errors) rebuilt cleanly, and live no-display launch (`-windowed -res 1920x1080 -backend http://127.0.0.1:8000`) verified graceful `BehaviorWhenNoSRDisplay = RunWithDisabled` fallback to `No-SRD simulation mode` + live LAN focus sync (`seq=1 -> stop 4`).
- **What remains unmeasured / blocked without physical hardware:** Live eye-tracked stereo rendering on ELF-SR1, **100% Windows Display Scaling** extended `3840x2160` dual-screen operator HUD routing (`SRD2DView.DisplayIndex`), Spatial Reality Display Settings runtime (`xr_runtime_unity_wrapper.dll`) on the kiosk PC, and physical ELF-SR1 `unity_frame_time_ms` remain **`NOT TESTED / MEASURE ON DEVICE`** (*Stage 7 desktop No-SRD baseline on RTX 5060 Ti measured `2.67 ms` mean / `2.91 ms` P95 at `1920x1080` and `9.98 ms` mean / `9.66 ms` P95 in `-4k-rt` HDR `RenderTexture` mode*). Note also Sony SDK carries non-commercial terms requiring a separate commercial license if deployed commercially.

## 2. Card Classifier Retired From Active Demo UI (Untrained Prototype)
- **Current behavior:** Physical card videos (`data/cards/`) were never filmed, so `src/frontend_webxr/assets/vision_model/model.json` does not exist. `#btn-scan-relic` stays hidden (`display: none`) in default WebXR UI, replaced by **`3D VIEW`**.
- **Impact:** Active demo builds do **not** claim card scanning. Schema files, `train_classifier.py`, `visionEngine.js`, and [`docs/carving_cards/`](carving_cards/) remain strictly as an untrained prototype behind `?vision=1`.

## 3. Honest Visual Critique of Kiosk 4K Renders (`docs/screenshots/`)
Based on direct visual inspection of the 6 captured `3840x2160` PNGs (`kiosk_4k_*.png` from Stage 7):
- **Stylised Foliage & Dune Horizon:** The `22` perimeter casuarina trees (`PerimeterCasuarinaFoliage`) remain stylised cluster-blob crowns on rigid cylindrical trunks, and outer sand dunes lack distant coastline road, village skyline, or fine ground grass/shrub cover.
- **Close-Up Faceting & Rock Scatter Uniformity:** Zoomed views ([`kiosk_4k_stop1.png`](screenshots/kiosk_4k_stop1.png), [`kiosk_4k_stop4.png`](screenshots/kiosk_4k_stop4.png), [`kiosk_4k_stop5.png`](screenshots/kiosk_4k_stop5.png)) show polygonal faceting on domes/cornices, occasional triplanar seams, and repetitive geometric rock scatter shapes (`83,505` triangles total). All exhibits explicitly carry `"Stylised model by Team Lunar Aurora, not survey-accurate"`.

## 4. Unverified Sculpture Coordinates, Nandi Conflict & MATLAB Check (`NOT RUN`)
- **OSM Centroids & Fence vs Unmapped Animals:** The 5 rathas (`way/576022681..688`) and compound fence (`way/103082949`) come from OpenStreetMap (ODbL), whereas `Elephant`, `Lion`, and `Nandi` lack OSM nodes and use straight-line fallback offsets. Wikipedia conflicts on Nandi's adjacent ratha (`Arjuna`/`Draupadi` vs `Dharmaraja`), so Nandi is flagged **`UNVERIFIED`** (`NANDI? (UNVERIFIED)` pin and panel warning).
- **Optional 120 m Site Check & MATLAB Reference:** Compound geofencing (`"You appear to be at the Pancha Rathas (NOT FIELD-TESTED)"`) is untested on physical phone GPS. [`tools/matlab/solar_position_check.m`](../tools/matlab/solar_position_check.m) is provided for MathWorks validation and explicitly marked **`NOT RUN`**.

## 5. Untested Real-Device Android AR, Two-Laptop Wi-Fi Hotspot & Cloud Keys
- **Physical Mobile AR Untested:** Desktop headless Chrome (`?demo=1`) verified UI, focus sync, and `CONSOLE_ERRORS=0`, and standalone Unity `.exe` verified `127.0.0.1:8000` / `127.0.0.2:8000` & offline survival; **however**, physical Android Chrome camera passthrough (`getUserMedia`), `DeviceOrientationEvent` audio panning, optional device GPS EXIF geotagging on real phones, real cross-laptop Wi-Fi hotspot latency, and `TA`/`HI` phone speaker playback remain **`NOT TESTED` / `MEASURE ON DEVICE`** (`docs/device_test_checklist.md`).
- **Cloud LLM & Self-Signed TLS:** Live Groq + Edge-TTS latency is `"NOT MEASURED - no API key"` (`2.5 s` timeout hits cached EN/TA/HI MP3s & `OFFLINE_QA_BANK`); `:8443` shows a local self-signed TLS prompt on first phone connection.
