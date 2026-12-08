# Setup, Deployment & Jury Demo Guide

## 1. Prerequisites
- **Python 3.11+** with dependencies in [`src/backend/requirements.txt`](../src/backend/requirements.txt).
- **Training Dependencies (only when ready to train the 5-class classifier):** [`src/backend/requirements-train.txt`](../src/backend/requirements-train.txt).
- **Optional `GROQ_API_KEY` environment variable:** Without an API key, live Groq AI latency is skipped (`NOT MEASURED - no API key`), while sessions operate offline via the `2.5s` Edge-TTS failsafe, `OFFLINE_QA_BANK`, and **`45`** pre-cached EN/TA/HI MP3s in [`src/backend/static/audio_cache/`](../src/backend/static/audio_cache/).
- **Unity `6000.6.9f1` (optional):** Required only to recompile [`src/kiosk_unity/`](../src/kiosk_unity/) (`LunarAurora_Kiosk.exe` outputs into gitignored `src/kiosk_unity/Builds/Windows_SonySRDisplay/`). Fresh clones compile immediately in `No-SRD simulation mode` without any Sony SDK download.

---

## 2. Backend Setup, Tests & Benchmarks
Run inside your Python environment from [`src/backend/`](../src/backend/):

```powershell
# 1. Seed the 5 Pancha Rathas stops, 4 straight-line edges, 4 carving cards, and 4 quests
python init_db.py

# 2. (Optional) Regenerate the 45 offline EN/TA/HI audio cache MP3s
python pre_cache_audio.py

# 3. Run all 9 API tests + 5-class order sync check + NOAA Meeus comparison (09:00, 12:00, 16:00 IST)
python test_suite.py

# 4. Run 20-iteration backend KPI benchmarks (writes timestamped benchmark_results_<ts>.json)
python benchmark_kpis.py

# 5. Generate/refresh TLS certs with your LAN IP SAN for mobile camera HTTPS (:8443)
python generate_ssl_certs.py --ip <YOUR_LAN_IP>

# 6. Start HTTP (:8000) and HTTPS (:8443) servers
python start_servers.py
```

---

## 3. Running Mobile WebXR & Jury Table Demo Mode
1. Open `http://localhost:8000/ticket` (or scan `/qr` over LAN Wi-Fi).
2. Issue a pass in **English (`EN`)**, **Tamil (`TA`)**, or **Hindi (`HI`)** and launch `https://<LAN-IP>:8443/app/...` on mobile Chrome (accept the local self-signed development certificate warning for camera/orientation access).
3. **Indoors at a Jury Table? Open Demo Mode (`?demo=1` or triple-tap the top GPS pill):**
   - **Stops `1–5` (`Draupadi -> Arjuna -> Nakula-Sahadeva -> Bhima -> Dharmaraja`):** Step across all 5 Pancha Rathas monuments (`6.3 m` to `18.5 m` straight-line estimates; zero walk-time or GPS dependency).
   - **Illustrative NOAA Sun Indicator (`SUN` / Map Modal):** Adjust date (defaults to **`2027-01-11`**) and IST hour (`06:00–18:00`) to visualize solar elevation, azimuth, and solar compass direction (**illustrative indicator only**).
   - **3D Models & Printed Cards:** Tap **`Photo + Facts`** on Stops `1–5` to inspect all 5 Draco `.glb` models (`draupadi_ratha.glb`, `arjuna_ratha.glb`, `elephant.glb` at Nakula-Sahadeva with Wikipedia placement wording, `bhima_ratha.glb`, `dharmaraja_ratha.glb`) with `"Model by Team Lunar Aurora - stylised"` / `"Not a survey-accurate reconstruction."`. `Grand_Solstice_Sun_Temple.glb` stays hidden across all UI paths. Print [`docs/carving_cards/print_carving_cards.html`](carving_cards/print_carving_cards.html) (4 A4 matte pages, 12 cards) for real capture. Until trained from filmed card videos, `visionEngine.js` reports **`"Vision model not installed"`**. See [`docs/device_test_checklist.md`](device_test_checklist.md) for Android field tests.

---

## 4. Building & Running the Unity 6 Kiosk (Clean Clone vs Sony SRDisplay SDK `v2.6.0`)
1. Start the FastAPI backend (`python start_servers.py`) so `/api/site/telemetry` and `/api/site/focus` respond on `http://localhost:8000` (use `http://<LAPTOP-B-IP>:8000` for two-laptop LAN).
2. **Two Automatic Unity Compilation Paths (`SRDisplayDefineGuard.cs` & `SRDisplaySceneInject.cs`):**
   - **Path A — Fresh Git Clone (No Sony SDK Imported):** Committed [`ProjectSettings.asset`](../src/kiosk_unity/ProjectSettings/ProjectSettings.asset) omits `SRDISPLAY_SDK_PRESENT`, and [`MainKioskScene.unity`](../src/kiosk_unity/Assets/Scenes/MainKioskScene.unity) contains zero prefab references to the gitignored plugin. Opening or compiling [`src/kiosk_unity/`](../src/kiosk_unity/) builds in **`No-SRD simulation mode`** automatically with `0` compiler errors and `0` missing-prefab warnings.
   - **Path B — Local Host With Sony `SRDisplayUnityPlugin v2.6.0` Imported:** Importing Sony's proprietary `.unitypackage` from https://xyn.sony.net/en/developer/setup/spatial-reality-display/download-info triggers [`SRDisplayDefineGuard.cs`](../src/kiosk_unity/Assets/Editor/SRDisplayDefineGuard.cs) (`[InitializeOnLoad]` / `AssetPostprocessor`), which detects `Assets/SRDisplayUnityPlugin/Runtime/SRDManager.cs` and automatically adds `SRDISPLAY_SDK_PRESENT` to `Standalone` Scripting Define Symbols. At player build or Play-mode time, [`SRDisplaySceneInject.cs`](../src/kiosk_unity/Assets/Editor/SRDisplaySceneInject.cs) (`IProcessSceneWithReport`) injects `SRDisplayManager.prefab` cleanly, and builds run with `BehaviorWhenNoSRDisplay = RunWithDisabled` auto-fallback whenever physical ELF-SR1 hardware is absent. *(Do not commit `SRDISPLAY_SDK_PRESENT` back into `ProjectSettings.asset`.)*
3. Build via **`Lunar Aurora -> Build Kiosk Standalone EXE`** (keep `ProjectSettings.asset` free of `SRDISPLAY_SDK_PRESENT` when committing).
4. **Display Modes:**
   - Default launch opens **`3840x2160` fullscreen** (`FullScreenWindow`) on the ELF-SR1 (`100%` Windows Display Scaling required on hardware) or primary monitor.
   - Pass **`-windowed`**, **`-res WxH`**, **`-4k-rt`**, **`-nosrd`**, and **`-backend http://<IP>:8000`** for desktop/LAN QA:
     ```powershell
     .\LunarAurora_Kiosk.exe -windowed -res 1920x1080 -backend http://127.0.0.1:8000
     ```
5. **Controls:** Keys `1`–`5` fly to Stops 1–5 (`Draupadi`–`Dharmaraja`), `6`–`8` inspect Sculptures (`Lion`, `Elephant`, `Nandi? UNVERIFIED`), `0`/`Space` returns to Overview, `T` starts **Guided Tour** (`Esc` or drag cancels), `H`/`M` toggle HUD/viewport pins, and the **NOAA Date & IST Hour Slider** queries `/api/site/telemetry`. *(Physical ELF-SR1 stereoscopy & eye tracking remain `NOT TESTED / MEASURE ON DEVICE`.)*

---

## 5. Training the 5-Class Carving Classifier (After Video Capture)
See full capture and parity gate instructions in **[`docs/training_guide.md`](training_guide.md)**:
1. Print [`docs/carving_cards/print_carving_cards.html`](carving_cards/print_carving_cards.html) on A4 matte cardstock (keeping `H` held-out cards separate from `train_1`/`train_2`).
2. Record `<class>__session_01..04.mp4` (`train_1` + `train_2`) plus `heldout` (different day/lighting) and `background` clips covering blank cardstock, card backs, tables, and studio surroundings. Do **not** generate synthetic training data.
3. Extract frames (`0.25s` interval) & train on Windows CPU or WSL2 (`requirements-train.txt`):
   ```powershell
   python tools/extract_frames.py path/to/videos_folder
   cd src/backend
   python train_classifier.py
   ```
